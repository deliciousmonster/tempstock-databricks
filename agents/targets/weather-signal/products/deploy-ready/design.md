---
slug: deploy-ready
target: weather-signal
task: build_change
branch: deploy-ready off ui 04e10f6, worktree .worktrees/deploy-ready
plan: plan.md (owner, 2026-11-19: "Proceed")
written: 2026-11-19
---

# deploy-ready: design note

## Invariant

One command from a fresh clone, `weather-signal bootstrap --profile <p> --target <t> --seed-from
<data>`, leaves the target complete and in its intended run state: on `dev` every schedule
UNPAUSED and the Mac's agent installed against `dev_`, on `scratch` everything paused and no
agent, on `prod` paused and no agent unless `--live` is passed. A later `bundle deploy -t dev` does
not re-pause `dev`. A catch-up run that failed to land something fails its job run; one whose only
gap is a session the source has not settled does not.

## 1. Prod train

The plan named grants (`CREATE_MODEL_VERSION` for the runner). Unity Catalog lets a grantee add a
version with `CREATE MODEL VERSION` and tag it with `APPLY TAG`, but setting an alias is the model
owner's alone (docs.databricks.com, "Manage model lifecycle in Unity Catalog", read 2026-11-19;
the SDK's `RegisteredModelsAPI` docstring in databricks-sdk says the same). `train` moves
`@champion`, so no grant set lets the runner train. `CREATE_MODEL_VERSION` is also absent from the
pinned SDK's `Privilege` enum, which the bundle's grant list is checked against.

Chosen: `targets.prod.resources.jobs.train.run_as: {user_name: ${var.owner}}`. The deployer creates
the registered model, so owns it, and `train` runs as that user on every target, as `dev` has run
it (measured on dev: version 1 registered and `@champion` set, 2026-11-19). `score` keeps the
runner and its `EXECUTE`. Test: `tests/unit/test_bundle_schema.py::test_prod_trains_as_the_model_owner_and_scores_as_the_runner`.
`bundle validate -t prod` resolves it to the owner's user name (evidence `bundle-validate-pause.txt`
and the read in the report). Not run: a prod deploy or a prod train.

## 2. Schedules

Mechanism: a bundle variable. `var.schedule_pause` (default `PAUSED`) is each scheduled job's
`schedule.pause_status` (`ingest`, `score`, `ui_snapshot`). `dev` sets it to `UNPAUSED` and drops
`presets.trigger_pause_status`; `scratch` drops the preset and keeps the default; `prod` keeps the
default. Bootstrap passes `--var schedule_pause=...` on every bundle command.

- The bundle phase plans with `UNPAUSED` first where the set goes live; no change there means the
  set is already live and nothing deploys. Any other change deploys with `PAUSED`, so a fresh land
  builds with every schedule off.
- A new last phase, `live`, plans and deploys with `UNPAUSED` on `dev`, and on `prod` only with
  `--live`. On `scratch`, and `prod` without `--live`, it prints that schedules stay paused.
- `--target prod` is now accepted (prefix empty, secret scope `weather-signal`, no App).

What this does not do: a hand `bundle deploy -t prod` re-pauses prod (its default is `PAUSED`), so
prod is live only after `bootstrap --target prod --live`. A rerun over a live `dev` that carries a
real change pauses `dev` from the bundle phase to the `live` phase.

## 3. Catch-up failure semantics

Two defects, read from the source and the dev run of 2026-11-19 (01:05Z, `after.md`):

- `ingest/job.py` `main` returned 1 on a failed catch-up, but a `python_wheel_task` calls the entry
  point and ignores its return value, so the run ended SUCCESS. `main` now raises `CatchUpFailed`.
- `validate.history` refused SPY because its 2026-11-18 close was null four hours after the close.
  A history whose only missing close is the newest closed session now returns flag `settling`;
  `history.attempt_for` maps it to `settling`, the catch-up lists it under `Report.settling` and
  does not count it failed or land it. Any other null or missing close is still a failure. The
  history command retries a `settling` ticker on its throttled backoff.

Tests: `tests/unit/test_catchup_settling.py`.

## 4. The agent phase

`agent` runs after `refresh` and before `live`, on `dev` and on `prod` with `--live`.

- Done: `~/.databrickscfg` (or `DATABRICKS_CONFIG_FILE`) has `[weather-signal-agent]` with this
  workspace's host, the agent's application id and a secret; `current-user me` as that profile
  answers; the LaunchAgent plist names this venv's Python, that profile and the scope's prefix;
  `launchctl print` finds the label.
- Run: with no section, `databricks service-principal-secrets-proxy create <sp id>` makes the
  secret. Its stdout is captured in memory, parsed, and appended with host and client id to the
  config file through a 0600 temporary file renamed into place; no other byte of the file changes.
  The value is never in argv, stdin, a printed line or an error. Then `python -m
  weather_signal.agent install --profile weather-signal-agent --schema-prefix <prefix> --yes`.
- Refusals: a section that names another agent or host is exit 2 and left untouched; a profile
  whose secret does not sign in is Unknown (exit 1), and no second secret is made from an unknown;
  a create the workspace refuses is exit 2 with the one hand step (generate the secret under
  Settings > Identity and access > Service principals, and add the section).
- Mechanism: the CLI profile file, since `launchd.environment` names the profile and the CLI and
  SDK read an M2M secret from it. The secret sits in plain text at 0600, as the CLI keeps it.
- The plist gains `WEATHER_SIGNAL_SCHEMA_PREFIX`: without it the agent read the unprefixed (prod)
  names, which a `dev` workspace does not have.

Not measured: whether Free Edition lets a workspace admin create a service principal secret
(`list` for the agent answered `[]` read-only); the phase's exit-2 path covers a refusal.
Tests: `tests/unit/bootstrap/test_agent_phase.py`, `tests/unit/agent/test_launchd_plist.py`.

## 5. The Connect venv

Chosen: print one command, not create the venv. Bootstrap runs in an interpreter that lacks
`databricks.connect`; making a venv does not change the running process, and a re-exec would have
to carry the scope lock across `exec`. The one command is `UV_PROJECT_ENVIRONMENT=.venv-connect uv
run --no-default-groups --group connect --extra agent weather-signal bootstrap <the same args>`:
`uv run` creates and syncs the venv before running. The agent extra is in it because the
LaunchAgent runs this venv's Python. Preflight and the agent phase print it.
Test: `tests/unit/bootstrap/test_preflight_deploy_ready.py`.

## 6. Provisioning

README "Provisioning from a fresh clone": login, key file, the one command, and each input.
The warehouse was found already; the catalog is now the metastore's `default_catalog_name` when
`--catalog` is not given (read on this workspace: `workspace`), refused as Unknown when not a plain
name.

## Test layers

Unit only, Linux leg: every path above runs against the fake CLI and a temporary home and config
file. No test touches a workspace, launchd or a real secret. `tests/integration/test_bundle_validate.py`
is updated for the pause variable; it runs against the dev workspace and was not run here.
The live proof is the Lead's devops run (teardown, one bootstrap from empty, browser check).

## 7. Break r1 should-fix (r2)

From `review-break-r1.md`: items 1, 2, 4, 5, 6, 8, 9, and the prerequisites and key step of 12.

- Pause state on a prod rerun (S6). Before the bundle phase plans, `bootstrap/schedules.py` reads
  each scheduled job's deployed `pause_status` once (`jobs list --name`, job names read from
  `resources/*.yml`, measured read-only on dev: the list carries `settings.schedule`). All UNPAUSED
  means prod is live, and the run plans and ends `UNPAUSED` as `--live` would; all PAUSED or none
  deployed keeps `PAUSED`; a mix is exit 2, and an unanswered list is Unknown, so neither deploys.
  `--live` is still the only way to take a paused prod live. A live prod with a real change is
  paused between the bundle and live phases, as dev already is.
- Settling age (S8). `catchup.settled_too_long`: a ticker whose landed history ends more than
  `SETTLE_SESSIONS` (3) sessions before the due session, or whose oldest missing session closed
  more than `SETTLE_DAYS` (5) ago, counts failed, with its landed end in `left`. A ticker with no
  history landed is not aged.
- ERA5-hour catch-up (S9). `main` raises `CatchUpFailed` on any failed catch-up, scheduled or asked.
- Agent write (S1, S2, S4). The temporary file, holding the config plus the section's host and
  client id, is written before the create; the secret is added and the file renamed over
  `cfg_file.resolve()`, so a symlinked config keeps its link. An `OSError` after the create deletes
  that secret by id (`service-principal-secrets-proxy delete`), or names its id for the owner when
  the delete fails. A config that does not parse is exit 2 naming the file only.
- Non-macOS (S5). `agent.run` stops with exit 2 before any create and names the plist path;
  `agent install --yes` refuses before `launchctl`.
- README: prerequisites and a clipboard key step.

Not fixed: a process killed between the create and the rename still orphans a secret (the next run
mints one more); the lost-update window of S3; scratch keeps no deployed-live state (it is never
live by design). Tests: `tests/unit/bootstrap/test_rerun_keeps_pause.py`,
`tests/unit/test_catchup_settling.py`, `tests/unit/bootstrap/test_agent_phase.py`,
`tests/unit/agent/test_launchd_plist.py`, `tests/unit/test_readme_provisioning.py`.
