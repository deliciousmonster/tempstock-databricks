# deploy-ready-r2: break review r1

Reviewed `deploy-ready-r2` ef0da3e against base `ui` be8e612 on a detached scratch worktree. POC rules: must-fix only for data loss, wrong destroy, quota burn, a leaked secret or a broken deploy path.

## Verdict

No must-fix reproduced. Three should-fix. The App now has a dependency edge on the volume, no other var-built name points at a bundle-managed object, and each r1 item 1-6 fix holds under the probes below.

## Measured

- `developer gates all --profile python --dir <copy> --base ui`: pass.
- `uv run pytest tests/unit -q`: 837 passed, 2 skipped. The fails-on-base gate was not rerun; the branch's evidence was read, not rerun.
- Read-only Databricks only: `bundle validate`/`plan -o json` and `jobs list --name`. No deploy, no data-source call, no write to `~/.databrickscfg`, no touch of the data folder.

## (a) Ordering from empty

`bundle plan -t scratch --var schema_prefix=zr2_ ...` (a prefix with no workspace folder, so empty state) and `-t prod` with empty prefixes, `-o json`, `depends_on` read per node:

- `apps.ui_app` depends on `schemas.app` and `volumes.ui`; `volumes.ui` depends on `schemas.signals`. Volume before App holds. The resolved `WS_UI_SNAPSHOT` is `/Volumes/workspace/zr2_signals/ui/snapshot.json` and the `uc_securable` name `workspace.zr2_signals.ui`, equal to the old var-built strings.
- Schemas before volumes (`raw_files`, `ledger`, `seed` on `raw`; `ui` on `signals`), the pipeline (`daily`, `ops`, `raw`), the model (`signals`), the dashboard (`app`), `score` on the pipeline. No cycle: the grants nodes of `schemas.signals`, `schemas.app` and `volumes.ui` depend on the App, the App on the volume, none on a grants node.
- Remaining var-built references, none a deploy edge: the pipeline's `weather_signal.raw` and `.seed` paths name volumes `raw_files` and `seed` by string (read at pipeline run, after the deploy); job parameters carry `--schema-prefix` and the code builds names at run time; `secret_scope` and `owner` are names the jobs read at run time. The pipeline gets its schema edges from `${resources.schemas.*.name}`. Prod has the `ui` volume and no App, and plans clean.

## (b) Pause state

The deployed read works: `databricks jobs list --name dev_weather-signal-ingest` returns `settings.schedule.pause_status`, and `--name weather-signal-ingest` (the prod name) returns an empty list, so a dev job never answers for prod (exact match, measured). `schedules.scheduled_jobs` lists ingest, score and ui_snapshot. A paused or absent prod stays paused, a live prod ends live, a mix and an unanswered list stop before any deploy (tests, plus read of `phases._schedules_live`). Scratch is never live; dev always goes live.

1. **A live prod interrupted between the bundle and live phases stays paused on the rerun.** A live prod with a real change deploys `PAUSED` in `bundle`; if a later phase stops (a failed catch-up now stops it, since failures raise), the rerun reads `paused`, caches it, and ends with `live: schedules stay paused on prod`. Only `--live` recovers it, and the run exits 0. Reproduced with a throwaway test built on `test_rerun_keeps_pause.py`: `uv run pytest <probe>` where the probe drives `only("bundle")`, sets `ws.jobs` to the deployed `PAUSED`, then drives `only("bundle","live")` and asserts `ws.deployed["pause"] == "UNPAUSED"`; it fails with `'PAUSED'`. Dev recovers on the next rerun; prod does not. The design note says the pause window exists but not that a stop makes it stick. Cheap fix: deploy a live prod with `UNPAUSED` when only the plan's changes are not schedule fields, or print "prod is paused; rerun with --live" when the read says paused and the run began in a state it paused.

## (c) Settling bound

2. **A stale seed turns a normal unsettled close into a failure.** `settled_too_long` ages from `end`, which is the fetch date of the last landed history (`history.attempt_for` slots on `now.date()`). A ticker whose last landing is more than three sessions old and whose newest close is not yet in Yahoo fails, though the gap is the seed's age and not the source's. Measured: `settled_too_long(cal, date(2026,11,9), due, now)` at 21:30 UTC on 2026-11-18 returns `True`; with end 11-17 it returns `False`. The window is the hours after a close, so a bootstrap seeded from a week-old folder fails once and passes on rerun. Normal operation (daily landing) stays far inside the bound: a Friday gap seen on Monday, a long holiday weekend and Good Friday all age under five days by read of `calendar.py`, not run across a year. Age the settling from the due session's close instead.
3. **The ERA5-hour job now fails on a transient throttle.** `code = 1 if cu.failed` is the intent of r1 item 9; the cost is an owner email once a day for a throttled Yahoo call. A note, not a defect.

## (d) Agent secret

Held: the stage file (mode 0600) holds the config plus the section before the create, the secret goes stdout to file only, `os.replace` targets `cfg_file.resolve()`, an `OSError` after the create deletes it by id (argv holds the service principal and secret ids), the unparsable-config path names the file only, non-macOS stops before the create, and a done mac mints nothing. No secret in argv, stdin, a say line or the stage file's leftovers (the `finally` unlinks it).

4. **Ctrl-C or SIGTERM between the create and the rename orphans the secret.** `_write_profile` catches `OSError` only. Measured with a probe on the `fresh_mac` fixture with `agent.os.replace` raising `KeyboardInterrupt`: 1 create, 0 deletes, the rerun makes a second. The window is the fsync and the rename (milliseconds); the design note concedes a kill but not a catchable interrupt. `except (OSError, KeyboardInterrupt)` with a re-raise after the delete covers it.

Note, not a defect: on Linux a `dev` run stops at `agent` with exit 2 and never reaches `live`; the README now says macOS only.

## Not run

Nothing against a workspace beyond the read-only calls above. Free Edition secret creation, the `secret` and `id` field names (read from the SDK's `CreateServicePrincipalSecretResponse`, not from a live create), launchd load, and a real deploy order are the Lead's devops run.

## Should-fix count

3 (items 1, 2, 4), plus two notes (item 3, the Linux stop).
