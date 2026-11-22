# Findings

Defects found here, filed or not, each with its evidence paths under `evidence/`.

- 2026-11-18 developercrew: `developer gates fails-on-base` times out at 300 s on weather-signal (each fresh worktree resyncs its venv), so it gives no verdict; Engineers fall back to a hand run. Evidence: agents/evidence/2026-11-18/ui-build/gates-bce323e.log.

- 2026-11-18 (measured): Free Edition caps Databricks Apps per day. The dev App's compute stopped at 07:26Z "due to workspace or account status", and `bundle run ui_app` at 16:41Z refused: "you have hit your free daily limit. Please come back again tomorrow." The AI/BI dashboard is unaffected. The owner raised the limit; the App started at 16:52Z (RUNNING, deployment SUCCEEDED).

- 2026-11-18 18:40Z (from the workato Lead, unverified here): the owner's Workato demo calls Alpha Vantage 3 times an hour since 17:38Z, possibly with the same key as ~/.config/alphavantage/API_KEY; its 18:38Z calls got a non-success body. weather-signal made no Alpha Vantage call after the dev ingest run at 2026-11-17 21:07Z (ingest PAUSED). If the key is shared, weather-signal's hourly CDW plan (24 of 25 a day) and Workato cannot both run; the owner decides.

- 2026-11-18 (measured, bootstrap repro r1): on dev, the agent principal has no USE_SCHEMA on `workspace.dev_gold`. The main bundle's `gold_grants` replaced the grant `setup` made, and only MODIFY on `recommendations` remains. The agent can't reach gold until grants move into the bundle variables. To fix in the bootstrap revision and before the agent review.

- 2026-11-18 (measured, UI Engineer): `CREATE OR REPLACE VIEW` on `dev_gold.v_ui_backtest` dropped the App principal's SELECT, which was granted again by hand. Any `setup` that replaces a view drops its grants. Sent to the bootstrap design for round 3.
- 2026-11-18 (measured, UI Engineer): two full-suite failures on `ui`. `bundle validate` fails on the CLI 1.26.0 deprecation warning for `development: true` (the test expects "Validation OK"). `test_dev_schedules_paused` fails because the backtest job has no schedule. Both are foundation-side follow-ups.
- 2026-11-18 (measured, foundation Engineer): binding the backtest job's `run_as` to `weather-signal-runner` returns 403; the owner's user lacks the `servicePrincipal.user` role on that principal. Prod's `run_as` needs the same role, so the first prod deploy fails until the owner grants it (owner act). Dev job still runs as the owner.
- 2026-11-18 (measured, foundation Engineer): a bare NaN anywhere in `features` JSON makes `get_json_object` null the whole document (2013-07-05 lost its anomaly in the view). Fixed at foundation-r2 0cfe904 (NaN written as null).
- 2026-11-18 (read, foundation Engineer): day-of-year normals shift every leap-year day after Feb 28 by one calendar day, and Dec 31 of a leap year (day 366) has no normal. The live forecast index has the same flaw. Pipeline change, not yet made.
- 2026-11-18 (Lead): `ui` c06d5e9 unit run once gave 2 failed / 582 passed, then 584 passed on rerun; flaky pair not named. Watch.
- 2026-11-18 (measured, bootstrap review r5): dev's 1991-2007 observed rows (310,250 of 554,500) were loaded outside the backfill plan, whose ERA5_START is 2013-06-27. A recreation from the code alone would have no normals years. Bootstrap's build must fetch them (or seed them from the archive).
- 2026-11-18 (measured, foundation Engineer): with run_as = weather-signal-runner, backtest run 345709704131560 failed before any code ran: serverless couldn't read the bundle wheel under /Workspace/Users/<owner>/.bundle/weather-signal/dev/artifacts (owner and admins only). Prod puts its root in the owner's folder too, so every prod job would fail the same way (expected, not measured). Lead: grant the runner CAN_VIEW at bundle level on run_as targets; Engineer building it.

- 2026-11-21 5:05 pm MST: proof-4 refused to start: proof-3/run.json keeps bootstrap_rc 1 because its resumes ran bare `bootstrap`, which never writes the proof record; the guard then reads proof-3 as unfinished. Worked around with `proof finish` on proof-3. Should-fix: a successful bare bootstrap after a recorded destroy should close the pending record, or the refusal should say a bare bootstrap does not count. Evidence: scratch proof-4.log (first attempt), src/weather_signal/deploy/proof.py:296.

- 2026-11-21 9 pm MST: the recorded MCP session (evidence/2026-11-21/mcp-session) ran as the owner's weather-signal profile, which can write through dbsql; only sql_gate.py and a two-tool allowlist bounded it, since a weather-signal-reader principal does not exist. Should-fix: a read-only principal for MCP sessions, and a recorded refused write.

- 2026-11-22 8:42 am MST: the dev App was down ("App Not Available"; compute stopped "due to workspace or account status"), the second such stop after 2026-11-19. `databricks apps start` redeployed the last deployment; RUNNING at 8:45 am. The outage falls inside the TASK-042 soak window.
- 2026-11-22: the two agent crashes Genie reported (6:47 and 7:47 am MST) are SparkConnectGrpcException RETRIES_EXCEEDED in ~/Library/Logs/weather-signal/agent.log, during the same workspace stop that took the App down; the 8:40 run reconciled them and ran ok. Transient, no code change.
