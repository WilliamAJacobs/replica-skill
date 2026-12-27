"""Regression tests for the v1.1 audit findings."""
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from contextlib import redirect_stdout, redirect_stderr

from _load import load

sweep = load("replica-brand", "sweep")
contrast = load("replica-design", "contrast")
parity = load("replica-diff", "parity")
imgdiff = load("replica-diff", "imgdiff")
reviews = load("replica-entrepreneur", "reviews")


class Hardening(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def cli(self, module, args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = module.main(args)
        return code, out.getvalue(), err.getvalue()

    def test_sweep_missing_root_fails_closed(self):
        code, out, err = self.cli(sweep, [str(self.root / "absent"), "--avoid", "Brand"])
        self.assertEqual(code, 2)
        self.assertNotIn("Clean", out)
        self.assertIn("existing", err)

    def test_sweep_rejects_file_root(self):
        path = self.write("file.txt", "Brand")
        self.assertEqual(self.cli(sweep, [path, "--avoid", "Brand"])[0], 2)

    def test_sweep_never_reads_linked_files_or_directories(self):
        project = self.root / "project"
        project.mkdir()
        target = self.write("external.txt", "Brand confidential fixture")
        for name, destination, directory in [
            ("link.txt", target, False), ("linkdir", str(self.root), True)
        ]:
            link = project / name
            try:
                link.symlink_to(destination, target_is_directory=directory)
            except (OSError, NotImplementedError):
                self.skipTest("symbolic links unavailable")
            code, out, err = self.cli(sweep, [str(project), "--avoid", "Brand"])
            self.assertEqual(code, 2)
            self.assertNotIn("confidential fixture", out + err)
            link.unlink()

    def test_contrast_invalid_pairs_do_not_pass(self):
        for pairs in ([["text"]], [], "text", [["text", "bg", "bad"]], [None]):
            path = self.write("tokens.json", json.dumps({
                "color": {"text": "#000", "bg": "#fff"}, "pairs": pairs}))
            with self.subTest(pairs=pairs):
                self.assertEqual(self.cli(contrast, [path])[0], 2)

    def test_mandatory_skip_counts_as_missing_and_blocks_release(self):
        path = self.write("matrix.csv", "feature,priority,clone,original,notes\n"
                          "Required,must,skip,yes,not implemented\n"
                          "Other,should,yes,yes,\n")
        result = parity.score(parity.load(path))
        self.assertEqual(result["must_have_total"], 1)
        self.assertEqual(result["must_have_done"], 0)
        self.assertEqual(result["feature_score"], 40)
        self.assertEqual(result["missing"][0]["feature"], "Required")
        self.assertEqual(self.cli(parity, [path, "--require-ready"])[0], 1)

    def test_release_gate_rejects_incomplete_and_accepts_ready(self):
        for state, expected in [("no", 1), ("yes", 0)]:
            path = self.write("matrix.csv", "feature,priority,clone,original\n"
                              "Required,must," + state + ",yes\n")
            self.assertEqual(self.cli(parity, [path, "--require-ready"])[0], expected)

    def test_parity_malformed_csv_fails_without_traceback(self):
        path = self.write("matrix.csv", "feature,priority,clone\nA,must,yes,extra\n")
        code, _, err = self.cli(parity, [path])
        self.assertEqual(code, 2)
        self.assertIn("too many CSV fields", err)

    def test_imgdiff_invalid_cli_parameters(self):
        for param, value in [("--cols", "0"), ("--cols", "-1"), ("--cols", "999999"),
                             ("--width", "0"), ("--tolerance", "256")]:
            with self.subTest(param=param, value=value):
                self.assertEqual(self.cli(imgdiff, ["a.png", "b.png", param, value])[0], 2)

    def test_imgdiff_rightmost_columns_count(self):
        white, black = (255, 255, 255), (0, 0, 0)
        a = (13, 12, [[white] * 13 for _ in range(12)])
        b = (13, 12, [[white] * 12 + [black] for _ in range(12)])
        report, _ = imgdiff.compare(a, b, cols=12)
        self.assertLess(report["score"], 100)

    def test_review_url_validation(self):
        for bad in ("https://", "https:///path", "http://bad host/x",
                    "https://user:pass@example.com", "https://example.com:99999"):
            self.assertFalse(reviews.valid_url(bad), bad)
        self.assertTrue(reviews.valid_url("https://example.com/review"))
        path = self.write("reviews.csv", "source,url,rating,text\n"
                          "x,https://,1,Too expensive\n"
                          "x,https://example.com/review,1,Too expensive\n")
        rows, dropped, _ = reviews.load_reviews(path)
        self.assertEqual((len(rows), dropped), (1, 1))


if __name__ == "__main__":
    unittest.main()
