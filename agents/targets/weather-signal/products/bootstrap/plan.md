---
slug: bootstrap
target: weather-signal
task: design
track: products
round: 2
written: 2026-11-18
previous: scratch/plan-r1.md (round 1)
status: design, no code
repository: ~/Developer/databricks/weather-signal (read at ui 1c0499d, agent a30b69f; experiments in a scratch clone of ui 1c0499d)
modules:
  - src/weather_signal/bootstrap/ (new: scope, steps registry, phases, loops, baseline and compare, destroy, acceptance runner)
  - src/weather_signal/train.py and entry point weather-signal-train (new: the deterministic champion fit and registration)
  - src/weather_signal/cli.py (one `bootstrap` subparser; `--profile` default removed, line 184)
  - src/weather_signal/ui/mcp_server.py (warehouse default line 151 and profile default line 145 removed)
  - src/weather_signal/setup.py (grants only on objects setup creates: tables, views, functions; the App's SELECT on the v_ui_* views)
  - src/weather_signal/agent/launchd.py (profile, prefix, label per target)
  - databricks.yml, resources/*.yml, new resources/app.yml and resources/train.yml; app/databricks.yml deleted
  - tests/integration/ui/test_mcp_local.py:9, test_dashboard_datasets.py:11 (warehouse from the lookup)
  - docs/install.md (new, executable by the acceptance runner)
python: "3.12 (requires-python >=3.12,<3.13); bootstrap runs from the Databricks Connect venv"
inputs:
  - brief.md, "Mechanical recreation (owner, 2026-11-18)"
  - review-design-r1.md (M1 to M9, should-fix 1 to 8) and repro-design-r1.md (all nine reproduced)
  - framing.md (verdict better-alternative; changes 1 to 8)
  - 'owner survey 2026-11-18: "Prefixes now, 2nd later (Recommended)"; "Train and register it (Recommended)"'
  - evidence/2026-11-18/backtest/evaluation.txt (threshold_wf v1)
  - evidence/2026-11-18/bootstrap-r2/ (this round's bundle validate and plan runs)
  - state/decisions.md, state/findings.md, products/gateway-probe/findings.md, foundation/repro-round3.md R3-2
  - scratchpad hl-backfill2.sh, refresh-dev.sh, app-retry.sh (session 5c423971)
context_brief: none as a separate file; framing.md's sources D1 to D12 and this round's measurements stand in for it, listed under "Platform calls"
layers:
  - name: unit
    path: "tests/unit/bootstrap/test_*.py"
  - name: unit-train
    path: "tests/unit/test_train.py"
  - name: integration
    path: "tests/integration/bootstrap/test_*.py"
tests:
  - {name: tests/unit/bootstrap/test_scope.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_steps_doc.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_hand_steps_covered.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_no_pinned_ids.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_phase_registry.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_phase3_done.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_unknown_stops.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_plan_parse.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_backfill_loop.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_history_loop.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_app_phase.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_busy_workspace.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_destroy_scope.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_preflight.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_compare.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_acceptance_runner.py, ci: [linux]}
  - {name: tests/unit/test_train.py, ci: [linux]}
  - {name: tests/unit/agent/test_launchd_plist.py, ci: [linux]}
  - {name: tests/integration/bootstrap/test_bundle_targets_live.py, ci: [macos-local]}
  - {name: tests/integration/bootstrap/test_grants_live.py, ci: [macos-local]}
  - {name: tests/integration/bootstrap/test_baseline_live.py, ci: [macos-local]}
---

# weather-signal bootstrap, round 2: the project recreated from a clone

Round 1 built in Python four things the bundle already does. This round hands them back: one bundle
holds the App, its principal's grants by reference, the agent's Claude provider service and the
champion's training job; `bundle plan` says whether a deploy is current; `bundle run` starts each run;
`lookup:` names the principals. What stays in `weather-signal bootstrap` is what has no declarative
form on Free Edition: owner checks, creating two principals, one secret value, the warehouse by
count, `setup`'s tables and views, the quota-bound loops, the launchd agent, the comparison with a
recorded baseline, and the prefix guard around destroy. The owner ruled on 2026-11-18 that the
project includes a trained model, so bootstrap fits `threshold_wf` deterministically, registers it
and sets `@champion`, and the acceptance compares calls.

## The invariant

From a fresh `git clone` of `main`, a workspace the owner signed up for and a Mac carrying the
owner-only prerequisites, the commands in `docs/install.md`, run in order by a script that fails on
any prompt, reach a project equal to the recorded baseline under the pass criteria below. Each phase
decides whether it is done by asking the workspace or the bundle, never a local record. A probe that
cannot answer stops the run with nothing created, deleted, started or spent.

Where the code breaks this, read at `ui` 1c0499d unless noted:

| Where | What breaks it |
|---|---|
| branch `agent` | the agent and launchd job are on a separate branch from `ui` |
| `README.md` "Commands", "The UI" | the order of work and the two-pass App grant are prose |
| scratchpad loops | backfill, refresh and App start, with dev's pipeline and job IDs |
| `databricks.yml:17`, `resources/ui.yml:7,20`, `app/databricks.yml:18`, `ui/mcp_server.py:151`, `tests/integration/ui/test_dashboard_datasets.py:11`, `test_mcp_local.py:9` | pinned runner, App principal and warehouse IDs |
| `databricks.yml`, `app/databricks.yml` `workspace.profile`; `cli.py:184`, `mcp_server.py:145` | the owner's profile name |
| `databricks.yml:11` `schema_prefix` default `""` | a target that loses its prefix deploys to the unprefixed (prod) names (measured, repro M6.2) |
| `resources/ui.yml` `gold_grants` without the agent | dev's agent has lost `USE_SCHEMA` on `dev_gold` while keeping `MODIFY` on `recommendations` (measured, repro M2) |
| no file calls `set_registered_model_alias` | `jobs.champion` scores `AlwaysHold` on dev (review r1, champion section) |
| `agent/launchd.py` | profile names fixed; no schema prefix in the plist, so the installed agent reads unprefixed names |

## Branches

Measured on 2026-11-18: `ui` at 1c0499d contains `foundation-r2` 227c8fe and `main` cec6c55
(`git merge-base --is-ancestor` both succeed); `foundation` is an ancestor of `ui`; `agent` a30b69f
forks at 6ff283f and conflicts with `ui` only in `uv.lock` (`git merge-tree --write-tree ui agent`).

The order, done by the Lead, each step followed by the suite and the gates on `main`:

1. `main` fast-forwards to `ui`. That brings `foundation` and `foundation-r2` with it.
2. `agent` is rebased onto `main` by its own lane after its review and its foundation changes 10 to
   12; `uv.lock` is regenerated with `uv lock`, never hand-merged. `main` fast-forwards to it.
3. `bootstrap` is cut from `main` in `.worktrees/bootstrap`. Until step 2 lands, the build's agent
   phase is written against the rebased `agent` branch and lands after it.

Deleted after step 2, with `git branch -d` only: `foundation`, `foundation-r2`, `ui`, `agent`, and
their worktrees with `git worktree remove`. `~/Developer/databricks/weather-signal-foundation` goes
only once the backfill chain it runs (PID 34617, `state.md`) is gone from `ps` and `git status` is
clean. The README's "deploy dev only from the ui checkout" goes in step 1's follow-up commit.

## Bundle and CLI: who owns what

Measured this round in a scratch clone of `ui` 1c0499d, CLI 1.26.0, profile `weather-signal`, with
`bundle validate` and one `bundle plan` on a throwaway target `scratch` with prefix `t9_`; nothing
deployed. Output and the experimental config are in `evidence/2026-11-18/bootstrap-r2/`.

| Question | Result |
|---|---|
| `lookup: service_principal: weather-signal-runner` and `-agent` | resolve to `1b895fd1-...` and `1d4f74a4-...`, the application IDs `service-principals.md` records |
| `${var.schema_prefix}` in `workspace.root_path` | interpolates: `.../.bundle/weather-signal/scratch-t9_` |
| `schema_prefix` with no default, set by `dev` and `prod` only | `-t scratch` without `--var` is refused: "no value assigned to required variable schema_prefix"; `dev` and `prod` validate |
| the App in the main bundle under `prod`'s `run_as` | refused: "apps do not support a setting a run_as user that is different from the owner." |
| the App declared under `targets.dev.resources` and `targets.scratch.resources` only | `dev`, `scratch` and `prod` all validate; `prod` has no App and its grant lists name runner and agent only |
| grants naming `${resources.apps.ui_app.service_principal_client_id}` | `bundle plan` orders `schemas.gold.grants` and `volumes.ui.grants` after `apps.ui_app` (their `depends_on`), so one deploy suffices |
| `model_provider_services` with `anthropic.relayed` | in the plan as a create, parent `workspace.t9_gold` |
| `bundle plan -o json` shape | `{plan_version: 2, cli_version, plan: {<resource key>: {action, depends_on, new_state}}}`; 29 entries, all `create` |
| an App `uc_securable` naming a view that does not exist | not answerable by `validate` or `plan`; both accepted it. Settled by design below, not by measurement |

The App therefore moves into the main bundle, declared per target in `resources/app.yml` for `dev`,
`scratch` and `accept`, and `app/databricks.yml` is deleted. `prod` keeps `run_as` and no App, which
is where it stands today; the README's prod-App procedure is replaced by "a prod App needs `prod`
without `run_as`, or a bundle of its own; the owner's call at go-live".

Because the App is created in the same deploy that creates the schemas, and `setup` makes the views
later, the App's per-view `uc_securable` resources are dropped. The App keeps two resources, the
warehouse (`CAN_USE`) and the `ui` volume (`READ_VOLUME`), and `setup` grants `SELECT` on each
`v_ui_*` view to the App principal, which it reads by App name with `apps get`. The views are not
bundle-managed, so no deploy replaces those grants. This changes the UI design's App resource list
(`products/ui/plan.md`, "Grants"); the UI lane's tests `test_app_bundle.py` and
`test_app_grants_bundle.py` move with it.

The bundle owns: schemas, volumes, the registered model, the secret scope, the pipeline, the jobs
(`ingest`, `score`, `backtest`, `ui_snapshot`, and the new `train`), the dashboard, the Genie space,
the App, the provider service, and every grant on those, principals by `lookup:` and the App by
reference. Every grant on a bundle-managed securable lives in the bundle's grant variables; `setup`
grants only on what it creates. `bundle.engine: direct` is set explicitly.

The provider service becomes `resources.model_provider_services.agent_claude` under the target's gold
schema (`<prefix>gold.claude_agent`), so `--destroy` removes a scratch copy's and every iteration
tests the create branch. `launchd.py`'s `CREW_DATABRICKS_SERVICE` takes `<catalog>.<prefix>gold.claude_agent`
from the target. Dev's existing `workspace.default.weather_signal_agent` is left in place and unused
once the dev agent is reinstalled; deleting it is a one-line owner act, listed in "What this does not
do". The `parent` field's accepted form is unverified until the first scratch deploy; `plan` shows
`workspace.t9_gold`, while the REST probe used `schemas/workspace.default`.

The overrides file is gone: principals come from `lookup:`, the App by reference, the warehouse by
`--var warehouse_id`. Preflight refuses when any `.databricks/bundle/<target>/variable-overrides.json`
exists, since it outranks target variables (measured, repro M6.3); a fresh clone has none.

## `weather-signal bootstrap`

```
weather-signal bootstrap --profile <p> --target dev|scratch|accept [--schema-prefix tN_] [--catalog workspace]
                         [--warehouse-name <name>] [--only preflight|verify] [--refresh]
                         [--skip-app] [--no-wait] [--passes 6] [--history-deadline 72h]
weather-signal bootstrap --profile <p> --target dev|accept --write-baseline <file> --cutoff <date>
weather-signal bootstrap --profile <p> --target scratch --schema-prefix tN_ --destroy --yes
```

**Scope.** One frozen `Scope(profile, target, prefix, catalog, app_prefix)` is built before any call,
and every phase, bundle command and SQL string takes it. Rules, each a `test_scope.py` case:
`--profile` is required, with no default anywhere in the CLI; `dev` means prefix `dev_`, `accept`
means `acc_`, `scratch` requires a prefix that passes `re.fullmatch(r"t[0-9]{1,3}_", p)` (so `"t1_\n"`
fails, measured in repro M6.1); `prod` is refused; `app_prefix` is the prefix with `_` as `-`. Every
bundle command gets `--profile`, `-t`, `--var schema_prefix`, `--var app_prefix` and `--var
warehouse_id` from the scope, and the bundle refuses a scratch command missing the prefix by itself.

**Exit codes**, rendered into `install.md` from the module's constants: 0 done; 1 a phase failed or a
probe could not answer, and a rerun may clear it; 2 an owner step is missing or a usage error; 3
verify ran and the project is incomplete (`--skip-app`, or a soft owner step absent); 65 the backfill
held chunks twice (below); 75 another run holds the lock, or `--no-wait` met a wait.

**Lock and log.** One flock per scope, `bootstrap-<target>-<prefix>.lock`, from the `ingest.lock`
pattern. Each phase appends one line to `~/.local/state/weather-signal/bootstrap-<target>-<prefix>.jsonl`;
the file is history, never read to skip a phase.

### Phases

A phase is `checked` or `reconcile`, and `test_phase_registry.py` asserts the kind. A `checked` phase
has `done(scope) -> Done | NotDone | Unknown` and `run(scope)`; the driver runs `done`, on `NotDone`
runs `run`, then `done` again, and a second answer other than `Done` is exit 1. A `reconcile` phase
has no `done`: it runs every time and is safe by construction. `Unknown` anywhere stops the run with
exit 1 naming the probe.

Each `done` is structural: it exists, has its shape, is granted. Freshness (a recent snapshot, a
running App, a current signal) is reported by verify and acted on only under `--refresh`, so a rerun
on dev starts nothing and spends nothing.

1. **preflight** (checked, writes nothing). The owner steps from the registry, the machine checks
   (CLI at least 1.26.0, `uv`, the Connect venv, a clean tree, no overrides file), the catalog, the
   warehouse, the App count, a busy workspace (below), and for `scratch` that no other `t*_` prefix
   exists (schemas, Apps, jobs).
2. **principals and secret** (checked). Done when both principals exist exactly once with their two
   entitlements and the scope's key exists. Run creates a missing principal (`service-principals
   create`, SCIM `PATCH` for `databricks-sql-access` and `workspace-access`, measured R3-2) and puts
   the key over stdin when the scope exists; on a first run the scope does not exist yet, so the put
   happens after phase 3 and phase 2's done is rechecked there.
3. **bundle** (checked). Done when `bundle plan -o json` has no entry with an action other than the
   no-change action; run is `bundle deploy`. The no-change action's spelling is unverified (this
   round saw only `create`); `test_plan_parse.py` uses a fixture recorded from dev at build, and an
   unrecognized action or a missing key is `Unknown`. The App is created here with no deployment.
4. **pipeline** (checked). Done when the pipeline's own tables exist: the `fq(...)` names in
   `pipelines/weather_signal.py`, which `test_phase3_done.py` extracts from the source so the list
   cannot name a `setup` table (M1). Run is `bundle run weather_signal` under a 40 min subprocess
   bound.
5. **setup** (reconcile). `setup.run`, then grants on what setup created: the runner's and agent's
   table and function grants, and `SELECT` on each `v_ui_*` view to the App principal, looked up by
   App name. `RepairRefused` cannot occur on a new prefix (no guard row); on dev it prints the repair
   line and exits 1.
6. **app** (checked; `--skip-app` skips it and verify then exits 3). Done when the App has an active
   deployment that SUCCEEDED from the current source (`apps get`: `active_deployment.status.state`
   and its `source_code_path` under this target's bundle root). Run is `bundle run ui_app`, which
   starts the App and deploys its source. A refusal carrying "free daily limit" retries every 30 min
   until 00:30 UTC after the next midnight, or exits 75 under `--no-wait`. Free Edition stops an App
   "up to 24 hours after being started, updated, or redeployed" (limitations page); a stopped App with
   a SUCCEEDED deployment is done, and verify reports it stopped. `lifecycle.started` is not used: its
   effect on an App Free Edition stopped is unverified, and each deploy restarting it could spend the
   daily limit.
7. **backfill** (checked by the backfill's own exit 0). The loop below.
8. **history** (checked by `history`'s exit 0). The loop below. Its truth is the volume:
   `still_landed` rechecks each ticker's file (`ingest/history.py:122`). `history.json` hands a new
   target the old untargeted state (`history.py:50`); that only changes backoff, and
   `test_history_loop.py` runs a scratch prefix with an untargeted entry present to show the phase
   still waits on the volume.
9. **train** (checked). Done when `@champion` on `<prefix>gold.cdw_signal` exists and its version's
   tags equal the fit's: `params` JSON, `train_as_of`, `fit`. Run is `bundle run train`. Detail in
   "The champion".
10. **refresh** (checked). Done when `gold.signal` has at least one row, `gold.signal_backtest` has
    rows through the training cutoff, and `snapshot.json` exists in the `ui` volume. Run, or any run
    under `--refresh`: `bundle run ingest` (one Alpha Vantage call under the volume ledger, the
    current forecast), `bundle run score` (its `refresh` task updates the pipeline), `bundle run
    backtest`, `bundle run ui_snapshot`. `score` is skipped when a signal row exists for the current
    hour, so a resume never doubles an hour.
11. **agent** (checked). On `dev`: done when the plist on disk equals the rendered one and `launchctl
    print gui/$(id -u)/dev.weather-signal.agent` exits 0; run is `install --yes`. On `accept` and
    `scratch`: nothing is installed. The phase renders the plist for label
    `dev.weather-signal.agent.<target>` without `--yes`, checks it parses with the scope's profile,
    prefix and service, and runs one `agent run --dry-run --as-of <last HH:30Z>`. The Mac's dev label
    is never touched from another target.
12. **verify** (reads only). Compares with the baseline (below), reports freshness, prints the App URL
    and the one browser step left (consent).

### The loops

`bootstrap/loops.py` takes the command, clock and `sleep` as arguments.

**Backfill**, from `hl-backfill2.sh` and the README's codes. Before each pass it prints the
outstanding weighted cost and the earliest send from `Ledger.earliest_send`.

| Exit | Meaning (README) | Loop does |
|---|---|---|
| 0 | nothing outstanding | done |
| 1 | a failure a rerun may clear | sleep 600 s; after `--passes` (6) exit 1 |
| 65 | only held chunks remain | first time: wait to 00:00 UTC (the next quota day), run once with `--retry-held`, log it; a second 65 exits 65 |
| 75 | another sender holds the lock | exit 75 |

The automatic `--retry-held` once a quota day is this plan's rule for should-fix 1; the Lead may put
it to the owner, and `install.md` says what happens either way. Ceiling waits happen inside
`Driver.run`; under `--no-wait` the loop exits 75 when the next send is over 5 min away. Dev spent
6,948 weighted on 2026-11-17 and 6,984 on 2026-11-18 with about 5,650 left (`state.md`), so a full
backfill takes about three quota days. The ledger is one file per Mac, since Open-Meteo counts per
caller.

**History**: run; 0 done; 1 sleep to the next :20 UTC; past `--history-deadline` exit 1 with the
summary; 75 exits 75.

**A busy workspace.** Free Edition allows "One active pipeline per pipeline type" and "Max of 5
concurrent job tasks per account" (limitations page, cited by framing). Before phases 4, 9 and 10,
bootstrap lists active pipeline updates and active job runs on the profile (`pipelines list-updates`
per weather-signal pipeline, `jobs list-runs --active-only`). Any active run of another prefix's
pipeline, or any active weather-signal run at all, waits 60 s up to 60 min, then exits 75. Whether
"active" means running or merely existing is unverified; the first scratch iteration runs while dev's
pipeline exists idle and records whether its update is accepted.

## The champion

The owner ruled "Train and register it (Recommended)" on 2026-11-18. The model is `threshold_wf` v1 as
the backtest built it (`backtest_fit.py`, commit 227c8fe): sign and threshold chosen from a fixed grid
(`GRID_C`, coefficient plus or minus 1, `MIN_TRADES` 30) by the most next-session return over
sessions whose next close was known at the fit time. The grid search uses no random draw, so it is
deterministic given its inputs; the only randomness in the evaluation is the random-trader baseline,
which the train job runs with seed 0 and records.

The live champion is the fit at one fixed instant, `TRAIN_AS_OF`, kept in `config.py` and in the
baseline file, so dev and every copy fit on the same labels. It changes only by a commit, which the
analysis stage makes when it picks another model.

`train.py` (in the wheel; job `train`, entry point `weather-signal-train`, in `resources/train.yml`):

1. Read the backtest inputs (`jobs.backtest_inputs`) and build examples with `backtest_fit.labels`
   and the session features, as the backtest does.
2. `backtest_fit.fit(examples, TRAIN_AS_OF)`.
3. Compare with the current `@champion`'s tags. Equal: exit 0, nothing written.
4. Otherwise log an MLflow run under the target's experiment
   (`/Shared/weather-signal-<prefix>train`) with the params, the fit's figures and a pyfunc wrapper
   of `ThresholdModel` with an input signature; register it as a new version of
   `<catalog>.<prefix>gold.cdw_signal`; tag the version with `params`
   (`{"kind": "threshold", "coef": ..., "threshold": ...}`, the form `model.from_params` reads),
   `train_as_of`, `fit=threshold_wf v1` and the git commit; then set `@champion`. Each step is
   checked on rerun by tag, so a run killed between registration and alias resumes at the alias.

Whether a Unity Catalog model version can be created on Free Edition is unverified; the first scratch
iteration measures it, and a refusal there sends the slug back to the owner, since the ruling then
cannot be met on this edition. `score` already loads `@champion` (`jobs.champion`), so no scoring code
changes. The baseline records the champion's params; the copy must equal them.

## Failure semantics

| Probe or act | Yes | No | Unknown |
|---|---|---|---|
| hard owner check | continue | print instruction, exit 2 | exit 1 naming it |
| soft owner check | continue | warning with the raw answer; verify exits 3 | warning with the raw answer; never stops (M7) |
| clean tree, no overrides file | continue | exit 2 | exit 1 |
| another `t*_` prefix alive | exit 2 naming it and its `--destroy` line | continue | exit 1 |
| App count below 3 when this scope's App is absent | continue | exit 2 ("Up to 3 Databricks Apps per account") | exit 1 |
| principal by name | use it | create, set entitlements, look up again; a second miss is exit 1 | exit 1, no create |
| two principals of one name | n/a | n/a | exit 2 naming both IDs; `lookup:` errors the same way |
| secret key present | skip | put over stdin | exit 1, no put |
| warehouse | one, or the named one | none: exit 2; never create ("One SQL warehouse") | exit 1 |
| `bundle plan` | no changes: done | changes: `bundle deploy` | unparsed action or key: exit 1, no deploy |
| `bundle deploy` | recheck plan | exit 1 with the CLI's last lines | exit 1 |
| pipeline tables present | done | `bundle run weather_signal` | exit 1 |
| `bundle run` of a pipeline or job | succeeded | exit 1 with the run URL | bound reached: exit 1, the run is not cancelled |
| App deployment | SUCCEEDED from this source | `bundle run ui_app` | exit 1 |
| "free daily limit" | n/a | wait to 00:30 UTC next day, or 75 | n/a |
| busy workspace | wait, then 75 | continue | exit 1 |
| champion tags equal the fit | done | `bundle run train` | exit 1, nothing registered |
| signal row this hour | skip `score` | run it | exit 1, no `score` |
| launchd (dev) | skip | `install --yes` | exit 1 |
| destroy scope | target `scratch` and a `fullmatch` prefix | exit 2 before any call | n/a |
| destroy residue listing | delete only exact `tN_`/`tN-` names seen in two listings | nothing left | exit 1, nothing deleted |

## Hand steps

`bootstrap/steps.py` holds one registry, `HAND_STEPS`, each with an id, an owner (`code` or
`owner`), and for owner steps the probe argv template, the expected answer, hard or soft, and the
instruction. Preflight executes exactly those argv; `install.md` renders exactly those fields (M9).

### Steps that became code

| Id | Step | Now | Evidence it works on Free Edition |
|---|---|---|---|
| C1 | runner and agent principals, entitlements | phase 2 | measured, `service-principals.md`, R3-2 |
| C2 | Alpha Vantage key into the scope | phase 2 or after 3, stdin | stdin per `put-secret --help`; the put itself is measured on the first iteration |
| C3 | warehouse ID | preflight, `--var warehouse_id` | "One SQL warehouse" (limitations page) |
| C4 | runner and agent IDs | `lookup:` | measured this round |
| C5 | App principal and its grants, the second deploy | `${resources.apps.ui_app.service_principal_client_id}`, one deploy | `plan` ordering measured this round; the deploy itself on the first iteration |
| C6 | `setup --runner --agent` | phase 5 | measured on dev |
| C7 | the agent's lost `USE_SCHEMA` on gold | in `gold_grants` | loss measured, repro M2 |
| C8 | provider service | `model_provider_services` | the REST create measured (gateway probe); the bundle create on the first iteration |
| C9 | pipeline, job and App loops | `bundle run` and the loops | measured on dev |
| C10 | champion | phase 9 | unverified on Free Edition until t1 |
| C11 | launchd | phase 11 | measured on this Mac |

`--issue-secret` is cut (should-fix 6). The agent runs as the owner's profile until the owner names
the secret act; O8 says so.

### Steps only the owner can do

| Id | Step | Kind | Probe | Instruction printed | Source |
|---|---|---|---|---|---|
| O1 | sign up for Free Edition | hard | `databricks current-user me --profile <p> -o json` exits 0 | `Sign up at https://www.databricks.com/learn/free-edition, then do O2.` | sign-in methods, limitations page |
| O2 | CLI login | hard | `databricks auth describe --profile <p>` exits 0 | `databricks auth login --host https://<your-workspace-host> --profile <p>  (a browser opens; sign in as the workspace owner)` | measured on this Mac |
| O3 | Alpha Vantage key file | hard: readable and non-empty; soft: mode wider than 600 | `test -s ~/.config/alphavantage/API_KEY`; `stat -f %Lp` | missing: `Get a free key at https://www.alphavantage.co/support/#api-key and save it to ~/.config/alphavantage/API_KEY`; wide mode: `chmod 600 ~/.config/alphavantage/API_KEY` | the file is 644 today (measured, repro M3) |
| O4 | Claude Code signed in | hard for phase 11, soft otherwise | `claude auth status` exits 0 | `claude auth login` | gateway probe; the output format across versions is unverified, so only the exit code is read |
| O5 | Managed MCP Servers preview | soft | `initialize` on `/ai-gateway/mcp-services/system.ai.dbsql` returns 200 | `Optional: as workspace admin, Settings > Previews > Managed MCP Servers` | managed-mcp docs; 200 measured, `ui/plan.md` |
| O6 | App consent on first open | none from the CLI; printed by verify | n/a | `Open <app url> signed in as the owner and allow the requested scopes once.` | Apps auth page; occurrence here recorded only in `brief.md`, unverified |
| O7 | Free Edition App stops and daily limit | none; phase 6 handles it | n/a | `Free Edition stopped Apps for today; bootstrap waits until 00:30 UTC, or rerun then. Apps also stop 24 h after a start or deploy; start it with weather-signal bootstrap ... --refresh.` | limitations page (24 h, 3 Apps); "free daily limit" measured, `findings.md`; how the limit was raised on 2026-11-18 is not recorded |
| O8 | name the agent principal's secret act | soft | `databricks auth describe --profile <p>-agent` exits 0 | `The agent runs as you until you create its OAuth secret (docs/agent.md).` | decision "Try a second principal, fall back to one" |
| O9 | reach crewkit's git source | hard for phase 11 | `git ls-remote https://github.com/deliciousmonster/crewkit.git refs/tags/v0.16.0` exits 0 | `crewkit is not reachable: make it public (decided; the act is yours) or gh auth login.` | `pyproject.toml` on `agent` |
| O10 | a Mac that does not sleep | none; stated by verify on dev | n/a | printed once | decisions 2026-11-17 |

`docs/agent.md`'s account-console instruction is replaced by a pointer to O8, since Free Edition has
"No access to the account console" and the workspace secrets proxy is the measured path.

Left out: revoking the `users` and `account users` defaults on `workspace.default` and `system.ai`
(`ui/plan.md`, "Grants"); dev runs with them, so recreation does not touch them.

## Pinned IDs

All eight sites in the table above are removed. Principals come from `lookup:`, the App principal by
reference, the warehouse from preflight as `--var warehouse_id`, the profile from `--profile`.
`mcp_server.py` takes `--warehouse-id` as required, and the two integration tests read it from the
same lookup. `test_no_pinned_ids.py` scans tracked YAML and Python outside `tests/fixtures/` and
`uv.lock` with Python's `\b[0-9a-f]{16}\b` and the UUID pattern, so the 32-hex Genie ids in the
`serialized_space` string do not match.

## Docs

`docs/install.md` is written to be run. Each command the owner or the acceptance runs sits in a
fenced block tagged `sh run`, with placeholders only from a fixed set (`<p>`, `<host>`, `<target>`,
`<prefix>`). Between `<!-- generated -->` markers it carries the owner-step table, the phase list,
the exit-code table and the flag list, rendered from `HAND_STEPS`, `PHASES`, the exit constants and
the `argparse` parser.

Tests:
- `test_steps_doc.py` renders the generated blocks and fails on any difference; runs preflight
  against a fake runner and asserts the argv it executes equals the argv the doc shows (M9).
- `test_hand_steps_covered.py`: every id C1 to C11 and O1 to O10 is in `HAND_STEPS`, and every
  `owner` step has a probe or is marked printed-only.
- `test_acceptance_runner.py`: the runner extracts the `sh run` blocks in order, refuses an unknown
  placeholder, runs with stdin closed, and stops on the first non-zero exit.

## Acceptance

**The baseline.** `bootstrap --target dev --write-baseline tests/fixtures/baseline/dev-<date>.json
--cutoff D` reads dev and writes, with principals named by role (runner, agent, app) and the prefix
stripped:
- the resource inventory from `bundle plan` and the workspace: every bundle resource key, every table,
  view and function in the four schemas;
- `SHOW GRANTS` on each schema, volume, view, function and the model, per role;
- per table in the comparison list, the count and an order-independent digest of its key columns for
  rows dated at or before `D`;
- the champion's tags and `TRAIN_AS_OF`;
- the backtest's calls: per session at or before `D`, the action and the model's coef and threshold,
  as a digest and as the per-year action table (today's run: 1,591 buy, 972 hold, 806 sell over
  3,369 sessions, `evaluation.txt`).

Dev must first be brought to the design: deployed from `main` with the agent's gold grant restored
and the champion trained, both by bootstrap on dev itself. The baseline is committed by the Lead.

**Pass criteria.** verify exits 0 only when every line holds:
1. The inventory equals the baseline's, by key.
2. Grants equal the baseline's per role and securable.
3. Counts and digests equal for `silver.metros`, `silver.sessions`, `silver.weather_observed_daily`,
   `silver.prices_daily`, `gold.temp_index_daily`, `gold.normals`, `gold.forecast_index` (rows known
   at or before `D`).
4. The champion's `params` equal the baseline's.
5. The backtest's calls at or before `D` equal the baseline's, session by session.
6. `gold.signal`, `recommendations` and `agent_runs` have at least one row each; they are not compared,
   since dev keeps 2014 test rows by decision and live forecasts differ by fetch time.
7. The App has a SUCCEEDED deployment, the snapshot exists and parses under the snapshot contract,
   and the dashboard and Genie space exist. `--skip-app` makes this line fail with exit 3.
8. On `accept` and `scratch`, the rendered plist parses and the dry-run hour exits 0.

Equality of history-derived rows is expected, not measured: ERA5 and the Previous Runs archive at
dates before `D` are assumed stable between fetches.

**The mutation check.** Once per series, on a scratch copy, the acceptance removes one thing and
expects verify to fail on the matching line: revoke the agent's gold `USE_SCHEMA` (line 2), drop one
`fn_ui_*` function (line 1), unset `@champion` (line 4). Each is put back by rerunning bootstrap.

**Iterations in this workspace** (owner: "Prefixes now"). From a fresh clone in an empty folder:

```
git clone ~/Developer/databricks/weather-signal /tmp/ws-accept-tN && cd /tmp/ws-accept-tN
python -m weather_signal.bootstrap.acceptance --install docs/install.md --profile weather-signal --target scratch --prefix tN_
```

then verify against the baseline and `--destroy`. One throwaway prefix at a time. The App phase runs
on the first iteration and the last before the second workspace; the others pass `--skip-app` and
accept exit 3 on line 7 only. With dev's App, one throwaway App makes two of the three Free Edition
allows. What counts toward the daily limit is unverified.

Costs, expected from dev's measurements: about three Open-Meteo quota days for the backfill, during
which dev's daily resume competes, so the first iteration starts after dev's backfill is done; one
Alpha Vantage call per `ingest` run; serverless use that may reach the Free Edition quota, after which
compute is "shut down and unavailable for the rest of the day", dev's included.

**`--destroy`.** Accepts only target `scratch` and a prefix passing the scope rule, checked before any
call (`--target dev --destroy`, `--target accept --destroy`, `dev_`, `""`, `prod`, `t1`, `x1_`,
`"t1_\n"` are each a `test_destroy_scope.py` case). Then:
1. `bundle destroy` on that scope, which removes the schemas with their tables, the volumes, the
   model, the provider service under `tN_gold`, the jobs, the pipeline, the dashboard, the Genie
   space, the scope `weather-signal-tN_`, the App (its principal goes with it, Apps auth page) and the
   bundle's workspace folder. The pipeline sets `cascade_on_destroy` explicitly (framing).
2. A residue listing by exact name: schemas `tN_bronze` to `tN_ops`, Apps `tN-weather-signal-ui`, jobs
   and pipelines named `tN_weather-signal*`, dashboards and Genie spaces titled `tN_weather-signal`,
   scopes `weather-signal-tN_`, the folder `.bundle/weather-signal/scratch-tN_`, the experiment
   `/Shared/weather-signal-tN_train`. Anything seen in two listings is deleted by its own CLI verb
   (`DROP SCHEMA ... CASCADE` for a schema); an error in either listing deletes nothing.
3. Never touched: the runner, agent and reader principals, anything in `workspace.default`, the
   warehouse, the dev-prefixed or unprefixed names, the Mac's Open-Meteo ledger.

**Final acceptance on a second workspace** (owner: "2nd later"). Target `accept`, prefix `acc_`, the
second account's own profile. It runs the same acceptance runner from a fresh clone and `install.md`
alone, does O1 to O9 there, compares with the same baseline, and installs no launchd job (phase 11),
so this Mac's dev agent is never repointed. It adds what one account cannot: principal creation,
the warehouse and catalog of another account, and the owner steps on a fresh workspace. It shares
this Mac's Open-Meteo quota. `--destroy` refuses `accept`; deleting that account is the owner's.

## Platform calls

`databricks current-user me`, `auth describe`, `version`; `service-principals list|create`, SCIM
`PATCH`; `secrets list-secrets|put-secret`; `warehouses list`; `catalogs get`; `schemas list`; `apps
list|get`; `pipelines list-pipelines|list-updates`; `jobs list|list-runs`; `lakeview list`; `genie
list-spaces`; `bundle plan|deploy|run|destroy` with `--profile`, `-t`, `--var`; MLflow
`MlflowClient` for the model version, tags and alias; Connect `SHOW GRANTS`, `SHOW TABLES`, digests,
`DROP SCHEMA ... CASCADE` (destroy residue only); `launchctl print|bootout|bootstrap`. Bundle
resources from framing's D2, D3, D5 and D6, at CLI 1.26.0.

## Alternatives

- **A shell script composing today's commands.** The scratchpad loops were this; no unknown, no unit
  test. Rejected.
- **The App in its own bundle**, as now. Needs the two-pass deploy and an overrides file, and that
  sequence lost a grant on dev. Rejected; the measured `run_as` refusal is answered by declaring the
  App per target instead.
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
- **Copying dev's landed volume into a prefix**: does not test recreation. Rejected.

## What this does not do

- No prod deploy, no unpaused schedule, no prod App.
- No OAuth secret for any principal; no reader principal or Claude Code MCP wiring.
- No MCP preview, sign-up, App consent or limit change.
- No revoke of the platform's default grants.
- It does not delete dev's `workspace.default.weather_signal_agent` or `claude_subscription`; the owner
  may, once the dev agent runs on `dev_gold.claude_agent`.
- It does not choose the model; the analysis does, by changing `TRAIN_AS_OF` or the fit in a commit.
- It does not run the second-workspace acceptance; that waits on the owner's sign-up.

## Design note (for docs/design.md)

The bundle owns every object it can declare and every grant on those, the App's by reference.
`weather-signal bootstrap` adds what the bundle cannot: owner checks, two principals, one secret, the
quota-bound loads, the champion fit at a fixed instant, the agent's launchd job, and a comparison with
a recorded baseline. Each phase asks the workspace whether it is done and stops when it cannot tell.
Throwaway copies run under a `tN_` prefix and leave with `--destroy`, which touches nothing else.

## Tests

| Test | Layer | CI | Mechanism | Fails on base because |
|---|---|---|---|---|
| `test_scope.py` | unit | linux | target and prefix pairs, `fullmatch`, required profile, `app_prefix` | no scope |
| `test_steps_doc.py` | unit | linux | generated blocks equal; preflight's executed argv equals the doc's | no doc |
| `test_hand_steps_covered.py` | unit | linux | C1 to C11, O1 to O10 present | no registry |
| `test_no_pinned_ids.py` | unit | linux | ID patterns over tracked files | eight pinned sites |
| `test_phase_registry.py` | unit | linux | order, kinds, second-`done` rule | no registry |
| `test_phase3_done.py` | unit | linux | done list equals the pipeline source's `fq(...)` names; `gold.signal` absent | no phase |
| `test_unknown_stops.py` | unit | linux | each probe raising: zero calls to every create, put, deploy, run, delete spy | no bootstrap |
| `test_plan_parse.py` | unit | linux | the recorded `plan -o json` fixtures; unknown action or missing key is Unknown | no parser |
| `test_backfill_loop.py` | unit | linux | 1,1,0; 65 then wait then retry-held then 0; 65 twice; 75; `--no-wait` | script |
| `test_history_loop.py` | unit | linux | next :20; deadline; untargeted entry with an empty volume stays NotDone | script |
| `test_app_phase.py` | unit | linux | limit text waits to 00:30 UTC next day; `--no-wait` 75; stopped with SUCCEEDED is done | script |
| `test_busy_workspace.py` | unit | linux | active runs wait then 75 | none |
| `test_destroy_scope.py` | unit | linux | refused pairs before any call; residue deleted only on two listings | none |
| `test_preflight.py` | unit | linux | hard and soft outcomes on yes, no, error; O3 mode 644 warns | none |
| `test_compare.py` | unit | linux | each pass line fails on its own mutation of a fixture | none |
| `test_acceptance_runner.py` | unit | linux | `sh run` extraction, placeholders, closed stdin, first failure stops | none |
| `test_train.py` | unit-train | linux | fixed examples give the same params twice; tags equal means no write; labels after `TRAIN_AS_OF` excluded | no train |
| `test_launchd_plist.py` (changed) | unit | linux | seven names with the prefix; label per target; service from the scope | six names |
| `test_bundle_targets_live.py` | integration | macos-local | `validate` for dev, scratch with and without prefix, accept, prod (no App); `plan` keys; the App reference in grants | one bundle per App |
| `test_grants_live.py` | integration | macos-local | dev's `SHOW GRANTS` on gold includes the agent after a deploy | agent grant lost |
| `test_baseline_live.py` | integration | macos-local | `--write-baseline` to a temp file twice gives equal digests | none |

## Verification, as commands

```sh
cd ~/Developer/databricks/weather-signal/.worktrees/bootstrap
uv run pytest -q tests/unit/bootstrap tests/unit/test_train.py tests/unit/agent/test_launchd_plist.py
uv run ruff check . && uv run ruff format --check . && uv run mypy
UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-sync pytest -q tests/integration/bootstrap
uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir . --base main
uv run --project ~/Developer/crews/developercrew developer gates test-layers --repo . --base main \
  --plan ~/Developer/databricks/agents/targets/weather-signal/products/bootstrap/plan.md
.venv-connect/bin/weather-signal bootstrap --profile weather-signal --target dev --only preflight
# control: a second dev run reports every checked phase Done and its log lists no create, put, run or delete
.venv-connect/bin/weather-signal bootstrap --profile weather-signal --target dev
.venv-connect/bin/weather-signal bootstrap --profile weather-signal --target dev --write-baseline /tmp/b1.json --cutoff <D>
# iteration, from a fresh clone (Acceptance), then:
.venv-connect/bin/weather-signal bootstrap --profile weather-signal --target scratch --schema-prefix t1_ --destroy --yes
databricks schemas list workspace --profile weather-signal -o json; databricks apps list --profile weather-signal -o json
databricks jobs list --profile weather-signal -o json; databricks pipelines list-pipelines --profile weather-signal -o json
databricks secrets list-scopes --profile weather-signal -o json        # no t1_ or t1- name in any
```

## Item map

| Item | Where answered |
|---|---|
| M1 | phase 4 done from the pipeline source; `test_phase3_done.py` |
| M2 | agent in `gold_grants`; App by reference, one deploy; `test_grants_live.py`, pass line 2 |
| M3 | O3 split into hard readable and soft mode |
| M4 | structural done, `--refresh`, 24 h stop in phase 6 and O7 |
| M5 | `checked` and `reconcile` kinds; phase 3 by `bundle plan` |
| M6 | `Scope` with `fullmatch`; `schema_prefix` without default (measured); no overrides file; destroy only on `scratch` |
| M7 | soft unknown is a warning |
| M8 | recorded baseline, pass lines 1 to 8, mutation check, exit 3, no launchd off dev, champion compared |
| M9 | argv as data, doc rendered from it, executed by the acceptance runner |
| S1 | retry-held once per quota day; stops listed in install.md |
| S2 | Branches rewritten from 1c0499d |
| S3 | eight sites listed; `\b` stated |
| S4 | residue listing across every type |
| S5 | App retry bounded by the clock |
| S6 | `--issue-secret` cut |
| S7 | history truth is the volume; test added |
| S8 | `plan` parse with fixtures; Unknown on a missing key |
| framing 1 | sources and this round's measurements; `engine: direct` |
| framing 2, 3 | App in the main bundle per target; grants by reference; `run_as` refusal recorded |
| framing 4 | `model_provider_services` per prefix |
| framing 5 | `lookup: service_principal` (measured) |
| framing 6 | `bundle run`; `bundle plan` |
| framing 7 | pipeline and job-task limits, busy-workspace wait |
| framing 8 | fresh clone, baseline, no launchd on `accept` |
| owner, champion | phase 9 and "The champion" |
