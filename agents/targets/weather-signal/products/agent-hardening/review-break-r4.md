# agent-hardening-r4 break review, round 1

Head cc1a37e (one commit on main 98df535), read and run on a detached scratch worktree. Verdict: 0 must-fix, 2 should-fix.
Repro script: `cd review-ah4 && uv run --extra agent python ../ah4x/repro.py` (scratchpad, output below). No Databricks, no network, no live hour.

## Measured
- Cross-process lock (macOS, Darwin 27.2, flock on a second open file description): a child process calling `refused.append` while the parent holds `refused.locked` stays blocked (alive at 1.5 s), and finishes about 1.5 s after the holder is `kill -9`ed, row written. The lock is released by process death, so a crashed replay or hour cannot wedge the other. The launchd hour and a manual CLI both use `Path.home()/Library/Caches/weather-signal/runs-refused.lock`, so they share it.
- Deadline: a process blocked on the lock with `faulthandler.dump_traceback_later(2, exit=True)` exited at 2.1 s, rc 1. A stuck holder cannot carry an hour past its hard deadline. Python's `fcntl.flock` is a plain blocking call, so the wait is unbounded below that deadline, but the lock is held only across a read, a stat and one fsynced append, or the rewrite (2000 still-refused rows rewritten in 0.13 s, lock held for part of that).
- S1 across processes: the replay inserts row A; a separate process appends B during the insert; the replay returns `(1, 0)` and the file holds `['B']`. S1 is fixed.
- S1 with a torn tail: file `A\n{"run_id":"to`, hour appends B during the insert: file ends `['B']`, fragment quarantined, no fusion.
- Duplicates (S2) and bad lines (S3) behave as the tests say.
- Fails on base: the five new tests copied onto main 98df535: 5 failed, 3 passed. Two of them (`test_the_hour_waits_for_the_replay_rewrite`, `test_an_hour_after_a_torn_line_starts_its_own`) fail on base only because `refused.locked` and `refused.append` do not exist; the branch's `controls.txt` shows each part reverted alone fails exactly its own test (read, not rerun here).
- Suite: see the bottom line of this file.

## Should-fix
S1. A line replay quarantines can be lost. `replay` does `os.replace` (the line leaves `runs-refused.jsonl`) and only then appends to `runs-refused.bad`, outside the lock and unfsynced. If that append fails or the process dies between, the line exists nowhere. Repro (measured): put a directory at `runs-refused.bad`, file `{"run_id":"ok"}\nGARBAGE\n`; `replay` raises `IsADirectoryError`, the file is now empty and GARBAGE is in neither place. Fix: write and fsync the quarantine before the replace. Severity low: the line is by definition not a row (no string run_id).
S2. "Verbatim" is not true for invalid UTF-8. `_parse` decodes with `errors="replace"`, so a line `\xff\xfe junk` is quarantined as `\xef\xbf\xbd\xef\xbf\xbd junk` (measured). Same fix point: carry bytes, or say "decoded" in the comment and README.

## Checked, no finding
- Second replay during the first: the prefix check (`now.startswith(first)`) raises and changes nothing; no row lost, since inserted rows are found present next time. A rewrite that happens to start with the same bytes is harmless (inserts are idempotent by run_id).
- Duplicated row: a run_id re-moved aside by an hour after the replay inserted it stays in the file once and is counted as present next replay; no double insert on the table.
- Lock reentrancy: no path takes `locked` while holding it (`append` and the two `replay` sections are separate), so no self-deadlock; same-process flock on a second fd would block, so a nested call would.
- Lock fd is opened by Python with close-on-exec, so the watchdog and Claude subprocesses do not inherit it. Read from source.
- Only `refused.append` writes `runs-refused.jsonl` in `src` (grep); no unlocked writer remains. `_drop_inserted` rewrites `runs.jsonl`, not this file.
- Not run: replay-refused against Databricks; flock on a network or iCloud volume (`~/Library/Caches` is local).
- Test strength: `test_the_hour_waits_for_the_replay_rewrite` holds the lock from the same process on a second fd, so it does exercise the flock conflict (passes, and the branch's control removing the lock fails it).

Suite (once, `-m "not integration and not live"`, my first attempt with a bare `pytest -x` stopped at the Databricks Connect import error and was discarded): 1119 passed, 55 deselected, 245 s, load 10 to 16 at start. No load generator.
