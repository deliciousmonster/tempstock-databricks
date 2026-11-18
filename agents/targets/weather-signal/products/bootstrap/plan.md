---
slug: bootstrap
target: weather-signal
task: design
track: products
round: 5
written: 2026-11-18
previous: scratch/plan-r4.md, scratch/plan-r3.md, scratch/plan-r2.md, scratch/plan-r1.md
status: design, no code
repository: ~/Developer/tempstock/databricks/weather-signal (read by branch: ui, agent, foundation-r2, analysis, main; experiments in a scratch clone of ui)
modules:
  - src/weather_signal/bootstrap/ (new: scope, steps registry, phases, adopt, loops, baseline and compare, destroy, acceptance runner)
  - src/weather_signal/train.py and entry point weather-signal-train (new: the champion fit, registration, and the early model probe, one job with `--mode train|probe`)
  - src/weather_signal/archive.py and `weather-signal archive export|verify` (new: agents/tools/archive-bronze.py folded in)
  - src/weather_signal/ingest/backfill.py and history.py (a `--check` mode that sends nothing; `--today` for backfill)
  - src/weather_signal/setup.py (a read-only done check; replace-and-grant for views and functions; grants only on what setup creates)
  - src/weather_signal/ui/views.py (each view carries its DDL hash in TBLPROPERTIES)
  - src/weather_signal/cli.py (one `bootstrap` subparser; `--profile` default removed, line 184)
  - src/weather_signal/ui/mcp_server.py (warehouse default line 151 and profile default line 145 removed)
  - src/weather_signal/agent/launchd.py (profile, prefix, label per target)
  - databricks.yml, resources/*.yml, new resources/app.yml and resources/train.yml; app/databricks.yml deleted
  - tests/integration/ui/test_mcp_local.py:9, test_dashboard_datasets.py:11 (warehouse from the lookup)
  - docs/install.md (new, executable by the acceptance runner)
python: "3.12 (requires-python >=3.12,<3.13); bootstrap runs from the Databricks Connect venv"
inputs:
  - brief.md, "Mechanical recreation (owner, 2026-11-18)"
  - review-design-r1.md, repro-design-r1.md (M1 to M9, S1 to S8)
  - review-design-r2.md (A, B, should-fix 1 to 14), repro-design-r2.md (A and B reproduced; B counts 16)
  - framing.md (verdict better-alternative; changes 1 to 8)
  - 'owner survey 2026-11-18: "Prefixes now, 2nd later (Recommended)"; "Train and register it (Recommended)"'
  - coordinator 2026-11-18, the UI Engineer's measurement that CREATE OR REPLACE VIEW drops grants (evidence/2026-11-18/ui-backtest/)
  - review-design-r3.md (N1 to N3, should-fix 1 to 8), repro-design-r3.md (N1, N2, N3 reproduced)
  - review-design-r4.md (M1, S1 to S9, runner identity, leap years), repro-design-r4.md (M1 reproduced)
  - 'owner ruling on round 5, 2026-11-18: "Normalize, one confirm"'
  - owner via coordinator 2026-11-18, `--seed-from <dir>` over the archive agents/tools/archive-bronze.py writes to ~/Developer/tempstock/data (empty when read)
  - evidence/2026-11-18/backtest/evaluation.txt (threshold_wf v1)
  - evidence/2026-11-18/bootstrap-r2/, bootstrap-r3/, bootstrap-r4/ (bundle validate and plan runs; r4 supersedes r3's accept plan)
  - state/decisions.md, state/findings.md, products/gateway-probe/findings.md, foundation/repro-round3.md R3-2
context_brief: none as a separate file; framing.md's sources D1 to D12 and the measurements here stand in for it, listed under "Platform calls"
layers:
  - name: unit
    path: "tests/unit/bootstrap/test_*.py"
  - name: unit-train
    path: "tests/unit/test_train.py"
  - name: unit-setup
    path: "tests/unit/test_setup_done.py"
  - name: unit-archive
    path: "tests/unit/test_archive.py"
  - name: integration
    path: "tests/integration/bootstrap/test_*.py"
tests:
  - {name: tests/unit/bootstrap/test_scope.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_steps_doc.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_hand_steps_covered.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_no_pinned_ids.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_phase_registry.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_pipeline_done.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_unknown_stops.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_plan_parse.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_adopt.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_model_probe.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_backfill_loop.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_history_loop.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_app_phase.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_busy_workspace.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_destroy_scope.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_preflight.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_compare.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_acceptance_runner.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_seed.py, ci: [linux]}
  - {name: tests/unit/test_archive.py, ci: [linux]}
  - {name: tests/unit/test_train.py, ci: [linux]}
  - {name: tests/unit/test_setup_done.py, ci: [linux]}
  - {name: tests/unit/agent/test_launchd_plist.py, ci: [linux]}
  - {name: tests/integration/bootstrap/test_bundle_targets_live.py, ci: [macos-local]}
  - {name: tests/integration/bootstrap/test_adopt_live.py, ci: [macos-local]}
  - {name: tests/integration/bootstrap/test_grants_live.py, ci: [macos-local]}
  - {name: tests/integration/bootstrap/test_view_grants_live.py, ci: [macos-local]}
  - {name: tests/integration/bootstrap/test_baseline_live.py, ci: [macos-local]}
---

# weather-signal bootstrap, round 5: the project recreated from a clone

One bundle holds the App, its principal's grants by reference, the agent's Claude provider service and
the champion's training job. `bundle plan` says whether a deploy is current, `bundle run` starts each
run, and `lookup:` names the principals. `weather-signal bootstrap` keeps what has no declarative form
on Free Edition: owner checks, two principals, one secret value, the warehouse by count, adopting an
App another bundle holds, `setup`'s tables, views and their grants, the quota-bound loops, the champion
fit, the launchd agent, a comparison with a recorded baseline, and the prefix guard around destroy.

Round 3 answered review r2: the dev App's adoption, the pipeline-named tables in the inventory, a
champion that pass line 5 scores, the model probe before any backfill, a `setup` that does nothing on
a rerun, and the measured grant loss on `CREATE OR REPLACE VIEW`. Round 4 answers review r3: grant
checks read direct rows only (N1), line 6 splits by target (N2), line 4 names its three tags (N3), the
probe runs as the train job, phase 4 refuses destructive plans, and grant checks tolerate a grant the
plan did not make. It adds the owner's `--seed-from <dir>`: a recreation from a local archive of the
bronze files that sends nothing to Open-Meteo, and `weather-signal archive export` to write it.
Round 5 takes the owner's ruling "Normalize, one confirm" on review r4's M1: every path column is
rewritten to a scope-free form before any digest, and a path outside the scope's own bronze volume
fails. It also makes phase 4's guard default-deny, reads the probe's output from the task run, checks
seeded files by sha256, reads coverage from `raw/`, and keeps `--check` off the sender lock.

## The invariant

From a fresh `git clone` of `main`, a workspace the owner signed up for and a Mac carrying the
owner-only prerequisites, the commands in `docs/install.md`, run in order by a script that fails on
any prompt, reach a project equal to the recorded baseline under the pass criteria below. Each phase
decides whether it is done by asking the workspace or the bundle, never a local record. A probe that
cannot answer stops the run with nothing created, deleted, started or spent. A rerun on a project
that is done writes nothing.

Where the code breaks this, read at the head of `ui` unless noted:

| Where | What breaks it |
|---|---|
| branch `agent` | the agent and launchd job are on a separate branch from `ui` |
| `README.md` "Commands", "The UI" | the order of work and the two-pass App grant are prose |
| `app/databricks.yml` | dev's App `dev-weather-signal-ui` is held by the bundle `weather-signal-ui-app`; the main bundle's plan for it is `create` (measured, repro r2 A) |
| scratchpad loops | backfill, refresh and App start, with dev's pipeline and job IDs |
| `databricks.yml:17`, `resources/ui.yml:7,20`, `app/databricks.yml:18`, `ui/mcp_server.py:151`, `tests/integration/ui/test_dashboard_datasets.py:11`, `test_mcp_local.py:9` | pinned runner, App principal and warehouse IDs |
| `databricks.yml`, `app/databricks.yml` `workspace.profile`; `cli.py:184`, `mcp_server.py:145` | the owner's profile name |
| `databricks.yml:11` `schema_prefix` default `""` | a target that loses its prefix deploys to the unprefixed (prod) names (measured, repro M6.2) |
| `resources/ui.yml` `gold_grants` without the agent | dev's agent has lost `USE_SCHEMA` on `dev_gold` while keeping `MODIFY` on `recommendations` (measured, repro M2) |
| `setup.run` | runs DDL, `CREATE OR REPLACE` on every view and function, and a guard-row write on every call; a replace drops the view's grants (measured on `dev_gold.v_ui_backtest` by the UI Engineer, `evidence/2026-11-18/ui-backtest/README.md`) |
| no file calls `set_registered_model_alias` | `jobs.champion` scores `AlwaysHold` on dev (review r1) |
| `agent/launchd.py` | profile names fixed; no schema prefix in the plist, so the installed agent reads unprefixed names |

## Branches

Branch heads move while the lanes run, so the order is by name. Each step's precondition is a command
the Lead runs at that moment, not a SHA in this file. Measured on 2026-11-18: `foundation-r2`,
`analysis` and `main` are ancestors of `ui` (`git merge-base --is-ancestor`); `agent` forks earlier and
conflicted with `ui` only in `uv.lock` at the last check.

1. `main` fast-forwards to `ui` once `git merge-base --is-ancestor foundation-r2 ui` and `... analysis
   ui` both succeed and `ui`'s lane has converged. If `analysis` has moved past `ui` by then, its lane
   merges into `ui` first.
2. `agent` is rebased onto `main` by its own lane after its review and its foundation changes 10 to
   12; `uv.lock` is regenerated with `uv lock`, never hand-merged. `main` fast-forwards to it.
3. `bootstrap` is cut from `main` in `.worktrees/bootstrap`.
4. Before the first `bootstrap --target dev`, the Lead retires the old App bundle from
   `.worktrees/ui/app`, while that checkout still has `app/databricks.yml` (the commands are in
   "Adopting the dev App"). The `ui` worktree is removed only after.

Deleted after step 4, with `git branch -d` only: `foundation`, `foundation-r2`, `analysis`, `ui`,
`agent`, and their worktrees with `git worktree remove`. `~/Developer/tempstock/databricks/weather-signal-foundation`
goes only once the backfill chain it runs (PID 34617, `state.md`) is gone from `ps` and `git status` is
clean. The README's "deploy dev only from the ui checkout" goes in step 1's follow-up commit.

## Bundle and CLI: who owns what

Measured in a scratch clone of `ui`, CLI 1.26.0, profile `weather-signal`, with `bundle validate` and
`bundle plan` only; nothing deployed. Output and the experimental config are in
`evidence/2026-11-18/bootstrap-r2/` and `bootstrap-r3/`.

| Question | Result |
|---|---|
| `lookup: service_principal: weather-signal-runner` and `-agent` | resolve to `1b895fd1-...` and `1d4f74a4-...`, the application IDs `service-principals.md` records |
| `${var.schema_prefix}` in `workspace.root_path` | interpolates: `.../.bundle/weather-signal/scratch-t9_` |
| `schema_prefix` with no default, set by `dev`, `accept` and `prod` | `-t scratch` without `--var` is refused: "no value assigned to required variable schema_prefix"; the others validate |
| the App in the main bundle under `prod`'s `run_as` | refused: "apps do not support a setting a run_as user that is different from the owner." |
| the App declared under `targets.<t>.resources` for `dev`, `scratch`, `accept` | all validate; `prod` has no App and its grant lists name runner and agent only |
| grants naming `${resources.apps.ui_app.service_principal_client_id}` | `plan` puts `apps.ui_app` in `schemas.gold.grants`' `depends_on`, so one deploy suffices (scratch r2; accept r3) |
| `model_provider_services` with `anthropic.relayed` | in the plan as a create, parent `workspace.t9_gold` |
| `-t accept` (r3) | validate rc 0, plan rc 0: root `.bundle/weather-signal/accept`, schemas `acc_bronze` to `acc_silver`, App `acc-weather-signal-ui`, scope `weather-signal-acc`, no `run_as`. That run still carried the seven `v-ui-*` App resources the design drops (review r3, 6), so r4 replaces it |
| `-t accept` and `-t scratch` (r4, the design's shape) | App resources only `sql-warehouse` and `ui-volume`; `jobs.train` with job parameter `mode` (default `train`) and `registered_models.cdw_signal_probe` present; validate and plan rc 0, 31 entries all `create`; `schemas.gold.grants` still depends on `apps.ui_app` (`bootstrap-r4/plan-accept.json`, `plan-scratch.json`, `experiment-config-r4.txt`) |
| `bundle plan -o json` shape | `{plan_version: 2, cli_version, plan: {<resource key>: {action, depends_on, new_state}}}` |
| `-t dev` with the App in the main bundle | `create apps.ui_app`, 1 to add, 27 unchanged (measured by the r2 skeptic) |
| an App `uc_securable` naming a view that does not exist | not answerable by `validate` or `plan`; both accepted it. Settled by design below |
| side effect | the r2 runs left workspace folders `.bundle/weather-signal/scratch` and `scratch-t9_` (review r2, 12); the r3 accept run may have left `accept`. Listed under `--destroy` |

The App moves into the main bundle, declared per target in `resources/app.yml` for `dev`, `scratch`
and `accept`, and `app/databricks.yml` is deleted. `prod` keeps `run_as` and no App; the README's
prod-App procedure becomes "a prod App needs `prod` without `run_as`, or a bundle of its own; the
owner's call at go-live". The three App blocks are identical but for the target; a YAML anchor in
`resources/app.yml` keeps them one text.

The App keeps two resources, the warehouse (`CAN_USE`) and the `ui` volume (`READ_VOLUME`). Its
per-view `uc_securable` resources are dropped, because the deploy that creates the App runs before
`setup` creates the views; `setup` grants `SELECT` on each `v_ui_*` view to the App principal, read by
App name with `apps get`. This changes the UI design's App resource list (`products/ui/plan.md`,
"Grants"); the UI lane's `test_app_bundle.py` and `test_app_grants_bundle.py` move with it.

The bundle owns: schemas, volumes, the registered models `cdw_signal` and `cdw_signal_probe`, the
secret scope, the pipeline, the jobs (`ingest`, `score`, `backtest`, `ui_snapshot`, `train`), the
dashboard, the Genie space, the App, the provider service, and every grant on those, principals by
`lookup:` and the App by reference. `setup` grants only on what it creates. `bundle.engine: direct` is
set explicitly.

The provider service is `resources.model_provider_services.agent_claude` under the target's gold
schema (`<prefix>gold.claude_agent`), so `--destroy` removes a scratch copy's and every iteration
tests the create branch. `launchd.py`'s `CREW_DATABRICKS_SERVICE` takes `<catalog>.<prefix>gold.claude_agent`
from the target. Dev's `workspace.default.weather_signal_agent` is left in place and unused once the
dev agent is reinstalled. The `parent` field's accepted form is unverified until the first scratch
deploy; `plan` shows `workspace.t9_gold`, while the REST probe used `schemas/workspace.default`.

The overrides file is gone: principals come from `lookup:`, the App by reference, the warehouse by
`--var warehouse_id`. Preflight refuses when any `.databricks/bundle/<target>/variable-overrides.json`
exists, since it outranks target variables (measured, repro M6.3); a fresh clone has none.

### Adopting the dev App (review r2, A)

Dev's App exists (id `3d1e2e09-...`, RUNNING) and the old bundle's dev state holds it as
`resources.apps.ui_app` (measured, repro r2 A). The main bundle must take it over without deleting it,
because deleting an App deletes its principal (Apps auth page) and takes the UI down.

The CLI's `bundle deployment bind KEY RESOURCE_ID` binds "an existing resource in the workspace" to a
bundle key. The bundle commands page says "Bind is supported for all Declarative Automation Bundles
resource types", and CLI 1.26.0 ships `bundle generate app --existing-app-name ... --bind`, whose help
reads "automatically bind the generated app config to the existing app" (read from the binary's
strings). The CLI refuses a bind it cannot prompt for ("this bind operation requires user
confirmation, but the current console does not support prompting"), so bootstrap passes
`--auto-approve`. That the plan after a bind is `update` or no change rather than `recreate` is
expected, not measured: `bind` writes deployment state, which these rounds' limits forbid. The first
dev run measures it. The served App does not depend on the old folder: its active deployment is
`SNAPSHOT` mode with artifacts under the App principal's own path (measured, review r3).

Retiring the old bundle, run by the Lead once (Branches, step 4), from `.worktrees/ui/app`:

```sh
databricks bundle deployment unbind ui_app -t dev --profile weather-signal
databricks bundle plan -t dev --profile weather-signal -o json     # expect ui_app: create, nothing to delete
databricks bundle destroy -t dev --profile weather-signal --auto-approve   # state is empty; removes only .bundle/weather-signal-ui-app/dev
```

Unbinding before binding means no moment where two bundles hold the App. The old destroy has nothing
in state to delete (expected; the `plan` before it must show no `delete`, or the Lead stops). That the
running App survives the removal of its old source folder is expected, since a deployment serves its
own snapshot; if it does not, the gap lasts until phase 8 redeploys.

Bootstrap's **adopt** phase then does the rest, on every target, and is a no-op where nothing exists:

- Done when the App `<app_prefix>weather-signal-ui` is absent (`apps get` answers not found: nothing to
  adopt, the bundle phase creates it), or the main bundle's `plan` has `resources.apps.ui_app` with
  action `update` or the no-change action. `delete` or `recreate` there is exit 1 with the plan lines
  (review r3, 3).
- Refused (exit 2) while the folder `.bundle/weather-signal-ui-app/<target>` exists (`workspace
  get-status`), printing the three commands above: the old bundle may still hold the App.
- Otherwise run `bundle deployment bind ui_app <app name> --auto-approve` with the scope's
  `--profile`, `-t` and `--var`s, then `done` again. A `plan` after the bind with `create`, `delete` or
  `recreate` on `apps.ui_app` is exit 1 with no deploy, and prints `bundle deployment unbind ui_app` to
  undo the bind.
- A `bind` that exits non-zero is exit 1 with the CLI's last lines, whatever the cause (review r3, 4).
  Bootstrap has no predicate that tells a refused type from a held lock, an auth error or a network
  fault, so it never prints O11 itself. O11 lives in `install.md`'s "dev of 2026-11 only" section; the
  Lead turns to it only when the first dev run's bind output names the App type as unsupported, and the
  owner decides. The new App would get a new principal, which the grants follow by reference and
  `setup` re-grants on the views.

Removing the seven `v-ui-*` resources from the bound dev App is an `update` that is expected to revoke
the App's `SELECT` on those views until phase 7 grants it again. On the migration run phases 5 and 6
sit between (the probe job; the pipeline, which is already done on dev), so the gap is minutes. Not
measured.

On a fresh workspace (`accept`) and on every `tN_` copy, `apps get` answers not found and the phase
logs `adopt: nothing to adopt` with zero `bind` calls; the acceptance runner checks that line.

## `weather-signal bootstrap`

```
weather-signal bootstrap --profile <p> --target dev|scratch|accept [--schema-prefix tN_] [--catalog workspace]
                         [--warehouse-name <name>] [--only preflight|verify] [--refresh]
                         [--skip-app] [--no-wait] [--passes 6] [--history-deadline 72h]
                         [--seed-from <dir>]
weather-signal bootstrap --profile <p> --target dev|accept --write-baseline <file> --cutoff <date>
weather-signal archive export <dir> --profile <p> --target dev|accept|scratch [--schema-prefix tN_]
weather-signal archive verify <dir>
weather-signal bootstrap --profile <p> --target scratch --schema-prefix tN_ --destroy --yes
```

**Scope.** One frozen `Scope(profile, target, prefix, catalog, app_prefix)` is built before any call,
and every phase, bundle command and SQL string takes it. Rules, each a `test_scope.py` case:
- `--profile` is required, with no default anywhere in the CLI.
- `dev` means prefix `dev_`, `accept` means `acc_`; `scratch` requires a prefix passing
  `re.fullmatch(r"t[0-9]{1,3}_", p)` (so `"t1_\n"` fails, measured in repro M6.1); `prod` is refused.
- `--catalog` must pass `re.fullmatch(r"[a-z_][a-z0-9_]{0,254}", c)` and `catalogs get` must find it
  (review r2, 13). SQL names are built only by `Scope.fq(schema, name)`, which backquotes each part.
- `app_prefix` is the prefix with `_` as `-`.
- Every bundle command gets `--profile`, `-t`, `--var schema_prefix`, `--var app_prefix` and `--var
  warehouse_id` from the scope, and the bundle refuses a scratch command missing the prefix by itself.

**Exit codes**, rendered into `install.md` from the module's constants: 0 done; 1 a phase failed or a
probe could not answer, and a rerun may clear it; 2 an owner step is missing or a usage error; 3
verify ran and the project is incomplete (`--skip-app`, a stopped App, or a soft owner step absent);
65 the backfill held chunks twice (below); 75 another run holds the lock, or `--no-wait` met a wait.

**Lock and log.** One flock per scope, `bootstrap-<target>-<prefix>.lock`, from the `ingest.lock`
pattern. Each phase appends one line to `~/.local/state/weather-signal/bootstrap-<target>-<prefix>.jsonl`
with its answer and every write it made; the file is history, never read to skip a phase.

### Phases

A phase is `checked` or `reconcile`, and `test_phase_registry.py` asserts the kind; this round every
phase but verify is `checked`. A `checked` phase has `done(scope) -> Done | NotDone | Unknown` and
`run(scope)`; the driver runs `done`, on `NotDone` runs `run`, then `done` again, and a second answer
other than `Done` is exit 1. `done` only reads. `Unknown` anywhere stops the run with exit 1 naming the
probe.

Each `done` is structural: it exists, has its shape, is granted. Freshness (a recent snapshot, a
running App, a current signal) is reported by verify and acted on only under `--refresh`. A rerun on a
done dev project writes nothing: `test_phase_registry.py` runs every phase against fakes answering
`Done` and asserts zero calls to any create, put, deploy, bind, run, grant or DDL spy.

1. **preflight** (writes nothing). The owner steps from the registry, the machine checks (CLI at
   least 1.26.0, `uv`, the Connect venv, a clean tree, no overrides file), the catalog, the warehouse,
   the App count, a busy workspace (below), and for `scratch` that no other `t*_` prefix exists
   (schemas, Apps, jobs).
2. **principals and secret**. Done when both principals exist exactly once with their two
   entitlements and the scope's key exists. Run creates a missing principal (`service-principals
   create`, SCIM `PATCH` for `databricks-sql-access` and `workspace-access`, measured R3-2) and puts
   the key over stdin when the scope exists; on a first run the scope does not exist yet, so the put
   happens after phase 4 and phase 2's done is rechecked there.
3. **adopt**. "Adopting the dev App" above.
4. **bundle**. Done when `bundle plan -o json` has no entry with an action other than the no-change
   action; run is `bundle deploy`. The no-change action's spelling is unverified (only `create` has
   been seen); `test_plan_parse.py` uses a fixture recorded from dev at build, and an unrecognized
   action or a missing key is `Unknown`. On a new scope the App is created here with no deployment.
   Before any deploy, the guard is default-deny (review r4, S1): any entry with action `delete` or
   `recreate` is exit 1 printing those plan lines, and nothing deploys, unless its resource type is on
   the safe list. The type is the key's second segment (`resources.<type>.<key>`, and for
   `resources.<type>.<key>.grants` or `.permissions` the same `<type>`), so a scope's permissions
   entry is judged as a secret scope. The safe list holds one type, `jobs`: a job keeps no data and
   the bundle recreates it whole. Everything else is denied, by name or not: `secret_scopes` (a
   recreate loses the Alpha Vantage key, and phase 2 has already passed), `schemas`, `volumes`,
   `registered_models`, `pipelines`, `apps`, `dashboards`, `genie_spaces`, `model_provider_services`,
   and any type a later CLI adds. Deploy runs without `--auto-approve` and with stdin closed, so the
   CLI's own confirmation for destructive changes fails rather than proceeds (expected, not
   measured); that is a second fence, the plan check is the first. The no-change action's spelling is
   still unverified, and the wheel is rebuilt at each deploy; if the dev fixture recorded at build
   shows a perpetual `update` on the jobs, the slug goes back to the Lead before build rather than
   growing a special case (review r4, S8).
5. **model probe** (review r2, 3; review r3, 1). Done when `<prefix>gold.cdw_signal_probe` has a
   version with alias `probe`. Run is `bundle run train --params mode=probe`: the same job, wheel,
   serverless environment, identity and MLflow route that phase 11 uses, so a probe that passes means
   phase 11's registration path works. In probe mode the task logs a constant always-hold pyfunc with
   an input signature under `/Shared/weather-signal-<prefix>train`, registers it, sets `@probe` and
   reads it back by alias. Its last stdout line is `PROBE ok` or `PROBE refused <error_code>`, the
   latter only when MLflow's `RestException.error_code` is `FEATURE_DISABLED` or `NOT_IMPLEMENTED`;
   the task exits 0 after printing either, so a run that SUCCEEDED always carries the answer, and any
   other exception exits non-zero. Bootstrap reads the line from the task run, not the job run:
   `jobs get-run-output` on a multi-task parent fails with "Retrieving the output of runs with
   multiple tasks is not supported" (measured, review r4, S2, run 367052964657732), while the task run
   returns `logs` on a serverless wheel task (measured, task run 948457170930916). The chain: the job
   run id is the last path segment of the `Run URL:` line `bundle run` prints (the line appears in
   every recorded run, e.g. `evidence/2026-11-18/backtest/r10-run1.log`); `jobs get-run <id> -o json`
   gives `tasks[]`, of which the one with `task_key` `train` supplies `run_id`; `jobs get-run-output
   <task run id> -o json` gives `logs`, whose last non-empty line is parsed. A missing `Run URL:` line,
   no `train` task, or logs without a `PROBE` line is Unknown, exit 1. `PROBE refused` is exit 2: "a Unity Catalog model
   version cannot be created on this workspace, so the owner's train ruling cannot be met here". Any
   other failure, `PERMISSION_DENIED` included (it may be this plan's own grant), is exit 1. The probe
   runs minutes into a first run, before any pipeline update or backfill, at the first point the scope
   owns a schema; preflight cannot, because it writes nothing. It leaves `cdw_signal_probe` with one
   version and `@probe`, and the experiment train shares; on dev both stay, and both are in the
   baseline's inventory, so every copy must run the probe too. `--destroy` removes the model with the
   bundle and the experiment through the residue list; a deleted experiment moves to the owner's
   Trash (measured, review r3), so the path is free for the next iteration.
5a. **seed** (only under `--seed-from`; otherwise it logs `seed: not asked` and is done). Verifies the
   archive, uploads `raw/` into the scope's bronze volume and checks the upload, before the pipeline's
   first update reads the volume. "Seeding from an archive" below.
6. **pipeline**. Done when the pipeline's own tables exist: the `fq(...)` names in
   `pipelines/weather_signal.py`, which `test_pipeline_done.py` extracts from the source so the list
   cannot name a `setup` table (M1). Run is `bundle run weather_signal` under a 40 min subprocess
   bound.
7. **setup** (review r2, 7; the view-grant measurement). "Setup without writes" below.
8. **app** (`--skip-app` skips it and verify then exits 3). Done when the App has an active deployment
   that SUCCEEDED from the current source (`apps get`: `active_deployment.status.state` and its
   `source_code_path` under this target's bundle root). Run is `bundle run ui_app`, which starts the
   App and deploys its source. A refusal carrying "free daily limit" retries every 30 min until 00:30
   UTC after the next midnight, or exits 75 under `--no-wait`. A stopped App with a SUCCEEDED
   deployment is done here; verify fails line 7 on it, and `--refresh` starts it.
   `lifecycle.started` is not used: its effect on an App Free Edition stopped is unverified, and each
   deploy restarting it could spend the daily limit.
9. **backfill** (done by the backfill's own exit 0). The loop below. Under `--seed-from`, the seed
   phase replaces it ("Seeding from an archive").
10. **history** (done by `history`'s exit 0; replaced the same way under `--seed-from`). The loop
    below. Its truth is the volume: `still_landed`
    rechecks each ticker's file (`ingest/history.py:122`). `history.json` hands a new target the old
    untargeted state (`history.py:50`); that only changes backoff, and `test_history_loop.py` runs a
    scratch prefix with an untargeted entry present to show the phase still waits on the volume.
11. **train**. Done when `@champion` on `<prefix>gold.cdw_signal` exists and its version's compared
    tags equal the fit's: `params`, `train_as_of`, `fit` (exactly these three; "The champion"). Run is
    `bundle run train` (mode `train`, the default).
12. **refresh**. Done when `gold.signal` has at least one row, the last `session_date` in
    `gold.signal_backtest` equals the last `silver.sessions` date at or before `TRAIN_AS_OF - 24 h`
    (review r3, 7: a date compared with a date, so a weekend `TRAIN_AS_OF` resolves to the Friday), and
    `snapshot.json` exists in the `ui` volume. Under `--seed-from` the run skips `ingest` and passes
    `score --as-of` the archive's last forecast envelope time, so no fetch happens. Run, or any run
    under `--refresh`:
    `bundle run ingest` (one Alpha Vantage call under the volume ledger, the current forecast), `bundle
    run score` (its `refresh` task updates the pipeline), `bundle run backtest`, `bundle run
    ui_snapshot`, and on dev and accept `bundle run ui_app` when the App is stopped. `score` is
    skipped when a signal row exists for the current hour, so a resume never doubles an hour.
13. **agent**. On `dev`: done when the plist on disk equals the rendered one and `launchctl print
    gui/$(id -u)/dev.weather-signal.agent` exits 0; run is `install --yes`. On `accept` and `scratch`:
    nothing is installed. The phase renders the plist for label `dev.weather-signal.agent.<target>`
    without `--yes`, checks it parses with the scope's profile, prefix and service, and runs one `agent
    run --dry-run --as-of <last HH:30Z>`. The Mac's dev label is never touched from another target.
    The dry run writes no `recommendations` or `agent_runs` row (`agent/hour.py:162`, `:226`), and a
    real hour off `dev_` is refused by the agent's own guard (`hour.py:74`); pass line 6 is split by
    target for that reason (N2).
14. **verify** (reads only). Compares with the baseline (below),
    reports freshness, prints the App URL and the one browser step left (consent).

### Setup without writes

`setup.run` today creates the ops tables, reconciles each job-owned table as a guard act (writing the
guard row every call), creates `agent_runs` and `signal_backtest`, and runs `CREATE OR REPLACE` on every
view and function (read, `setup.py:137`). A `CREATE OR REPLACE VIEW` drops the grants on that view:
`dev_gold.v_ui_backtest` lost the App principal's `SELECT` and it was granted again by hand (measured by
the UI Engineer; `view-grants-before.json` and `view-grants-after.json` are the grant before the
replace and after the re-grant, equal). Functions are expected to behave the same; not measured.

The phase splits `setup` into a read-only `setup.done(cat, n)` and a `setup.run` that writes only what
`done` found missing.

`done` is `Done` when all hold, read with `DESCRIBE`, `SHOW TBLPROPERTIES`, `SHOW GRANTS` and the guard
table, never `check.open_replaced` (which opens an incident):
- each ops table exists;
- each job-owned table has a guard row with no open incident, `cat.table_id` equal to the row's id,
  an empty `reconcile_plan` and no `state_problems`;
- `agent_runs` and `signal_backtest` exist with their columns;
- each view carries `TBLPROPERTIES ('weather_signal.ddl_sha256' = <sha of its rendered statement>)`,
  set by the statement itself, and each function's `COMMENT` ends with `ddl:<sha>`; how
  `DESCRIBE FUNCTION EXTENDED` shows the comment is unverified until build;
- the direct grants on each object include the expected set: `setup.grants(n)` plus the App
  principal's `SELECT` on each `v_ui_*` view.

**Direct grants** (N1). `SHOW GRANTS ON VIEW` returns the object's own rows and the schema's inherited
rows: on `dev_gold.v_ui_calls`, the App's `SELECT|TABLE|workspace.dev_gold.v_ui_calls` beside the
agent's and runner's `SELECT|SCHEMA|workspace.dev_gold` (measured, repro r3 N1). Every grant read in
this plan, in `setup.done`, `replace_and_grant`, the baseline and pass line 2, keeps only rows whose
`ObjectKey` equals the object's own full name (`catalog.schema.name`, compared unquoted and
lower-cased) and whose `ObjectType` is the object's own type (`TABLE` for a table or view, `FUNCTION`,
`VOLUME`, `SCHEMA`, `MODEL`). One function, `direct_grants(cat, obj)`, does it, and every caller uses
it; `test_setup_done.py` feeds it the three measured rows and expects one.

**Inclusion, not equality** (review r3, 5). `done` requires the expected set to be a subset of the
direct grants. A grant the plan did not make, such as the reader principal's `SELECT` on the `v_ui_*`
views the owner approved ("dbsql bound", `decisions.md`), is logged as extra and left alone. The
expected sets are, per object: the runner's `EXECUTE` on each `fn_*` (measured direct on `fn_prices`,
review r3, 8), none on the `fn_ui_*` functions (measured: no grants on `fn_ui_calls`), `MODIFY` for the
runner and agent on the tables `setup.grants` names, the App's `SELECT` on each `v_ui_*` view.

A replaced table (id differs) or an open incident is not `NotDone`: the phase exits 1 printing the
`guard repair` or `guard adopt-id` line and writes nothing. On dev that is the only way `setup` can stop
on a rerun, and it stops before acting, where today it would raise `RepairRefused` after other writes.

`run` then acts only on the parts `done` found missing. A view or function whose hash differs goes
through one function, `replace_and_grant(obj)`: read the object's direct grants, `CREATE OR REPLACE`,
then grant the union of what it read and the expected set, in the same call. The reader's grant
survives a replace that way. No code path replaces without re-granting. `test_setup_done.py` asserts
it by spying on the statement list: each `CREATE OR REPLACE` is followed, before any other replace, by
the object's full grant set, an extra grant read beforehand included. A view whose definition is
unchanged is not replaced at all, so it needs no `ALTER VIEW` either. Missing grants with a matching
hash take the grant-only path, which also recovers a run killed between a replace and its grants
(review r3, "Not broken"). The guard row is written only when its table was created or reconciled.

A function replace dropping grants is expected, not measured; the re-grant covers it either way. The
function's hash rides in its `COMMENT` as `ddl:<sha>`. `DESCRIBE FUNCTION EXTENDED` shows no comment row
on a function without one (measured, review r3, 8), so whether it shows one that has a comment is
checked at build. If it does not, function hashes go to a setup-owned table `ops.ddl_hashes`, and a
function replaced by hand outside `setup` is then not detected; the plan names that gap rather than
hide it.

## The loops

`bootstrap/loops.py` takes the command, clock and `sleep` as arguments.

**Backfill**, from `hl-backfill2.sh` and the README's codes. Before each pass it prints the
outstanding weighted cost and the earliest send from `Ledger.earliest_send`.

| Exit | Meaning (README) | Loop does |
|---|---|---|
| 0 | nothing outstanding | done |
| 1 | a failure a rerun may clear | sleep 600 s; after `--passes` (6) exit 1 |
| 65 | only held chunks remain | once, at once: run with `--retry-held`, log it; a second 65 exits 65 |
| 75 | another sender holds the lock | exit 75 |

Round 2 waited to 00:00 UTC before `--retry-held`; review r2 (6) found no reason, since
`Ledger.earliest_send` already holds every send to the minute, hour and day ceilings. The wait is gone.
A chunk is held after `MAX_INVALID` (3) invalid answers, so a fourth try at once lands or holds again,
and the second 65 goes to the owner with the held list. Running `--retry-held` without asking is this
plan's rule; the Lead may put it to the owner, and `install.md` says what happens either way.

Ceiling waits happen inside `Driver.run`; under `--no-wait` the loop exits 75 when the next send is
over 5 min away. Dev spent 6,948 weighted on 2026-11-17 and 6,984 on 2026-11-18 with about 5,650 left
(`state.md`), so a full backfill takes about three quota days. The ledger is one file per Mac, since
Open-Meteo counts per caller.

**History**: run; 0 done; 1 sleep to the next :20 UTC; past `--history-deadline` exit 1 with the
summary; 75 exits 75.

**A busy workspace.** Free Edition allows "One active pipeline per pipeline type" and "Max of 5
concurrent job tasks per account" (limitations page, cited by framing). Before phases 6, 11 and 12,
bootstrap lists active pipeline updates and active job runs on the profile (`pipelines list-updates`
per weather-signal pipeline, `jobs list-runs --active-only`). Any active run of another prefix's
pipeline, or any active weather-signal run at all, waits 60 s up to 60 min, then exits 75. Whether
"active" means running or merely existing is unverified; the first scratch iteration runs while dev's
pipeline exists idle and records whether its update is accepted.

## Seeding from an archive

The owner asked (2026-11-18) for a recreation that sends nothing to Open-Meteo, from a local archive
of what dev already fetched. `agents/tools/archive-bronze.py` writes that archive; the owner's copy
goes to `~/Developer/tempstock/data`, which was empty when this round read it, so its size and file
count are not known yet.

**The archive** (read from the tool's source). `raw/<source>/<yyyy>/<mm>/<dd>/<hh>/<file>` holds every
bronze file byte for byte, gzipped JSON as received, for the sources `alphavantage`, `yahoo`,
`open-meteo-era5` and `open-meteo-previous-runs`. `tables/*.csv` holds seven tables flat:
`silver.metros`, `sessions`, `prices_daily`, `weather_observed_daily`, `forecast_daily`,
`gold.temp_index_daily`, `forecast_index`. `manifest.json` carries `generated_at`, `catalog`, `prefix`,
`sources`, and per file its path, bytes and sha256 (tables also rows, columns and a date range). The
tool already checks the local raw set against the volume's paths and lengths and swaps a staging
folder in only when every file verifies.

**`weather-signal archive export <dir>`** folds the tool into the repo (`src/weather_signal/archive.py`),
so the folder alone produces the archive. Changes from the tool: it takes the `Scope` (`--profile`
required, no `dev_` default); it refuses a `<dir>` holding anything but a previous archive; it reads
only from Databricks; and the manifest gains `schema_version: 1`, the exporter's `git_commit`, and
`last_forecast_at`, the latest envelope hour among the forecast sources, which seeding hands to
`score --as-of`. The README text and the Open-Meteo CC BY 4.0 credit are kept. The archive is never
committed; `agents/tools/archive-bronze.py` is retired with a pointer once the command lands.

**`weather-signal archive verify <dir>`** exits 0 when every manifest entry exists with its bytes and
sha256, and no file under `raw/` or `tables/` is missing from the manifest; otherwise exit 2 naming up
to ten differences. It runs locally and reads nothing remote.

**Phase 5a, seed**, under `--seed-from <dir>`:
- Done when the scope's bronze volume `/Volumes/<catalog>/<prefix>bronze/raw/` holds every manifest
  `raw/` path with the manifest's sha256 (review r4, S3). A directory listing gives length only, so
  done runs one Connect query, `SELECT path, length, sha2(content, 256) FROM read_files('<volume
  raw>', format => 'binaryFile', recursiveFileLookup => true)`, and compares path, length and sha256
  with the manifest. The query reads every byte once on serverless; its cost on the full archive is
  unmeasured.
- Run: `archive verify`; then upload only the missing files with `databricks fs cp` under the scope's
  profile, never `--overwrite`; then done again.
- A manifest path present with another sha256 is exit 1 naming it, nothing overwritten, with the
  recovery line (review r4, S5): `databricks fs rm dbfs:/Volumes/<catalog>/<prefix>bronze/raw/<path>
  --profile <p>`, then rerun. The likely cause is an upload killed mid-file; whether a Files API PUT is
  atomic is unverified. Bootstrap does not delete it itself, since a file it did not just write may be
  one the pipeline already read.
- Coverage, read from `raw/` only, never from `tables/` (review r4, S4), checked before the upload and
  failing with exit 2 ("the archive does not cover <what>; export a newer one or drop
  `--seed-from`"):
  - `backfill --check --today <date of last_forecast_at>` lists the chunks its plan wants that the
    archive's `raw/` paths lack, and must list none;
  - `history --check` must find every ticker's landing among the archive's `raw/yahoo/` files;
  - prices: bootstrap opens the archive's `raw/alphavantage/` and `raw/yahoo/` envelopes locally with
    the ingest's own envelope parser and requires a close on the last trading date at or before
    `TRAIN_AS_OF - 24 h`, by the calendar `jobs.load_calendar` reads, not one taken from the archive.
  The export copies `raw/` before it reads `tables/`, so a landing between the two can leave `tables/`
  newer than `raw/`; since nothing reads coverage from `tables/`, that only shows in the informational
  counts.
- Both `--check` modes are new. They compute the same plan against the volume or a path list and send
  nothing: they never call `om_ledger.append_local` or `backfill.record`, and never take
  `sender_lock` (`om-ledger.jsonl.lock`), so they run while dev's backfill chain holds it rather than
  exiting 75 (review r4, S6). `test_seed.py` asserts zero calls to all three.

With the seed done, phases 9 and 10 run their `--check` forms against the volume instead of their
loops, and phase 12 skips `ingest` and runs `score --as-of <last_forecast_at>`. A seeded run therefore
makes no Open-Meteo, Yahoo or Alpha Vantage call. The acceptance asserts it: the Mac's Open-Meteo ledger
(`~/.local/state/weather-signal/om-ledger.jsonl`, `backfill.py:22`) is byte-identical before and after
a seeded run, and the run's log lists no `ingest` run (the Alpha Vantage ledger lives in the scope's
own volume), `backfill` send or `history` fetch. The ledger lines carry no target (`backfill.py:185`,
`om_ledger.py:73`), so a send by dev's backfill chain during the run would break the byte-identical
check without any fault in bootstrap. Seeded iterations therefore start, like `t1_`, only after dev's
chain (PID 34617 when read, `hl-backfill2.sh`) is gone from `ps`; the acceptance runner refuses a
seeded run with exit 75 while `pgrep -f hl-backfill` finds one, and prints it.

`tables/` is not loaded. The pipeline rebuilds silver and gold from `raw/`, which is what a recreation
has to prove; loading the CSVs would skip the code under test. Verify prints each rebuilt table's
count beside the manifest's, as information.

Because the files are byte-identical, a seeded copy's rows at or before `D` are expected to equal
dev's exactly, which is a stronger expectation than the fetch path's (where ERA5 is assumed stable
between fetches).

## The champion

The owner ruled "Train and register it (Recommended)" on 2026-11-18. The model is `threshold_wf` v1 as
the backtest built it (`backtest_fit.py` on `foundation-r2`): sign and threshold chosen from a fixed
grid (`GRID_C`, coefficient plus or minus 1, `MIN_TRADES` 30) by the most next-session return over
sessions whose next close was known at the fit time. The grid search draws nothing at random, so it is
deterministic given its inputs; the evaluation's random-trader baseline runs with seed 0 and is
recorded.

**`TRAIN_AS_OF`.** The live champion is the fit at one fixed UTC instant, kept in `config.py` and in the
baseline file, so dev and every copy fit on the same labels. Labels arrive a fixed time after the close:
every CDW price lag is 24.0 h and Yahoo's `known_at` is close plus 24 h (measured, review r2, 4). The
rule: `TRAIN_AS_OF` sits at least 24 h after the last session close it includes, and the baseline cutoff
`D` is on or before that close. Train refuses (exit 1, nothing registered) unless the history phase is
done, so every ticker's history has landed, and the price table holds a close at or after
`TRAIN_AS_OF - 24 h`; a run earlier than that could fit on fewer labels and register a different model.
`TRAIN_AS_OF` changes only by a commit, which the analysis stage makes when it picks another model.

**Where it runs.** Probe and train are one bundle job, `train`, with job parameter `mode` (`train` by
default, `probe` from phase 5), validated in that shape on `accept` and `scratch` (r4). Both run on
serverless as the same identity, never from the Mac (review r3, 1).

**Who trains** (review r2, 5). The `train` job runs as the deploying user on `dev`, `scratch` and
`accept`, which have no `run_as`; that user creates the model through the bundle, so it may add
versions and set the alias. On `prod` the runner holds only `EXECUTE` on the model
(`resources/catalog.yml`), so a prod train would need `CREATE_MODEL_VERSION` and `MANAGE` granted in
the bundle, or stay an owner act. Prod is out of scope; "What this does not do" lists it. Because no
job on `dev`, `scratch` or `accept` runs as the runner, the runner's declared grants are created and
compared (line 2) but never exercised by a run on those targets; this plan tests that they exist, not
that they suffice. A prod deploy also needs the owner to hold `servicePrincipal.user` on the runner
(O12).

`train.py` (in the wheel; job `train`, entry point `weather-signal-train`, in `resources/train.yml`):

1. Read the backtest inputs (`jobs.backtest_inputs`) and build examples with `backtest_fit.labels` and
   the session features, as the backtest does, keeping only labels known at `TRAIN_AS_OF`.
2. `backtest_fit.fit(examples, TRAIN_AS_OF)`.
3. Compare the fit's compared tags with the current `@champion`'s. Equal: exit 0, nothing written.
4. Otherwise log an MLflow run under `/Shared/weather-signal-<prefix>train` with the params, the fit's
   figures and a pyfunc wrapper of `ThresholdModel` with an input signature. Unity Catalog registration
   takes a logged model with a signature (expected from the MLflow UC docs; the probe phase measures
   it), which is why the artifact exists.
5. Register a new version of `<catalog>.<prefix>gold.cdw_signal` and tag it. **Compared tags**, the
   same three in phase 11's done, step 3, the baseline and pass line 4 (N3):
   - `params`: canonical JSON (`sort_keys=True`, separators `,` and `:`) of
     `{"kind": "threshold", "coef": ..., "threshold": ...}`, the form `model.from_params` reads;
   - `train_as_of`: `TRAIN_AS_OF` in ISO 8601 UTC with a `Z`;
   - `fit`: `threshold_wf v1`.

   **Noted tags**, written for the record and never compared: `git_commit` (differs per clone and per
   commit), `mlflow_run_id`, `trained_at`. `MlflowClient` adds its own fields (version number,
   creation time, source run); none is compared.
6. Read the artifact back (review r2, 2): load the version as pyfunc and build the model from its tags
   through `jobs.champion`'s own path; both score every training session, and any difference in the
   actions, or a tag-built model that is `AlwaysHold`, stops the job before the alias with the version
   left unaliased.
7. Set `@champion`. Each step is checked on rerun by tag, so a run killed between registration and
   alias resumes at step 6.

`score` already loads `@champion` (`jobs.champion`), so no scoring code changes.

## Failure semantics

| Probe or act | Yes | No | Unknown |
|---|---|---|---|
| hard owner check | continue | print instruction, exit 2 | exit 1 naming it |
| soft owner check | continue | warning with the raw answer; verify exits 3 | warning with the raw answer; never stops (M7) |
| clean tree, no overrides file | continue | exit 2 | exit 1 |
| `--catalog` name and `catalogs get` | continue | exit 2 | exit 1 |
| another `t*_` prefix alive | exit 2 naming it and its `--destroy` line | continue | exit 1 |
| App count below 3 when this scope's App is absent | continue | exit 2 ("Up to 3 Databricks Apps per account") | exit 1 |
| principal by name | use it | create, set entitlements, look up again; a second miss is exit 1 | exit 1, no create |
| two principals of one name | n/a | n/a | exit 2 naming both IDs; `lookup:` errors the same way |
| secret key present | skip | put over stdin | exit 1, no put |
| warehouse | one, or the named one | none: exit 2; never create ("One SQL warehouse") | exit 1 |
| App of this scope's name exists | plan for it `update` or no change: done; `create`: bind | nothing to adopt: done | exit 1, no bind |
| plan for the App `delete` or `recreate` (adopt) | n/a | exit 1 with the plan lines | exit 1 |
| old App bundle folder present | exit 2 with the unbind commands | continue | exit 1 |
| plan after bind | `update` or no change: done | `create`, `delete`, `recreate`: exit 1, unbind printed | exit 1 |
| `bind` exits non-zero | n/a | exit 1 with the CLI's last lines; O11 never printed | exit 1 |
| `bundle plan` | no changes: done | changes: `bundle deploy` | unparsed action or key: exit 1, no deploy |
| `delete` or `recreate` on a schema, volume, model, pipeline or App | n/a | exit 1 with the plan lines, no deploy | exit 1 |
| `bundle deploy` | recheck plan | exit 1 with the CLI's last lines | exit 1 |
| model probe version `@probe` | done | `bundle run train --params mode=probe` | exit 1 |
| probe output `PROBE refused FEATURE_DISABLED` or `NOT_IMPLEMENTED` | n/a | exit 2: the train ruling cannot be met on this workspace | n/a |
| probe failed any other way, or no `PROBE` line | n/a | exit 1 with the run URL | exit 1 |
| `archive verify` | continue | exit 2 naming the differences | exit 1 |
| archive covers the backfill plan, the tickers and `TRAIN_AS_OF - 24 h` | continue | exit 2 naming the gap, nothing uploaded | exit 1 |
| volume holds a manifest path with other bytes | n/a | exit 1 naming it, nothing overwritten | exit 1 |
| volume holds every manifest path | seed done | upload the missing files | exit 1, no upload |
| pipeline tables present | done | `bundle run weather_signal` | exit 1 |
| `setup.done` (expected grants a subset of the direct grants) | done, no writes; extra grants logged | `run` on the missing parts | exit 1, no writes |
| a guard table replaced or open incident | n/a | exit 1 with the repair line, no writes | exit 1 |
| view or function hash differs | n/a | `replace_and_grant` | exit 1 |
| `bundle run` of a pipeline or job | succeeded | exit 1 with the run URL | bound reached: exit 1, the run is not cancelled |
| App deployment | SUCCEEDED from this source | `bundle run ui_app` | exit 1 |
| "free daily limit" | n/a | wait to 00:30 UTC next day, or 75 | n/a |
| busy workspace | wait, then 75 | continue | exit 1 |
| train inputs complete at `TRAIN_AS_OF` | continue | exit 1, nothing registered | exit 1 |
| champion's three compared tags equal the fit's | done | `bundle run train` | exit 1, nothing registered |
| pyfunc and tag-built model agree | set alias | exit 1, version left unaliased | exit 1 |
| signal row this hour | skip `score` | run it | exit 1, no `score` |
| launchd (dev) | skip | `install --yes` | exit 1 |
| destroy scope | target `scratch` and a `fullmatch` prefix | exit 2 before any call | n/a |
| destroy residue listing | delete only exact `tN_`/`tN-` names seen in two listings | nothing left | exit 1, nothing deleted |

## Hand steps

`bootstrap/steps.py` holds one registry, `HAND_STEPS`, each with an id, an owner (`code` or `owner`),
and for owner steps the probe argv template, the expected answer, hard or soft, and the instruction.
Preflight executes exactly those argv; `install.md` renders exactly those fields (M9).

### Steps that became code

| Id | Step | Now | Evidence it works on Free Edition |
|---|---|---|---|
| C1 | runner and agent principals, entitlements | phase 2 | measured, `service-principals.md`, R3-2 |
| C2 | Alpha Vantage key into the scope | phase 2 or after 4, stdin | stdin per `put-secret --help`; the put itself is measured on the first iteration |
| C3 | warehouse ID | preflight, `--var warehouse_id` | "One SQL warehouse" (limitations page) |
| C4 | runner and agent IDs | `lookup:` | measured |
| C5 | App principal and its grants, the second deploy | `${resources.apps.ui_app.service_principal_client_id}`, one deploy | `plan` ordering measured on scratch and accept; the deploy itself on the first iteration |
| C6 | `setup --runner --agent` | phase 7, read-only done | measured on dev |
| C7 | the agent's lost `USE_SCHEMA` on gold | in `gold_grants` | loss measured, repro M2 |
| C8 | provider service | `model_provider_services` | the REST create measured (gateway probe); the bundle create on the first iteration |
| C9 | pipeline, job and App loops | `bundle run` and the loops | measured on dev |
| C10 | champion | phases 5 and 11 | unverified on Free Edition until the probe |
| C11 | launchd | phase 13 | measured on this Mac |
| C12 | the dev App held by the old bundle | Lead's unbind once, then phase 3 | bind of an App unverified until the first dev run |
| C13 | the App's view grants after a replace | `replace_and_grant` | drop measured on dev (UI Engineer) |
| C14 | a recreation that refetches three quota days of weather | `--seed-from`, `archive export` | the tool's own volume check read from source; a seeded run unmeasured |

`--issue-secret` is cut (r1 should-fix 6). The agent runs as the owner's profile until the owner names
the secret act; O8 says so.

### Steps only the owner can do

| Id | Step | Kind | Probe | Instruction printed | Source |
|---|---|---|---|---|---|
| O1 | sign up for Free Edition | hard | `databricks current-user me --profile <p> -o json` exits 0 | `Sign up at https://www.databricks.com/learn/free-edition, then do O2.` | sign-in methods, limitations page |
| O2 | CLI login | hard | `databricks auth describe --profile <p>` exits 0 | `databricks auth login --host https://<your-workspace-host> --profile <p>  (a browser opens; sign in as the workspace owner)` | measured on this Mac |
| O3 | Alpha Vantage key file | hard: readable and non-empty; soft: mode wider than 600 | `test -s ~/.config/alphavantage/API_KEY`; `stat -f %Lp` | missing: `Get a free key at https://www.alphavantage.co/support/#api-key and save it to ~/.config/alphavantage/API_KEY`; wide mode: `chmod 600 ~/.config/alphavantage/API_KEY` | the file is 644 today (measured, repro M3) |
| O4 | Claude Code signed in | hard for phase 13, soft otherwise | `claude auth status` exits 0 | `claude auth login` | gateway probe; only the exit code is read |
| O5 | Managed MCP Servers preview | soft | `initialize` on `/ai-gateway/mcp-services/system.ai.dbsql` returns 200 | `Optional: as workspace admin, Settings > Previews > Managed MCP Servers` | managed-mcp docs; 200 measured, `ui/plan.md` |
| O6 | App consent on first open | none from the CLI; printed by verify | n/a | `Open <app url> signed in as the owner and allow the requested scopes once.` | Apps auth page; occurrence here recorded only in `brief.md`, unverified |
| O7 | Free Edition App stops and daily limit | none; phases 8 and 12 handle it | n/a | `Free Edition stopped Apps for today; bootstrap waits until 00:30 UTC, or rerun then. Apps also stop 24 h after a start or deploy; start it with weather-signal bootstrap ... --refresh.` | limitations page (24 h, 3 Apps); "free daily limit" measured, `findings.md` |
| O8 | name the agent principal's secret act | soft | `databricks auth describe --profile <p>-agent` exits 0 | `The agent runs as you until you create its OAuth secret (docs/agent.md).` | decision "Try a second principal, fall back to one" |
| O9 | reach crewkit's git source | hard for phase 13 | `git ls-remote https://github.com/deliciousmonster/crewkit.git refs/tags/v0.16.0` exits 0 | `crewkit is not reachable: make it public (decided; the act is yours) or gh auth login.` | `pyproject.toml` on `agent` |
| O10 | a Mac that does not sleep | none; stated by verify on dev | n/a | printed once | decisions 2026-11-17 |
| O11 | delete an App the bundle cannot bind | in `install.md`'s "dev of 2026-11 only" section; never printed by bootstrap | n/a | `The bundle cannot adopt <app>. Deleting it takes the UI down until bootstrap recreates it: databricks apps delete <app> --profile <p>, then rerun.` | Apps auth page (the principal goes with the App) |
| O12 | go-live only: let the owner act as the runner | printed-only: in `install.md`'s go-live section, and by `bootstrap --target prod`, which the scope refuses with exit 2 after printing it; no probe, since the role-assignment read path on Free Edition is unverified | n/a | `Before a prod deploy: as workspace admin, grant yourself the Service Principal: User role on weather-signal-runner (Identity and access > Service principals > weather-signal-runner > Permissions), or the deploy fails with 403 on run_as.` | review r4, runner identity; `databricks.yml:59-60` |

`docs/agent.md`'s account-console instruction is replaced by a pointer to O8, since Free Edition has
"No access to the account console" and the workspace secrets proxy is the measured path.

Left out: revoking the `users` and `account users` defaults on `workspace.default` and `system.ai`
(`ui/plan.md`, "Grants"); dev runs with them, so recreation does not touch them.

## Pinned IDs

All eight sites in the invariant table are removed. Principals come from `lookup:`, the App principal
by reference, the warehouse from preflight as `--var warehouse_id`, the profile from `--profile`.
`mcp_server.py` takes `--warehouse-id` as required, and the two integration tests read it from the same
lookup. `test_no_pinned_ids.py` scans tracked YAML and Python outside `tests/fixtures/` and `uv.lock`
with Python's `\b[0-9a-f]{16}\b` and the UUID pattern, so the 32-hex Genie ids in the
`serialized_space` string do not match.

## Docs

`docs/install.md` is written to be run. Each command the owner or the acceptance runs sits in a fenced
block tagged `sh run`, with placeholders only from a fixed set (`<p>`, `<host>`, `<target>`,
`<prefix>`). Between `<!-- generated -->` markers it carries the owner-step table, the phase list, the
exit-code table and the flag list, rendered from `HAND_STEPS`, `PHASES`, the exit constants and the
`argparse` parser. The old-bundle retirement is in a section marked "dev of 2026-11 only", outside the
`sh run` blocks, since a fresh workspace has nothing to retire.

Tests:
- `test_steps_doc.py` renders the generated blocks and fails on any difference; runs preflight against
  a fake runner and asserts the argv it executes equals the argv the doc shows (M9).
- `test_hand_steps_covered.py`: every id C1 to C14 and O1 to O12 is in `HAND_STEPS`, and every `owner`
  step has a probe or is marked printed-only.
- `test_acceptance_runner.py`: the runner extracts the `sh run` blocks in order, refuses an unknown
  placeholder, runs with stdin closed, and stops on the first non-zero exit.

## Acceptance

**The baseline.** `bootstrap --target dev --write-baseline tests/fixtures/baseline/dev-<date>.json
--cutoff D` reads dev and writes, with principals named by role (runner, agent, app), the prefix
stripped, and `D` and `TRAIN_AS_OF` recorded:

- **Inventory**: every bundle resource key, and every table, view and function in the four schemas,
  except the names this rule excludes (review r2, B). A name is excluded when it fullmatches
  `__materialization_mat_{pid}_[a-z0-9_]+`, where `{pid}` is the scope's own pipeline id with `-` as `_`
  (from `bundle summary`). Dev has 16 such tables, 1 in `dev_bronze`, 3 in `dev_gold`, 12 in
  `dev_silver` (measured, repro r2 B); each name embeds the pipeline id and ends in a counter, so a copy
  cannot reproduce it. The pipeline owns them; the comparison checks the tables it publishes, not its
  internals. A `__materialization_` name embedding any other id is not excluded and fails line 1, so a
  stray pipeline shows up. The baseline's format names the rule and the excluded count per schema,
  which is printed, not compared.
- **Grants**: the direct grants (`direct_grants`, N1) on each schema, volume, view, function and
  model, for the roles runner, agent and app. Other principals, the reader among them, are listed
  under `extra` and not compared (review r3, 5).
- **Data**: per table in the comparison list, the count and an order-independent digest over every
  column (review r2, 8) for rows dated at or before `D`, after the path rule below. Excluded columns,
  named, never "and the like": `silver.weather_observed_daily.fetched_at` and
  `silver.prices_daily.known_at` (timestamps of the fetch, measured types, review r4); the build adds
  any other column the pipeline source assigns from a fetch clock, and `test_compare.py` asserts the
  list equals what it finds in the source. Floating values are rendered with 12 significant digits
  before hashing.

**The path rule** (review r4, M1; owner, "Normalize, one confirm"). The pipeline copies
`_metadata.file_path` into a `path` column, so each row names the bronze file it came from, and that
name embeds the prefix: all 554,500 rows of `dev_silver.weather_observed_daily.path` begin
`/Volumes/workspace/dev_bronze/` (measured, repro r4), and a `t2_` copy's would begin
`/Volumes/workspace/t2_bronze/`. Before any digest, `normalize_path(scope, value)`:
- requires the value to begin with exactly `/Volumes/<catalog>/<prefix>bronze/`, the scope's own
  bronze volume, compared case-sensitively;
- strips that prefix, leaving a scope-free relative path such as
  `raw/open-meteo-era5/1991/01/01/00/5e7a66....json.gz`;
- on any other value (another prefix's volume, another catalog, a relative path, a null) fails line 3,
  naming the table, the column, the count of such rows and one example, rather than hashing it.

Columns it covers, by name: every column called `path` in a table the comparison digests. Today that is
one, `silver.weather_observed_daily.path`, the only line-3 column carrying the prefix (repro r4 tested
every string column of the seven tables). `silver.forecast_hourly`, `forecast_fill_check`,
`forecast_fill_quarantine` and `forecast_fill_summary` also carry `path` with the prefix on every row
(measured, repro r4); they are not in line 3, and the rule covers them by name the day one is added. As
a fence for a column nobody named, any digested string value that begins `/Volumes/` in a column not
called `path` fails line 3 too. The relative path still names the file, and file names are the sha256
of the content (`archive-bronze.py` README), so a row that points at the wrong file changes the digest;
`test_compare.py` mutates one row's `path` to another in-scope file and expects line 3 to fail, and to
a `dev_bronze` path on a `t2_` scope and expects the outside-scope failure.

"One confirm", as this plan reads the ruling: the first seeded iteration confirms the rule once, by
printing the distinct normalized paths of `weather_observed_daily` on both sides (dev has 31) and
requiring the two sets equal, before line 3's digest is trusted. If the Lead reads the ruling another
way, only this paragraph changes.

**Leap years** (review r4). `gold.normals` and `forecast_index` key on day of year
(`transform.py:360`, `:403`), so every leap-year date after Feb 28 draws on the next day's normal. Dev
and a copy run the same code on the same data, so the digests agree and line 3 is not sensitive to it.
The baseline does bake the flaw in: a later fix changes the `normals` and `forecast_index` digests and
possibly the fit and the calls, so the baseline, `TRAIN_AS_OF` and the params are rewritten in the
fix's commit. `D` and `TRAIN_AS_OF` are chosen outside a leap year's Mar 1 to Dec 31.
- **Champion**: the three compared tags (`params`, `train_as_of`, `fit`) and the champion's calls: the
  action `jobs.champion`'s model gives for each session at or before `D`, as a digest and a per-year
  action table. The noted tags are not recorded.
- **Backtest**: the walk-forward calls per session at or before `D`, with coef and threshold, as a
  digest and the per-year table (today: 1,591 buy, 972 hold, 806 sell over 3,369 sessions,
  `evaluation.txt`).

Dev must first be brought to the design (adopted App, the agent's gold grant, the champion trained),
all by bootstrap on dev. The baseline is committed by the Lead.

**Pass criteria.** verify exits 0 only when every line holds:
1. The inventory equals the baseline's, by key, after the exclusion rule.
2. Direct grants equal the baseline's per role (runner, agent, app) and securable, read by
   `direct_grants`, not from `bundle plan`; extra principals are printed.
3. Counts and digests equal for `silver.metros`, `silver.sessions`, `silver.weather_observed_daily`,
   `silver.prices_daily`, `gold.temp_index_daily`, `gold.normals`, `gold.forecast_index` (rows known
   at or before `D`), with `weather_observed_daily.path` rewritten by the path rule (strip
   `/Volumes/<catalog>/<prefix>bronze/`; any value outside the scope's own bronze volume fails), and
   `weather_observed_daily.fetched_at` and `prices_daily.known_at` excluded.
4. The champion version's `params`, `train_as_of` and `fit` tags equal the baseline's, string for
   string; `git_commit`, `mlflow_run_id`, `trained_at` and MLflow's own fields are not compared (N3).
5. The registered champion scores the baseline's sessions to the same calls (review r2, 1). Verify
   loads `@champion` through `jobs.champion`, the code `score` runs, asserts the model is not
   `AlwaysHold`, scores every session at or before `D` from the copy's own tables, and compares the
   actions with the baseline's champion calls session by session. The backtest's calls at or before
   `D` must also equal the baseline's.
6. Split by target (N2). On every target `gold.signal` has at least one row. On `dev`,
   `recommendations` and `agent_runs` have at least one row each. On `scratch` and `accept` both must
   exist with the columns `setup` gives them, and line 8 carries the agent instead. None of these is
   compared with the baseline: dev keeps 2014 test rows by decision, and live forecasts differ by
   fetch time. The alternative, a real agent hour on a copy, was rejected: the agent's own guard
   refuses a non-dry hour off `dev_` (`hour.py:74`), loosening it for a test would weaken the
   protection that keeps a copy from writing calls, and each hour spends Claude plan usage through the
   gateway for a row that proves no more than the dry run's inputs and the plist do.
7. The App's `app_status.state` is `RUNNING` with a SUCCEEDED active deployment, and its URL answers
   without a 5xx (review r2, 10); the snapshot exists and parses under the snapshot contract; the
   dashboard and Genie space exist. The acceptance runs verify with `--refresh`, which starts a stopped
   App first. `--skip-app` makes this line fail with exit 3.
8. On `accept` and `scratch`, the rendered plist parses and the dry-run hour exits 0, with the inputs
   it read logged; the log holds `adopt: nothing to adopt` with zero binds. Under `--seed-from`, the
   Open-Meteo ledger is byte-identical before and after and the log has no `ingest` or fetch.

Equality of history-derived rows is expected, not measured: ERA5 and the Previous Runs archive at
dates before `D` are assumed stable between fetches, and the 12-digit rendering is assumed to absorb
float noise. The first iteration measures both; a difference there is a finding for the Lead, not a
loosened line.

**The mutation check.** Once per series, on a scratch copy, the acceptance changes one thing and
expects verify to fail on the matching line and pass again after bootstrap reruns:

| Mutation | Line | Put back by |
|---|---|---|
| revoke the agent's gold `USE_SCHEMA` | 2 | phase 4, if `plan` sees the drift (below) |
| `ALTER VIEW v_ui_backtest SET TBLPROPERTIES ('weather_signal.ddl_sha256'='0')` | none at first; after the rerun, line 2 must still pass | phase 7's `replace_and_grant` (the view-grant check) |
| drop one `fn_ui_*` function | 1 | phase 7 |
| set the champion version's `params` tag to `{"kind": "other"}` | 4 and 5 | phase 11 |
| change the champion version's `git_commit` tag | none (a noted tag) | n/a |
| point one `weather_observed_daily` row's `path` at another in-scope file, or at `dev_bronze` on a `t2_` scope | 3 | unit only (`test_compare.py`): the table is pipeline-owned, so a live `UPDATE` is not available |
| grant the reader `SELECT` on one `v_ui_*` view, then force that view's hash stale | none; after the rerun the reader's grant is still there | phase 7 |
| `UPDATE` one non-key value of one `gold.signal_backtest` row | 5 | `bundle run backtest` under `--refresh` |

`test_compare.py` does the same on fixtures, mutating each column of each compared table in turn.

Whether the direct engine's `plan` sees a grant revoked outside the bundle is unverified (review r2, 9);
line 2 does not depend on it, since it reads `direct_grants`. The first iteration runs the revoke and
records the plan. If `plan` shows no change, phase 4's done also compares `direct_grants` with the plan's
declared grants and, on a difference, applies the declared set by SQL `GRANT`, the one place bootstrap
writes a bundle-owned grant; that branch is built only if the measurement needs it.

**Iterations in this workspace** (owner: "Prefixes now"). From a fresh clone in an empty folder:

```
git clone ~/Developer/tempstock/databricks/weather-signal /tmp/ws-accept-tN && cd /tmp/ws-accept-tN
python -m weather_signal.bootstrap.acceptance --install docs/install.md --profile weather-signal --target scratch --prefix tN_
```

then verify against the baseline and `--destroy`. One throwaway prefix at a time. The App phase runs on
the first iteration and the last before the second workspace; the others pass `--skip-app` and accept
exit 3 on line 7 only. With dev's App, one throwaway App makes two of the three Free Edition allows.
What counts toward the daily limit is unverified.

Seeded or fetched. Every iteration after the first passes `--seed-from` with an archive exported from
dev after the baseline, so it costs no Open-Meteo, Yahoo or Alpha Vantage call and does not compete
with dev's quota. The first iteration, `t1_`, runs the fetch path once, since that is shipped code no
seeded run reaches; it starts after dev's backfill is done and costs about three Open-Meteo quota days
and one Alpha Vantage call per `ingest`, expected from dev's measurements. Every iteration spends
serverless time that may reach the Free Edition quota, after which compute is "shut down and
unavailable for the rest of the day", dev's included.

**`--destroy`.** Accepts only target `scratch` and a prefix passing the scope rule, checked before any
call (`--target dev --destroy`, `--target accept --destroy`, `dev_`, `""`, `prod`, `t1`, `x1_`,
`"t1_\n"` are each a `test_destroy_scope.py` case). Then:
1. `bundle destroy` on that scope, which removes the schemas with their tables, the volumes, both
   models, the provider service under `tN_gold`, the jobs, the pipeline, the dashboard, the Genie
   space, the scope `weather-signal-tN_`, the App (its principal goes with it, Apps auth page) and the
   bundle's workspace folder. The pipeline sets `cascade_on_destroy` explicitly (framing).
2. A residue listing by exact name: schemas `tN_bronze` to `tN_ops`, Apps `tN-weather-signal-ui`, jobs
   and pipelines named `tN_weather-signal*`, dashboards and Genie spaces titled `tN_weather-signal`,
   scopes `weather-signal-tN_`, the folder `.bundle/weather-signal/scratch-tN_`, the experiment
   `/Shared/weather-signal-tN_train`. Anything seen in two listings is deleted by its own CLI verb
   (`DROP SCHEMA ... CASCADE` for a schema); an error in either listing deletes nothing.
3. Any other folder under `.bundle/weather-signal/` that is not `dev`, `prod`, `accept` or a live
   prefix's `scratch-tN_` is printed, never deleted (review r2, 12). Measured on 2026-11-18 (review
   r4, S7): the unprefixed `scratch` folder is gone; `scratch-t9_` and `accept` remain, left by this
   design's validate and plan runs. `scratch-t9_` goes with `--destroy --schema-prefix t9_`; the
   `accept` folder on this workspace holds no state, and the Lead removes it once with `databricks
   workspace delete --recursive`, since `--destroy` refuses `accept`.
4. Never touched: the runner, agent and reader principals, anything in `workspace.default`, the
   warehouse, the dev-prefixed or unprefixed names, the Mac's Open-Meteo ledger.

**Final acceptance on a second workspace** (owner: "2nd later"). Target `accept`, prefix `acc_`, the
second account's own profile; `-t accept` validates and plans (measured on this workspace, r3). It runs
the same acceptance runner from a fresh clone and `install.md` alone, with `--seed-from` the owner's
archive (the zero-call recreation the owner asked for), does O1 to O9 there, compares with the same
baseline, and installs no launchd job (phase 13), so this Mac's dev agent is never
repointed. Its adopt phase finds nothing (line 8). It adds what one account cannot: principal creation,
the warehouse and catalog of another account, and the owner steps on a fresh workspace. It shares this
Mac's Open-Meteo quota. `--destroy` refuses `accept`; deleting that account is the owner's.

## Platform calls

`databricks current-user me`, `auth describe`, `version`; `service-principals list|create`, SCIM
`PATCH`; `secrets list-secrets|put-secret`; `warehouses list`; `catalogs get`; `schemas list`; `apps
list|get`; `workspace get-status|list`; `pipelines list-pipelines|list-updates`; `jobs
list|list-runs|get-run-output`; `fs cp` (seed upload; archive export); the Files API directory listing;
`lakeview list`; `genie list-spaces`; `bundle plan|deploy|run|destroy|summary` and `bundle deployment
bind` with `--profile`, `-t`, `--var`; MLflow `MlflowClient` for the model versions, tags and aliases,
`mlflow.pyfunc.load_model`; Connect `SHOW GRANTS`, `SHOW TBLPROPERTIES`, `DESCRIBE`, `SHOW TABLES`,
digests, `GRANT`, `DROP SCHEMA ... CASCADE` (destroy residue only); `launchctl print|bootout|bootstrap`.
Bundle resources from framing's D2, D3, D5 and D6, at CLI 1.26.0; bind from the bundle commands page.

## Alternatives

- **A shell script composing today's commands.** The scratchpad loops were this; no unknown, no unit
  test. Rejected.
- **The App in its own bundle**, as now. Needs the two-pass deploy and an overrides file, and that
  sequence lost a grant on dev. Rejected; the measured `run_as` refusal is answered by declaring the
  App per target.
- **Deleting dev's App and letting the bundle create it.** Takes the UI down and changes its
  principal. Kept only as O11, when bind refuses.
- **`ALTER VIEW` in place of replace when unchanged.** Unneeded: an unchanged view is not touched.
- **Normalizing the materialization names** (pipeline id to a placeholder). The trailing counter is
  not known to be stable across copies; exclusion is exact and stated.
- **Probing the model in preflight.** Preflight writes nothing; the probe needs a schema the scope
  owns.
- **`lifecycle.started`** in place of `bundle run ui_app`. Unknown effect on an App Free Edition
  stopped; rejected until measured.
- **`job_run` resources** for the refresh: they fire on deploy, and a refresh must not run twice in an
  hour. Rejected.
- **`lookup: warehouse:`**: needs the warehouse's name in YAML, which another account may not share.
  Rejected; the count rule runs in preflight.
- **A UC `secret` resource for the key**: the direct engine records configuration in its state file,
  which would hold the key. Rejected; `put-secret` over stdin.
- **Terraform for principals**: a second tool for two objects. Rejected.
- **Training with a fresh fit at each run's `now`**: copies made on different days would fit on
  different labels and never compare equal. Rejected for `TRAIN_AS_OF`.
- **Copying dev's landed volume into a prefix** server side: needs dev to exist, so it is no
  recreation. The archive is the same files held on the Mac, which a fresh workspace can take.
- **Loading `tables/*.csv` into silver and gold**: skips the pipeline, which is the code a recreation
  has to prove. Rejected; the CSVs are printed beside the rebuilt counts.
- **Seeding every iteration, `t1_` included**: leaves the fetch path untested. Rejected for `t1_`.
- **A real agent hour on a copy** for line 6: rejected in line 6.

## What this does not do

- No prod deploy, no unpaused schedule, no prod App, no prod train (the runner lacks the model rights).
- No OAuth secret for any principal; no reader principal or Claude Code MCP wiring.
- No MCP preview, sign-up, App consent or limit change.
- No revoke of the platform's default grants.
- It does not delete dev's `workspace.default.weather_signal_agent` or `claude_subscription`; the owner
  may, once the dev agent runs on `dev_gold.claude_agent`.
- It does not compare the pipeline's internal `__materialization_` tables.
- It does not commit or host the archive; the owner keeps it outside the repo. It does not seed from
  `tables/`.
- It does not write agent rows on a copy (line 6).
- It does not choose the model; the analysis does, by changing `TRAIN_AS_OF` or the fit in a commit.
- It does not run the second-workspace acceptance; that waits on the owner's sign-up.

## Design note (for docs/design.md)

The bundle owns every object it can declare and every grant on those, the App's by reference, and
adopts an App that already exists by binding it. `weather-signal bootstrap` adds what the bundle
cannot: owner checks, two principals, one secret, the quota-bound loads, `setup`'s objects with a
replace that always re-grants, the champion fit at a fixed instant, the agent's launchd job, and a
comparison with a recorded baseline that scores the registered champion. Each phase asks the workspace
whether it is done, writes nothing when it is, and stops when it cannot tell. Throwaway copies run
under a `tN_` prefix and leave with `--destroy`, which touches nothing else.

A local archive of the bronze files, written by `weather-signal archive export`, seeds a new scope
with `--seed-from`, so a recreation sends nothing to Open-Meteo; the pipeline still rebuilds every
table from those files.

## Tests

| Test | Layer | CI | Mechanism | Fails on base because |
|---|---|---|---|---|
| `test_scope.py` | unit | linux | target and prefix pairs, `fullmatch`, catalog rule, backquoted `fq`, required profile, `app_prefix` | no scope |
| `test_steps_doc.py` | unit | linux | generated blocks equal; preflight's executed argv equals the doc's | no doc |
| `test_hand_steps_covered.py` | unit | linux | C1 to C14, O1 to O12 present | no registry |
| `test_no_pinned_ids.py` | unit | linux | ID patterns over tracked files | eight pinned sites |
| `test_phase_registry.py` | unit | linux | order, kinds, second-`done` rule; all phases `Done` gives zero write calls | no registry |
| `test_pipeline_done.py` | unit | linux | done list equals the pipeline source's `fq(...)` names; `gold.signal` absent | no phase |
| `test_unknown_stops.py` | unit | linux | each probe raising: zero calls to every create, put, deploy, bind, run, grant, delete spy | no bootstrap |
| `test_plan_parse.py` | unit | linux | the recorded `plan -o json` fixtures (r4 scratch, accept; dev at build); unknown action or missing key is Unknown; a `delete` or `recreate` on every type but `jobs` is exit 1 with zero deploy calls, `secret_scopes` and its `.permissions` entry included, and an invented type too; `jobs` passes | no parser |
| `test_adopt.py` | unit | linux | App absent: Done, zero binds; present with `create`: one bind with `--auto-approve`; `update` or no change: Done; `delete` or `recreate`: exit 1, no bind; `create` after bind: exit 1, unbind printed; any bind failure: exit 1 and no O11 text; old folder present: exit 2 | no adopt |
| `test_model_probe.py` | unit | linux | probe present: Done, no write; runs `bundle run train --params mode=probe`, never a local MLflow call; `PROBE refused FEATURE_DISABLED` exit 2 before phase 6; `PERMISSION_DENIED`, no `PROBE` line, or a lock error exit 1; run id from the `Run URL:` line, task run id from `get-run`'s `train` task, `get-run-output` called on the task run never the parent; missing URL or task is exit 1 | no probe |
| `test_seed.py` | unit | linux | done only when path, length and sha256 all match the manifest (a same-length file with another sha is not done); uploads only the missing; another sha exits 1 with the `fs rm` line, no overwrite; coverage read from `raw/` paths and envelopes, a `tables/` range newer than `raw/` does not help; each gap exit 2 before upload; `--check` makes zero calls to `append_local`, `record` and `sender_lock`, and succeeds while the lock is held; seeded run makes zero calls to ingest, backfill send and history fetch spies; runner refuses a seeded run with exit 75 while a backfill chain is in `ps` | no seed |
| `test_archive.py` | unit-archive | linux | verify: good archive 0; wrong sha, missing file, extra file each 2; export refuses a non-archive dir and swaps staging only when all verify; manifest has `schema_version`, `git_commit`, `last_forecast_at` | tool outside the repo |
| `test_backfill_loop.py` | unit | linux | 1,1,0; 65 then retry-held at once then 0; 65 twice; 75; `--no-wait`; no sleep on 65 | script |
| `test_history_loop.py` | unit | linux | next :20; deadline; untargeted entry with an empty volume stays NotDone | script |
| `test_app_phase.py` | unit | linux | limit text waits to 00:30 UTC next day; `--no-wait` 75; stopped with SUCCEEDED is done here, fails line 7 | script |
| `test_busy_workspace.py` | unit | linux | active runs wait then 75 | none |
| `test_destroy_scope.py` | unit | linux | refused pairs before any call; residue deleted only on two listings; stray folders printed, never deleted | none |
| `test_preflight.py` | unit | linux | hard and soft outcomes on yes, no, error; O3 mode 644 warns; bad catalog exit 2 | none |
| `test_compare.py` | unit | linux | each pass line fails on its own mutation; each column mutated in turn; the 16 dev materialization names excluded, one with a foreign id not; `AlwaysHold` champion fails line 5; a changed `git_commit` passes line 4; a `path` pointing at another in-scope file changes the digest; a `dev_bronze` path on a `t2_` scope, a null and a relative path each fail with the outside-scope message; a `/Volumes/` value in a column not called `path` fails; the excluded-column list equals the fetch-clock columns found in the pipeline source; inherited grant rows ignored and a reader's extra grant passes line 2; line 6 empty agent tables pass on `scratch`, fail on `dev` | none |
| `test_acceptance_runner.py` | unit | linux | `sh run` extraction, placeholders, closed stdin, first failure stops | none |
| `test_train.py` | unit-train | linux | fixed examples give the same params twice; the three compared tags equal means no write, a different `git_commit` still no write; `params` canonical JSON; labels after `TRAIN_AS_OF` excluded; incomplete inputs refuse; pyfunc and tag model disagreeing leaves no alias; `--mode probe` prints exactly one `PROBE` line | no train |
| `test_setup_done.py` | unit-setup | linux | a done fake gives Done and only read statements; the three measured `SHOW GRANTS` rows give one direct grant; an extra reader grant is Done and survives a replace; replaced table exits 1 with no write; every replace followed by its object's full grants; grant-only path on a matching hash; unchanged view not replaced | setup writes every run |
| `test_launchd_plist.py` (changed) | unit | linux | seven names with the prefix; label per target; service from the scope | six names |
| `test_bundle_targets_live.py` | integration | macos-local | `validate` for dev, scratch with and without prefix, accept, prod (no App); `plan` keys; the App reference in grants | one bundle per App |
| `test_adopt_live.py` | integration | macos-local | dev: `plan` for `apps.ui_app` is not `create`, App id unchanged from before the migration; a `tN_` prefix: adopt logs nothing to adopt | App held by the old bundle |
| `test_grants_live.py` | integration | macos-local | dev's direct grants on gold include the agent after a deploy | agent grant lost |
| `test_view_grants_live.py` | integration | macos-local | on a `tN_` prefix: grants on every view and function before, force one view's hash stale, rerun phase 7, direct grants equal (a reader grant added first survives); on dev: rerun phase 7, direct grants equal and zero writes logged | replace drops the grant |
| `test_baseline_live.py` | integration | macos-local | `--write-baseline` to a temp file twice gives equal digests | none |

## Verification, as commands

```sh
cd ~/Developer/tempstock/databricks/weather-signal/.worktrees/bootstrap
uv run pytest -q tests/unit/bootstrap tests/unit/test_train.py tests/unit/test_setup_done.py tests/unit/agent/test_launchd_plist.py
uv run ruff check . && uv run ruff format --check . && uv run mypy
UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-sync pytest -q tests/integration/bootstrap
uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir . --base main
uv run --project ~/Developer/crews/developercrew developer gates test-layers --repo . --base main \
  --plan ~/Developer/tempstock/databricks/agents/targets/weather-signal/products/bootstrap/plan.md
.venv-connect/bin/weather-signal bootstrap --profile weather-signal --target dev --only preflight
# after the Lead's unbind (Adopting the dev App):
.venv-connect/bin/weather-signal bootstrap --profile weather-signal --target dev
databricks apps get dev-weather-signal-ui --profile weather-signal -o json   # id 3d1e2e09-... unchanged
# control: a second dev run reports every phase Done and its log lists no create, put, bind, run, grant or DDL
.venv-connect/bin/weather-signal bootstrap --profile weather-signal --target dev
.venv-connect/bin/weather-signal bootstrap --profile weather-signal --target dev --write-baseline /tmp/b1.json --cutoff <D>
.venv-connect/bin/weather-signal archive export ~/Developer/tempstock/data --profile weather-signal --target dev
.venv-connect/bin/weather-signal archive verify ~/Developer/tempstock/data
# a seeded iteration: the Open-Meteo ledger byte-identical across it (line 8)
shasum ~/.local/state/weather-signal/om-ledger.jsonl > /tmp/l0; .venv-connect/bin/weather-signal bootstrap --profile weather-signal --target scratch --schema-prefix t2_ --seed-from ~/Developer/tempstock/data; shasum ~/.local/state/weather-signal/om-ledger.jsonl | diff /tmp/l0 -
# iteration, from a fresh clone (Acceptance), then:
.venv-connect/bin/weather-signal bootstrap --profile weather-signal --target scratch --schema-prefix t1_ --destroy --yes
databricks schemas list workspace --profile weather-signal -o json; databricks apps list --profile weather-signal -o json
databricks jobs list --profile weather-signal -o json; databricks pipelines list-pipelines --profile weather-signal -o json
databricks secrets list-scopes --profile weather-signal -o json        # no t1_ or t1- name in any
```

## Item map

| Item | Where answered |
|---|---|
| r1 M1 | phase 6 done from the pipeline source; `test_pipeline_done.py` |
| r1 M2 | agent in `gold_grants`; App by reference, one deploy; `test_grants_live.py`, line 2 |
| r1 M3 | O3 split into hard readable and soft mode |
| r1 M4 | structural done, `--refresh`, 24 h stop in phases 8 and 12, O7 |
| r1 M5 | every phase `checked`; phase 4 by `bundle plan`; setup now checked too |
| r1 M6 | `Scope` with `fullmatch`; `schema_prefix` without default (measured); no overrides file; destroy only on `scratch` |
| r1 M7 | soft unknown is a warning |
| r1 M8 | baseline, pass lines 1 to 8, mutation table, exit 3, no launchd off dev |
| r1 M9 | argv as data, doc rendered from it, executed by the acceptance runner |
| r1 S1 to S8 | as round 2; S1 changed by r2 should-fix 6 |
| r2 A | "Adopting the dev App": Lead's unbind and old destroy once, phase 3 bind, O11; `test_adopt.py`, `test_adopt_live.py`, line 8 for a fresh workspace |
| r2 B | inventory exclusion rule by the scope's own pipeline id; `test_compare.py` with the 16 names |
| r2 1 | line 5 scores `@champion` through `jobs.champion`; `AlwaysHold` fails; mutation of `params` |
| r2 2 | train step 6 reads the artifact and compares it with the tag-built model |
| r2 3 | phase 5 model probe, before pipeline and backfill |
| r2 4 | `TRAIN_AS_OF` 24 h margin rule; train refuses on incomplete inputs |
| r2 5 | "Who trains": deployer on dev, scratch, accept; prod out of scope |
| r2 6 | the 65 wait dropped, reason stated |
| r2 7 | "Setup without writes": read-only done, writes only what is missing, repair line with no writes |
| r2 8 | digests over every column but named fetch-time ones; per-column fixture mutations; live `UPDATE` mutation |
| r2 9 | line 2 reads direct grants; the first iteration measures plan drift; fallback named |
| r2 10 | line 7 requires RUNNING and a non-5xx answer; verify under `--refresh` starts the App |
| r2 11 | Branches by name with ancestor checks, no SHAs |
| r2 12 | destroy step 3 prints stray folders; the `scratch` folder named for the Lead |
| r2 13 | catalog rule and `Scope.fq` backquoting |
| r2 14 | `-t accept` validated and planned (measured, `bootstrap-r3/`) |
| view grants (coordinator) | `replace_and_grant`; unchanged views untouched; `test_setup_done.py`, `test_view_grants_live.py`, mutation row 2 |
| r3 N1 | `direct_grants` (ObjectKey and ObjectType equal the object's own); used by `setup.done`, `replace_and_grant`, baseline, line 2 |
| r3 N2 | line 6 split by target; reason for not running a real hour on a copy |
| r3 N3 | three compared tags named in phase 11, train step 3 and 5, the baseline and line 4; noted tags never compared |
| r3 1 | probe is `bundle run train --params mode=probe`, the train job's route; `PROBE refused` predicate |
| r3 2 | probe residue on dev and in the inventory; destroy and Trash |
| r3 3 | adopt done only on `update` or no change; phase 4 refuses `delete`/`recreate` on guarded types; deploy without `--auto-approve`, stdin closed |
| r3 4 | any bind failure exit 1; O11 never printed by bootstrap |
| r3 5 | subset check, extras logged; `replace_and_grant` re-applies grants read before the replace; reader outside line 2 roles |
| r3 6 | `-t accept` and `-t scratch` rerun in the design's shape (`bootstrap-r4/`); the bound App's view-grant gap stated |
| r3 7 | phase 12 compares session dates with the last session at or before `TRAIN_AS_OF - 24 h` |
| r3 8 | function expected sets from measurement; comment read checked at build, `ops.ddl_hashes` fallback and its gap named |
| owner, `--seed-from` | "Seeding from an archive", phase 5a, `archive export|verify`, `test_seed.py`, `test_archive.py`, line 8; `t1_` keeps the fetch path |
| r4 M1 | the path rule (strip `/Volumes/<catalog>/<prefix>bronze/`, outside-scope fails), named in line 3; one-confirm paragraph; mutation row and `test_compare.py` cases |
| r4 fetch-time columns | `fetched_at`, `known_at` named, build-checked against the source |
| r4 S1 | phase 4 default-deny, safe list `jobs` only, type from the key's second segment |
| r4 S2 | task run id chain from `Run URL:`; probe exits 0 on both answers |
| r4 S3 | seed done by sha256 over `read_files` binaryFile |
| r4 S4 | coverage read from `raw/` paths and envelopes |
| r4 S5 | `fs rm` recovery line for a mismatched file |
| r4 S6 | `--check` never appends or locks; seeded runs wait for dev's chain to end |
| r4 S7 | destroy step 3 restated from the measured folders |
| r4 S8 | perpetual `update` returns to the Lead before build |
| r4 S9 | function replace dropping grants stays expected; re-grant covers it |
| r4 runner identity | O12, go-live only; runner grants created and compared, not exercised |
| r4 leap years | baseline note; `D` and `TRAIN_AS_OF` outside a leap year's Mar 1 to Dec 31 |
| framing 1 to 8 | as round 2: sources; App per target; grants by reference; provider service per prefix; `lookup:`; `bundle run` and `plan`; Free Edition limits; fresh clone and no launchd on `accept` |
| owner, champion | phases 5 and 11, "The champion", line 5 |
