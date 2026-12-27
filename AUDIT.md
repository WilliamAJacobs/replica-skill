# Replica Skill v1.1.0: hardening notes

Fork: WilliamAJacobs/replica-skill. Upstream: Jake Schincariol, MIT license.
Audited baseline: 77c9436fb3d18c3d58169efb8caf4fe906b0dc51.

## Fixed findings

| Finding | Remedy |
| --- | --- |
| Missing scan root falsely returned clean | Require an existing directory; scan errors return exit 2. |
| Scan could follow symbolic links outside the project | Refuse linked roots, linked files/directories and special files encountered in the scan. |
| Skipped mandatory features could pass | Count them as incomplete; require-ready enforces mandatory completion and an 80+ feature score before deployment. |
| Invalid contrast pairs could falsely pass | Validate pair structure, size and nonempty list; invalid input returns exit 2. |
| Invalid screenshot grid arguments could crash | Reject invalid widths, columns and tolerance; include the right edge in the grid. |
| Malformed feature CSV could crash | Strict CSV parsing and explicit rejection of surplus fields return exit 2. |
| Incomplete review links could pass | Validate HTTP(S) URL structure, host and port; reject embedded credentials. |

## Verification

Run `python3 -m unittest discover -s tests -v` from the repository root.
The suite includes the 57 original tests plus 10 regression tests.
The GitHub Actions workflow runs on pushes, pull requests and manual dispatch
with read-only repository permissions and Python 3.8, 3.12 and 3.13.
The legacy 3.8 test uses Ubuntu 22.04 because Ubuntu 26.04 does not
provide that interpreter; use a supported Python release for new projects.

The Python utilities use the standard library; none requires network access.
The URL checks validate syntax, not the existence or authenticity of reviews.
The sweep is a branding check, not a general secret scanner or a sandbox:
only scan trusted, stable project trees, and review intentionally excluded
files and binary assets separately. Do not run on sensitive directories.
Use ordinary, trusted PNG files; the PNG parser is not a hardened image
decoder. The tests validate tools and plugin metadata, not actual Claude
installation, generated applications, or production deployment.
