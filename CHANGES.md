# Changes

## 0.2.0 (unreleased)

- Fixed: `--out-file` no longer crashes the output thread or kills the command with a broken pipe. All output of the command is shown and captured.
- Fixed: output larger than the pipe buffer (about 64 KB) no longer makes runit hang. This was fixed on main by streaming stdout and stderr (PR #1). The 0.1.4 release still has the hang.
- Changed (new in 0.2.0): runit exits with the exit code of the command (128 + N for signal N, 127 when the command is not found, 126 when it cannot be executed, also for a script without a `#!` line). Before, it exited with 0; use `runit ... || true` if a script relies on that. The report's `Exit Code` shows the same value, with the signal name for a signal (for example `143 (signal 15, SIGTERM)`).
- Fixed: an `--out-file` that cannot be written, or a full stdout, now gives one error line instead of a traceback. For a full stdout, runit keeps the command's exit code. For an unwritable `--out-file`, a non-zero exit code of the command wins; otherwise runit exits 1. `--out-file` is written before the report goes to the terminal. When the stdout reader goes away (`runit yes | head`), runit stops quietly.
- Changed: `--plot` now uses the plotext 6 API, and the plotext dependency is `plotext>=6.1,<7`. plotext 5.x is no longer supported: its module-level API is gone in 6, and runit keeps one code path. Charts were silently skipped under plotext 6 before. Charts are now built with `figure.build()` and printed to stdout, so `--out-file` captures them.
- Tests: added regression tests that run the installed `runit` command for these cases.
- Changed: the lowest supported `psutil` is now 5.8.0 (tested). Before, any version was allowed.
- Changed: CI and release builds install exact, hashed versions from the new `requirements.lock` (replaces `requirements.txt`). GitHub Actions are pinned to full commit SHAs, and the runner and Python versions are pinned exactly. A new `tests-min` job runs the test suite with the oldest supported dependencies (`constraints-min.txt`) on Python 3.9.25.
