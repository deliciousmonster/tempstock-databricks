# Break review r1 (agent-guard-tz)

Head a84a7c2 (fix 299d767), base `ui` ef0da3e. Read on a scratch worktree at
`/private/tmp/claude-502/-Users-jrepp-Developer-tempstock-databricks/e140b65a-22b2-4f90-8347-4830defab960/scratchpad/bk`.

## Verdict

No must-fix. Three should-fix. Nothing reproduced that loses data, writes wrong data or breaks the deploy path.

## Measured

- Unit suite on the copy: `uv run --extra agent pytest -q tests/unit` gives 1037 passed.
- Gate: `developer gates all --profile python --dir . --base ui` passes.
- (d) Leg stripping on the new test file (8 tests). Base `store.py`: 2 fail (guard, inputs). Base `hour.py`: `connect_spark` leg fails. Base `jobs.py`: `spark_session` leg fails. Each leg fails for the claimed reason (a naive value in the host zone), and each fix file is defended by a failing test. Replacing `_instant` with a naive-means-UTC reading fails the same two tests, so the process-zone contract is pinned, not just the shape.

## (a) Other session openers

Source openers outside `connect.py`: `evals/agent/run_eval.py:149` (direct `DatabricksSession`), and `tests/integration/{conftest,test_agent_contract,agent/test_agent_identity}.py`. `ui/snapshot_job.py:92` uses the cluster `SparkSession` (session zone UTC). `cli.py`, `train.py`, `bootstrap/command.py`, `jobs.py:241` all go through `jobs.spark_session`, so they route through `connect.session`.
`run_eval` binds only aware datetimes (`BASE` is UTC) and reads `target_date`, `rationale`, `action`; no timestamp it collects is compared. Harmless today; recorded as S1.

## (b) Process-wide TZ

- No `datetime.now()` without a zone, no `localtime`, `strftime`, `mktime` or `tzlocal` in `src`. The NYSE calendar is built from `open_utc`/`close_utc` with explicit UTC (`calendar.py:69`). `hour.py`, `worker.py` and the deadline use UTC or monotonic clocks. The launchd minute is launchd's own schedule, not read from the process zone.
- Code that assumed UTC for collected naive values (`asof.py:23`, `check_report.py:110`, `worker.py:78`) was wrong on an MST host and is right now.
- crewkit's env window (`agent_sdk.py:207`) clears `os.environ`, so `TZ` is absent for its duration. Measured on this Mac: `time.localtime` follows `os.environ` without a `tzset` call (17 vs 0 hours), so the zone is the host's inside the window and UTC again on exit. Only `connect` runs in that window, no Connect read or bind; not a defect.

## (c) Written rows (read-only SELECT, profile weather-signal, warehouse 5614ef5d495acf76)

- `dev_signals.recommendations`: 7 rows, `as_of` 2026-11-19T06:30:00Z for all, `written_at` 06:44:19 to 06:44:35Z (server `current_timestamp()`, session zone `Etc/UTC`). The as_of is an aware datetime bound into the MERGE; it is the instant that was meant.
- `dev_app.v_ui_agent_runs` and `agent_runs`: four rows for as_of 06:30Z. Three `guard_hold` (06:35, 06:37, 06:40Z) and one `ok` started 06:43:09Z, finished 06:44:41Z, 92 s, matching the log lines in `live-run.txt`. `insert_run` binds `str(aware iso)` cast to the column type, so it never depended on the process zone.
- No naive datetime is bound into a MERGE on the agent path. The earlier pre-fix guard_hold rows are correct instants too.

## Should-fix

- S1. `evals/agent/run_eval.py:149` opens Connect by hand, so it is the "opened another way" case `docs/agent.md` names. Route it through `connect.session("weather-signal")`. The integration fixtures too, if they ever read a TIMESTAMP.
- S2. `pin_utc` runs after `setup_logging`, so one `runs`/stderr log changes zone midway: lines before the session print MST, later lines UTC, with no offset in the format. Pin at process start in `worker.main`, or log with an explicit `Z`.
- S3. The test passes with `time.tzset()` removed from `pin_utc` (measured: 8 passed), because macOS re-reads `TZ`. The call that matters on other platforms is unpinned. Expected, not measured: a Linux CI would still pass, so the test cannot show the call is needed.
