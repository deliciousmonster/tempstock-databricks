# Break review r1: agent-timing (head 0e87f7d, base ui a84a7c2)

Verdict: no must-fix. Four should-fix. Read from source unless marked measured.

## (a) Unverified data or an earlier hour's verify
- `SparkStore.guard` returns ok only when `open_incident is False` and `_instant(post_verified_as_of) == as_of`.
  An earlier hour's verify gives `unverified`; null gives `unverified`; no row or a null incident gives `incident`.
  Measured: `tests/unit/agent/test_connect_utc.py::test_guard_holds_otherwise` (4 cases) passes.
- The view yields a value only when every guarded table has one (`min`), so one table behind holds the hour.
- `run_hour` runs the turn only for `GUARD_OK`; non-hourly runs skip the guard as on base.
- Gap (should-fix 1): `poll` reads inputs at :40, then the hour may wait up to 15 min for the guard. Inputs are
  never re-read after the verify, so a signal row rewritten between the read and the verify (a score re-run for
  the same as_of) is explained from the older read. Not reproduced; the base had the same order with a window of
  seconds. Re-reading `store.inputs` once the guard returns ok closes it.

## (b) Deadline fit
- The last guard read starts at elapsed <= 900 s (`_next_wait` sleeps only if `elapsed + step <= 900`) and never
  after :55 (`left <= 0`). After a read at 900 s, `turn_s` = min(150, 1200-900-60-75 = 165) = 150, so the turn
  ends by about 1110 s and the 75 s reserve covers the MERGEs by 1185 s; the faulthandler fires at 1260 s and
  the SIGKILL backstop at 1275 s. A slow read is counted: `turn_s` uses the elapsed after it, and the turn is
  skipped below 30 s left. A read that hangs past 1260 s hits the watchdog and reconciles as `deadline_killed`
  (as a hung `inputs` read did on base).
- Late start: a worker begun at :50 stops at :55 whichever limit comes first. Measured only for the 900 s limit
  (fake clock, 16 reads, then `guard_hold`). The :55 limit is not exercised by any test because
  `datetime.now` is real in `test_guard_wait.py` (should-fix 2).

## (c) Overlap with the next :40
- Worst case a worker lasts 1275 s (about 21 min) against a 60 min period. launchd does not start a second
  instance of a running job anyway, so reconcile never sees a live peer's `started` line as `crashed`.
- Reconcile runs before the poll and the wait, so a slow hour does not delay it.

## (d) Incident or unreadable guard
- Incident (or no row, or null `open_incident`): returned on the first read, no sleep. Measured:
  `test_an_open_incident_holds_without_waiting` (1 read, clock 0.0).
- Guard read raising (measured, scratch probe): a Connect error on the 3rd read propagates out of `run_hour`,
  `_guarded` records `crashed` (rc 1), no turn, no table row until the next hour's reconcile. It holds at once but
  as `crashed`, not `guard_hold` (should-fix 3, same as base on the first read). The wait makes it likelier,
  with up to 16 reads per hour.

## (e) Tests on base
- Measured: the three changed test files copied onto a84a7c2 give 5 failed, 3 for `test_guard_wait.py`
  (`'guard_hold' == 'ok'` twice, `1 > 1` once) and 2 or more in `test_connect_utc.py` (`SparkStore` has no
  `guard`). `test_an_open_incident_holds_without_waiting` passes on base by design (a regression guard).
  Should-fix 4: the `guard_ok` shim in `Guarded` exists only so the base can run the test; harmless, but it
  is dead on the branch.
- `tests/process/agent/test_deadline.py::test_group_leader_takes_a_sigterm_deaf_child_with_it`, box load 8 to 10
  (a peer's rustc build running): on this branch 1 pass and 2 fails in 3 runs; on base a84a7c2 3 fails and 1 pass
  in 4 runs. The change touches neither `deadline.py` nor that test (diff against base is empty for both).
  The test has a 3 s window for the child to die and fails under load; the engineer's three clean reruns were
  luck. Not caused by this branch.

## Gates and suite (measured, scratch copy)
- `developer gates all --profile python --dir <copy> --base ui`: pass.
- `uv run --extra agent pytest tests/unit`: 886 passed.
- Without `--extra agent` the process test skips ("needs the agent extra"); the engineer's evidence ran with it.

## Should-fix
1. Re-read inputs after the guard returns ok (stale read across a wait of up to 15 min).
2. Test the :55 stop (patch `hour.datetime` or build `as_of` from the fake clock) and a worker started at :50.
3. A raising guard read ends as `crashed`; catch it in `await_guard` and hold as `guard_hold` with the error text.
4. Drop the `guard_ok` shim from `Guarded` once the base check is recorded.

Not a finding: `error` now reads `v_guard_hold: <state>`; nothing in app, dashboards or src matches the old bare
string.
