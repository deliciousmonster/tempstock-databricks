# agent-hardening-r3 break review, round 1

Head f873233 (one commit on main 6083385), read on a scratch worktree. Verdict: 0 must-fix, 3 should-fix.

## Measured
- Full suite (command as briefed, load 12 to 55): 1105 passed, 1 failed. The failure was tests/ui/test_history_backtest.py::test_the_one_year_control_zooms_to_a_year_with_month_ticks, headless Chrome exited 2 under load; it passed alone in 3.4 s. The branch touches no UI file. tests/process passed whole, including test_deadline.
- test_deadline.py::test_group_leader_takes_a_sigterm_deaf_child_with_it: the branch changes neither deadline.py nor the test (git diff main..HEAD empty on both). Its 3 s window is the only fragile part; the branch's own evidence shows it failing on main 3 of 3 under load. The branch adds one datetime.now() and a subtraction to worker startup; no measured worsening. Not made worse.

## Should-fix
S1. replay can lose a row a concurrent hour moved aside (data loss, narrow window). replay() reads runs-refused.jsonl, inserts row by row, then os.replace()s a rewritten file; a row `_reconcile` appends during the inserts is overwritten and exists nowhere else (runs.jsonl already dropped it). Repro (measured):
  `cd review-ah3 && uv run --extra agent python ../repro_race.py` prints `(0, 1)` then `['A']`; row B, appended while A was being inserted, is gone. Window is the replay's Spark time; needs an hour that moves a row at the same moment. Fix: re-read the file just before replace and carry over lines not in the first read, or append a replay lock beside the hour's.
S2. Duplicate lines for one run_id in runs-refused.jsonl (a crash between the append and _drop_inserted, then the next hour moves it again) make replay call insert_run twice and report `(3, 0)` for two rows. No double insert on real stores: SparkStore.insert_run is MERGE ... WHEN NOT MATCHED on run_id, FileStore checks first (read from source, not run against Databricks). Dedupe by run_id in replay so the count is true.
S3. replay trusts every line: a line that is valid JSON but not an object, or lacks run_id, raises in the comprehension/KeyError before anything is replayed, and the torn-line skip in runlog.read means a rewrite silently drops a torn last line. Read from source; low odds.

## Checked, no finding
- Lost rows in _reconcile: append to refused (fsynced) precedes _drop_inserted's rewrite, so a crash between the two leaves the row in both files, never neither. Rows with no or naive started_at are kept for ever (log grows, no loss; pre-existing).
- Replay inserting a row that should stay refused: a row the table still refuses raises and stays; the "refused" key is stripped before insert (tested). Rows aged out at 7 days for a transient error are inserted, which is the stated intent.
- Wall clock: Hour.now() is UTC, so DST cannot move it (MST has none anyway). An NTP step or wake adjustment of more than 15 min inside one run would hold the re-read (forward) or lengthen the window (backward); that is the intended trade for sleep, and macOS slews small offsets. Not run, reasoned.
- --seams: skew = seams.now minus wall at start, so `now` keeps a seamed start; process tests test_launch_gate (now) all passed. clock_offset_s now moves only Budget (SOFT_S, direct fallback), no longer the 900 s read limit; test_fallback test_f still passes because it targets Budget. No process test drives the 900 s limit through the offset.
- Legitimate hour held: elapsed runs from started_at (the worker's own start), and a launchd start after a sleep gets its own started_at and as_of, so a late-but-fresh start is not held. A hold needs a pause of more than 900 s inside the run.
- Empty-log prune: test_a_log_left_with_no_line_is_rewritten_empty passes.
- Not run: the replay-refused CLI against Databricks (no live calls).
