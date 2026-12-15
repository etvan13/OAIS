# Tests

From the repository root, run `python -m unittest Spacecraft.test_spacecraft -v` for the spacecraft integration suite. For the broader OAIS suite use `python -m unittest discover -s tests -v` (PTY cases require POSIX and optional `pexpect`). The full historical suite is not certified green. `legacy/` preserves historical tests outside the ordinary root unittest discovery; the pole-pruning test requires the absent `tools/prune_legacy_poles.py` migration utility. No test implementation has been rewritten. If using pytest, exclude `tests/legacy` explicitly.
