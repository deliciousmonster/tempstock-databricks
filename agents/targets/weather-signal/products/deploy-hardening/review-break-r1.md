# deploy-hardening break review, round 1 (head 1da6250, scratch copy review-dh)

Read from source and driven against the fake workspace; nothing ran against Databricks, no `proof plan`
or `run`; the branch's own `plan-dry-run/plan.md` was read instead.

## Must-fix (1)

M1. Files landed after the archive listing are destroyed unarchived. dev schedules are UNPAUSED
(`databricks.yml` dev `schedule_pause`), the ingest job runs hourly at :05 and writes raw and ledger
files. `run` lists and downloads (`archive`), then `teardown` runs `_guard_state`, `_warehouse` and
`bundle destroy` (minutes) with no pause and no second listing. Anything written in that window is
lost, and the raw previous-runs forecasts are not refetchable.
Repro (measured, fake workspace): `tests/unit/bootstrap/test_break_r1.py` in the scratch copy; it
adds a raw file to the listing after `proof.archive` returns, calls `proof.run`, and asserts that
`bundle destroy` ran and the file is not under `out/archive`. Passes (the file is lost).
Fix shape: pause dev schedules before the archive (or re-list immediately before destroy and Stop
on any file not archived), and cancel running dev runs.

## Should-fix

S1. Live Delta tables are destroyed unarchived: `signals.signal`, `recommendations`, `agent_runs`,
`recommendations_eval`, `signal_backtest` (written by the hourly score job and the agent). Only two
volumes are archived; `plan.md` does not list the tables. State this as an accepted loss or export them.
S2. `archive` writes `out/archive/<vol>/<path>` with `write_bytes` and no existence check, and `run`
accepts a reused `--out`: a rerun after a failed verify re-archives the reprovisioned volumes over
the first run's copies where paths collide (AV slots `alphavantage/<day>/<hh>.json`), and
`archive.txt`, `before.txt`, `bootstrap.log` are overwritten. Use a per-run folder or refuse a non-empty archive.
S3. `proof run` takes no lock. `bootstrap` holds `sender_lock(~/.local/state/weather-signal/bootstrap-dev-dev_)`;
a concurrent dev bootstrap runs under the destroy, and the proof's own child returns 75 (Busy) after the
destroy if one holds it. Check the lock before archive.
S4. `proof plan` is not strictly read-only: `genie.found` calls `forget`, which unlinks the local
`genie-dev-dev_.json` record when the list shows the space (and `plan` calls `found` twice). Local state only.
S5. `volume_only` compares path and size only; a volume raw file with the same size and different
content as the data folder's is not archived. `list_volume_sdk` returns `{}` for a missing root, so a
mistyped or absent volume archives nothing and passes.
S6. The ledger is archived and not restored; bootstrap seeds only `raw`, so the dev AV and Yahoo
ledgers start empty and slots already claimed today can be claimed again (shared AV key).
S7. `/healthz` bearer: plausible (U2M OAuth token from `databricks auth token` is accepted by the
Apps proxy; a PAT profile yields "no token" and fails the check, named). Not measured. The check
is `200` and `"serving"` in 200 bytes, so a 200 sign-in page fails; acceptable. `_launch_agent` checks
the Python's directory and prefix but not `WEATHER_SIGNAL_PROFILE`.
S8. Agent Ctrl-C cleanup: the delete targets only the secret id this run created and runs only while
the interrupt is inside the `try`; an interrupt after `os.replace` returns but inside the `finally`
(`tmp.unlink`) would delete the secret the just-written profile holds. Window is one syscall; unreproduced.

## Checked, no defect found

- Guard is fail-closed: unknown resource type, missing name field, non-dev catalog, or a prefix
  lookalike (`prod`, `t9_`, `weather-signal`, `dev-` on a schema) is refused before any write; `dev_` as
  a substring of a longer name passes only as a prefix (`startswith`). It reads the deployed state,
  which is what the direct-engine destroy deletes (19 resources in the branch's plan-dry-run).
- Genie trash is by exact title `dev_weather-signal`; the principals, agent secret, profile, the
  warehouse, prod and `~/Developer/tempstock/data` are not touched (the data folder is read for `stat` only).
- Failed archive (unreadable, absent, wrong size, listing error) Stops with exit 1 or 1 before destroy.
- Half-finished runs: destroy with no deployed state skips to the Genie trash and residue wait, so
  a rerun resumes; a residue timeout Stops after 900 s without deleting non-bundle `dev_` objects.
- verify checks every claim named: phases (exit 0, each line done/ran, no stopped), every table
  count, each job once and the scheduled UNPAUSED, App RUNNING/ACTIVE/SUCCEEDED plus /healthz,
  agent profile signs in as the SP, plist Python and prefix plus loaded, first PERIODIC score run
  SUCCESS after the bootstrap end. The first agent-run assertions are separate.

## Suite


Measured: the named suite gave 1119 passed in 277 s on 1da6250 (the first run; a rerun was stopped).
