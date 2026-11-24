# App restore, dev, 2026-11-23 (evening, MST)

Target `dev`, profile `weather-signal`, prefixes `dev_` and `dev-`. No destroy, no prod.

## Starting state

- `dev-weather-signal-ui`: app_status UNAVAILABLE, compute ACTIVE, active deployment FAILED.
- The first bootstrap rerun, 8:36 pm, stopped in the bundle phase: "bundle: still not done after its
  run". After its deploy the plan still showed `resources.apps.ui_app`,
  `resources.schemas.app.grants`, `resources.schemas.signals.grants` and `resources.volumes.ui.grants`.

## What the plan showed (measured, `bundle plan -o json` with bootstrap's vars)

- `ui_app`: the only non-skip field was `config`, old and new equal (`python -m ws_ui` and the four
  env vars), with no `remote` value. The remote state has no `config` key at all.
- The active deployment (8:35:52 pm, created under the owner's login) has no `command` and no
  `env_vars`; its status reads "No command to run and no Python file found". So did the one at
  8:35:35 pm. The agent's deployment at 2:49 pm (a service principal, "no files found") carried
  a command. The two from 8:35 pm came before bootstrap's deploy started (its held-live record is
  stamped 8:36:58 pm), so bootstrap didn't make them; this work didn't trace where they came from.
- Each of the three grants: the only change was the App principal entry, the new side the
  unresolved `${resources.apps.ui_app.service_principal_client_id}`, the remote side the App's
  principal with the same privileges. They're listed because they depend on `ui_app`, which is
  updating; the grants themselves already matched.
- The four jobs also showed an `edit_mode` update, EDITABLE on the remote against UI_LOCKED. The
  hand `databricks jobs update` at 8:38 pm left them EDITABLE.

Cause (inferred from the above, not from CLI source): the remote's App `config` is read from the
active deployment, and `bundle deploy` doesn't create a deployment, so a commandless active
deployment keeps `ui_app` and its three dependent grants in every plan. Only a
`bundle run ui_app` clears it, and the app phase that runs it comes after the bundle phase, which
can't finish. The CAN_MANAGE grant and the phase ordering inside the deploy weren't the cause: the
App's permissions showed no change.

## What ran

1. 8:40 pm: `databricks bundle run ui_app` with bootstrap's vars (`schedule_pause=UNPAUSED`,
   warehouse `5614ef5d495acf76`, catalog `workspace`). Exit 0, "App started successfully"; the
   new deployment, which carries the command, SUCCEEDED. Replanning showed only the four jobs'
   `edit_mode`: the App and all three grants dropped out.
2. 8:43 to 8:53 pm: `weather-signal bootstrap --profile weather-signal --target dev --seed-from
   ~/Developer/tempstock/data` from the main checkout. Exit 0. The bundle phase deployed the jobs
   paused, the app phase redeployed (the digest stamp had been moved aside) and rewrote
   `app-dev-dev_.digest`, and the live phase redeployed with schedules UNPAUSED and cleared the held
   record. The gitfolder phase stopped: a plain workspace DIRECTORY sits where the Git folder should
   be. That's outside this task and was left alone.

## End state (measured, 8:54 pm)

- `databricks apps get`: app_status RUNNING, compute ACTIVE, active deployment of 8:52:45 pm
  SUCCEEDED, with its command.
- Jobs `dev_weather-signal-{ingest,score,train,ui-snapshot}`: all UNPAUSED, edit_mode UI_LOCKED.
- `bundle plan` with bootstrap's UNPAUSED vars: 0 changes across 36 entries.
- The App URL, fetched with the CLI profile's OAuth token (read into a mode-600 file and then
  deleted): `/healthz` 200, `/` 200 html, `/api/status` 200, `/api/calls` 200 with 2 calls (as_of
  2026-11-22 and 2026-11-23 at 23:30 UTC), both `hold`.

## Code change (branch `app-restore`)

`bundle_run` in `src/weather_signal/deploy/phases.py` replans after its deploy. If `ui_app` is
still there, and `--skip-app` isn't set, it runs `ui_app` itself, through `app_run`, which also
writes the digest stamp. The bundle phase's recheck then passes, so a rerun recovers from a
commandless deployment unaided. Tests: one in `tests/unit/deploy/test_phases.py` fails on main
and passes on the branch, and a second checks that `--skip-app` never runs the App.
`tests/unit` and `tests/contract`: 1443 passed. The developer gates pass. The live rerun above ran
main's code, not the branch's.
