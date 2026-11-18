---
slug: bootstrap
target: weather-signal
task: framing_review
round: 1
reviewed: 2026-11-18
plan: products/bootstrap/plan.md, round 1 (39,711 bytes)
read_as: the platform's maintainers, from Databricks' own documentation for standing up a project with Declarative Automation Bundles and the Databricks CLI
goal: brief.md, "Mechanical recreation (owner, 2026-11-18)"
context: plan.md r1; review-design-r1.md; repository ~/Developer/databricks/weather-signal/.worktrees/ui at b709bf9 (databricks.yml, app/databricks.yml, resources/ui.yml, README "The UI"), read only; products/ui/plan.md line 24 (the Lead's run_as ruling). No UPSTREAM-PRACTICE.md and no context.md exist for this target or slug; the plan says "context_brief: none written".
docs: every page below read 2026-11-18; the date in brackets is the page's own "Last updated"
reviewer: maintainer proxy, Claude Opus 5.5. The plan's author is also Claude, so this is a same-family review. No second opinion ran: no key file under ~/.config/developercrew/.
measured_here: only `databricks bundle schema` from the local CLI v1.26.0, which reads nothing from a workspace. Nothing ran on Databricks.
---

# Framing review, round 1: weather-signal bootstrap

The plan builds in Python four things the bundle already does: the App's principal and its grants,
the Claude provider service, pipeline and job runs, and the check of whether a deploy is current.
The invariant holds and the plan should keep it: each phase asks the workspace, and Unknown never
creates or deletes anything. But the plan was written with no context brief, and its "Platform
calls" list names CLI verbs and REST paths rather than the bundle resource reference. That is how
it missed resources that landed in the CLI this year and that the repository's CLI (v1.26.0)
already carries. Moving them into the bundle removes the two-pass App deploy, the overrides file's
App entries, phase 9's REST call and the need to read IDs out of `bundle summary -o json`. It also
removes the root of design review M2, a second deploy wiping a grant `setup` made. What remains in
the CLI is what Databricks gives no declarative form for, and on Free Edition that list is short.

## What Databricks expects a project to be

A project is a bundle: "Declarative Automation Bundles (formerly known as Databricks Asset
Bundles)", defined in `databricks.yml` and resource files, which the CLI can "validate, deploy, and
run" [D1]. Since CLI 1.20.0 the only engine is the direct one: "In Databricks CLI version 1.20.0,
the Terraform deployment engine was removed" [D5]. That engine compares local configuration with
the last deployment's snapshot, resolves `${resources.*}` references "from the remote state" when
the local configuration lacks the field, and makes "Detailed diffs of changes using `bundle plan -o
json`" and "Replayable plans" [D5]. Several resources this plan needs exist only on that engine:
"Unity Catalog secrets", "Job runs", "MCP services", "Model provider services" [D5]. The repository
already deploys on it by default; `databricks.yml` sets no `bundle.engine` (read at `b709bf9`).

## Where the plan reinvents the platform

### The App, its principal and its grants (phase 5, the overrides file, `ui_app_dev`)

Databricks' own App guide puts the App and the schema it reads in one bundle and grants the App's
principal by reference: `principal: '${resources.apps.hello_world_app.service_principal_client_id}'`
under the schema's `grants`, "when the app is created on bundle deploy" [D4]. The direct engine
resolves such a reference from the App's remote state on the same deploy [D5]. The plan instead
deploys the App bundle, reads `service_principal_client_id` with `apps get`, rewrites the overrides
file and deploys the main bundle again. That sequence is the README's hand procedure written in
Python.

`lifecycle.started: true` deploys an App "in started mode", on the direct engine only [D2, lifecycle;
D5]. That can replace phase 5's `bundle run ui_app`. Whether `started` restarts an App that Free
Edition stopped after 24 hours on each deploy, and so spends the daily App limit, is unverified.

Two things in the repository stand in the way, and the plan should weigh both by name:

- The App is in its own bundle by the Lead's ruling of 2026-11-17, "Apps run as their own service
  principal; the App goes in a bundle or target with no run_as" (`products/ui/plan.md` line 24). The
  run-as page names one resource type that conflicts with `run_as`: "The run_as setting is not
  supported for model serving endpoints" [D10]. It names no conflict for Apps. Whether `bundle
  validate` refuses an App under a target `run_as` is unverified; one `validate` on `prod` answers it,
  and only `prod` sets `run_as`.
- `app/databricks.yml` declares each `v_ui_*` view as a `uc_securable` App resource, and `setup`
  creates those views after the first deploy (`src/weather_signal/ui/views.py`). A single bundle
  holding the App would then name views that do not exist yet on a fresh workspace. Whether the
  Apps API refuses a missing securable is unverified. If it does, the alternatives are a schema-level
  `SELECT` grant for the App in the bundle instead of per-view resources, or keeping the App deploy
  after `setup` while still taking the principal by reference within one bundle.

Each grant on a bundle-managed securable then lives in the bundle, the agent principal's included.
That closes M2 by construction: nothing outside the bundle grants on a schema the bundle replaces.

### The provider service (phase 9)

`model_provider_services` is a bundle resource since CLI 1.17.0. Its `anthropic` block takes
"Exactly one of direct or relayed", and the service carries `grants` [D2, model_provider_service].
Phase 9's `POST /api/2.1/unity-catalog/model-provider-services` is that resource. On `dev` the
existing `workspace.default.weather_signal_agent` is adopted with `bundle deployment bind`, which
"is supported for all Declarative Automation Bundles resource types" and "does not recreate data"
[D6]. Where the service lives is the Lead's decision. Under a `tN_` schema it goes with `--destroy`,
and a scratch iteration then tests the create branch the plan reserves for the second workspace.
`mcp_services` exists the same way [D2]; the plan creates none, so it applies only if a managed MCP
service becomes part of the project.

### Pipeline and job runs (phases 3 and 8)

`databricks bundle run` takes a job, pipeline or App by its resource key. Its option `--no-wait`,
"Don't wait for the run to complete", means it waits by default [D6]. Phase 3's `pipelines
start-update` with a 30 s poll and phase 8's `jobs run-now --timeout 40m` on IDs from the summary are
`bundle run weather_signal` and `bundle run <job>` under a subprocess timeout. Running by key also
removes the plan's dependence on the shape of `bundle summary -o json`, which the plan itself calls
undocumented. The `job_run` resource "triggers a run of an existing job as part of bundle deployment"
[D2]. It doesn't fit a refresh that must not run twice in an hour, and the plan should list it as
rejected for that reason.

### Is the deploy current (phase 2)

Design review M5 found phase 2's done-check contradicting its "a rerun redeploys". The platform's
answer is `bundle plan`, which "displays the actions which will be performed on resources ...
without making any changes" [D6], with per-field reasons under `-o json` [D5]. Done is a plan with no
actions; run is `bundle deploy`, or `deploy --plan` on the plan just read [D6]. The JSON's field
names are unverified and belong in `test_bundle_vars_live.py`.

### Principals: the CLI creates them, the bundle looks them up

No bundle resource creates a service principal. The resource page lists 41 types and none of them
is one [D2], and the local CLI's `bundle schema` agrees (measured, v1.26.0). Creating them stays in
the CLI, as the plan has it. Free Edition offers "No access to the account console or account-level
APIs" [D11], and a workspace admin "can add service principals ... using ... the workspace admin
settings page" [D12]. The resolution after that is the bundle's: a variable with `lookup:
service_principal: weather-signal-runner` gets the ID, and "An error occurs if an object with the
specified name does not exist, or if there is more than one" [D3]. Those are the plan's own failure
rows for a principal. The plan rejected `lookup:` because it "need[s] a name fixed in YAML". That
holds for the warehouse, whose name on another account is unknown. It doesn't hold for the
principals, whose names are the project's own. With `lookup:`, `runner` and the agent need no
`--var` and no overrides entry.

### Where the plan's choice is the platform's

- **Secret values.** `secret_scope` creates the scope and its ACL, not its values [D2]. The UC
  `secret` resource takes `value: ${var.my_secret_value}` [D2], but the direct engine "records local
  configuration in its state file" [D5], so the key would sit in deployment state. The job reads a
  scope, not a UC secret. `put-secret` over stdin is right; the plan should say why in Alternatives.
- **The warehouse.** `sql_warehouse` is a resource [D2], but Free Edition allows "One SQL warehouse,
  limited to a 2X-Small cluster size" [D11]. Creating one fails, and binding the starter warehouse
  would put it under `bundle destroy` of a scratch target. A lookup by count in Python is right.
- **Terraform.** The provider's `databricks_service_principal` "can be used with an account or
  workspace-level provider", with `workspace_access` and `databricks_sql_access` for workspace-level
  principals [T1]. With the provider service in the bundle, Terraform would own two objects, and the
  bundle no longer runs on it [D5]. Rejected, as the plan has it, now with that reason.
- **`--profile`.** Databricks "recommends that you use the host mapping" and says "you must use the
  --profile option on bundle commands" when several profiles match a host [D8]. Dropping
  `workspace.profile` from the targets and passing `--profile` agrees with that.
- **Hooks.** The reference documents `experimental.scripts` only as "The commands to run" [D7]; its
  hook names appear nowhere in the docs. Nothing should rest on them, and the plan doesn't.
- **Bundle scripts.** A `scripts:` entry runs under `bundle run` "using the same authentication
  context configured in the bundle" [D6], and its `env` may reference `${var.*}` (local schema,
  measured). Exposing `backfill` and `history` as scripts would let the target supply the prefix and
  profile from one place. The loops, their exit codes and their quota waits still belong in Python,
  which scripts don't replace. Optional.
- **Destroy.** `bundle destroy` "permanently deletes a bundle's previously-deployed jobs, pipelines,
  and artifacts" [D6]. The pipeline's `cascade_on_destroy` decides whether its datasets go too, and
  "When unset, the server default applies" [D2]. The plan's extra `DROP SCHEMA ... CASCADE` is the
  only destructive act outside the bundle. Keep it only for residue a scratch destroy is measured to
  leave, and set `cascade_on_destroy` explicitly rather than rely on the default.

## Free Edition limits the plan doesn't carry

Design review M4 already has the 24 hour App stop. Two more lines of the same page bear on running a
scratch copy beside dev: "Lakeflow pipelines: One active pipeline per pipeline type" and "Jobs: Max
of 5 concurrent job tasks per account" [D11]. A scratch pipeline update while dev's runs, or a
scratch refresh beside dev's jobs, may be refused or queued. The plan's App cap and quota notes
should say so, and the iteration procedure should hold dev's runs during a scratch refresh. Whether
"active" means running or existing is unverified.

## The line between the bundle and the CLI

The bundle owns every workspace object it has a resource for, and every reference between them:
schemas, volumes, the pipeline, the jobs, the dashboard, the Genie space, the secret scope, the App
with its grants by `${resources.apps.ui_app.service_principal_client_id}`, the provider service, and
each grant on those securables, principals included by `lookup:`. The bundle also decides whether a
deploy is current (`bundle plan`) and starts things (`bundle run`, `lifecycle.started`).

`weather-signal bootstrap` owns what has no declarative form, and on Free Edition that is:

- owner preflight;
- creating the two principals and their entitlements;
- the scope's secret value over stdin;
- the warehouse by count;
- `setup`'s reconcile of tables, views and functions, minus any grant on a bundle-managed securable;
- the backfill and history loops under the quota ledger;
- the launchd agent;
- verify and the comparison;
- the prefix guard around `bundle destroy`.

Each phase still asks the workspace, now often by asking the bundle.

## Is the second workspace the right proof?

A second Free Edition account is the only way to get a second workspace: "One workspace and one
metastore per account" [D11]. It is the right final proof of principal creation and of O1, O2, O5 and
O6 on a fresh account. It proves less of "mechanical" than the plan claims, for three reasons.

- **It runs from the folder already in use, not from a clean copy.** Recreation from the folder
  means a fresh `git clone` of `main` into an empty directory: no `.databricks/` (this checkout holds
  `.databricks/bundle/dev` and `prod`), no Connect venv, and only the commands in `install.md`, run by
  a script that fails on any prompt. A bundle's identity "is comprised of the bundle name, the bundle
  target, and the workspace" [D6], so the second workspace's `dev` is a separate deployment. Whether
  this checkout's local `dev` cache confuses it is unverified; a fresh clone takes the question away.
- **It has no pass criterion.** With no `dev_` to compare against, the plan's final check is
  "non-empty". Design review M8's recorded baseline is what makes it a proof. M8 also found that
  `--target dev` there repoints this Mac's launchd agent.
- **Most of its value is reachable earlier.** With the App, its grants and the provider service per
  prefix in the bundle, a `tN_` iteration exercises every create branch except the principals and
  the owner steps. The second account then tests only what one account cannot, which is what the
  owner's "Prefixes now, 2nd later" ruling asked for.

## Parity items a plan can meet

| Item | State | Source |
|---|---|---|
| 1. context names the notes that guard the invariant | not met: no `context.md`; the platform's resource reference was never read into the plan | plan front matter |
| 2. invariant stated, a test enforces it | met in shape; `test_unknown_stops.py` | plan "Tests" |
| 3. Unknown authorizes no destructive act | met, with design review M6 and M7 open | review-design-r1 |
| 4. upstream's primitive reused or why not | not met for the App grant reference, `lifecycle.started`, `model_provider_services`, `bundle run`, `bundle plan` and `lookup: service_principal`; met for secret values, the warehouse and Terraform once reasons are added | D2 to D6 above |
| 5. test layers fit | partly: `test_bundle_vars_live.py` must also pin `bundle plan -o json` and the App reference resolving on deploy | above |
| 7. design note | present; it should name the bundle as the owner of every declared object | plan "Design note" |
| 8. alternatives and limits written | partly: the bundle resources above and the Free Edition pipeline and job limits are missing | D2, D11 |

## What to change

1. Write the context brief the plan skipped: the bundle resource reference [D2] and the direct engine
   page [D5] against each "Platform calls" entry, at the CLI version preflight will require (1.17.0
   at least, for `model_provider_services`). Set `bundle.engine: direct` explicitly.
2. Move the App's grants to `${resources.apps.ui_app.service_principal_client_id}` and drop the
   App entries from the overrides file and the second main deploy. Before that, answer two
   unverified questions with one `bundle validate` each: an App under `prod`'s `run_as`, and an App
   whose `uc_securable` names a view that doesn't exist. If the App must stay in its own bundle, the
   plan says which one blocked it.
3. Move every grant on a bundle-managed securable, the agent's included, into the bundle; `setup`
   grants only on objects it creates.
4. Make the provider service a `model_provider_services` resource; bind dev's existing one.
5. Resolve the runner and agent by `lookup: service_principal`; keep their creation in the CLI.
6. Run the pipeline and jobs with `bundle run <key>`; make phase 2's done an empty `bundle plan`.
7. Add the Free Edition pipeline and job-task limits to the iteration procedure.
8. Run the final acceptance from a fresh clone against a recorded baseline, with the launchd install
   skipped or relabelled on a second profile.

## Sources

- [D1] What are Declarative Automation Bundles, https://docs.databricks.com/aws/en/dev-tools/bundles/ (read 2026-11-18)
- [D2] Bundle resources, https://docs.databricks.com/aws/en/dev-tools/bundles/resources (read 2026-11-18; updated Nov 17, 2026): app, job_run, model_provider_service, mcp_service, secret, secret_scope, sql_warehouse, pipeline `cascade_on_destroy`, lifecycle
- [D3] Substitutions and variables, https://docs.databricks.com/aws/en/dev-tools/bundles/variables (read 2026-11-18; updated Sep 14, 2026): "Retrieve an object's ID value", variable-overrides.json
- [D4] Manage Databricks apps using bundles, https://docs.databricks.com/aws/en/dev-tools/bundles/apps-tutorial (read 2026-11-18; updated Sep 11, 2026): "Modify bundle to use a service principal"
- [D5] Migrate to the direct deployment engine, https://docs.databricks.com/aws/en/dev-tools/bundles/direct (read 2026-11-18; updated Nov 16, 2026)
- [D6] bundle command group, https://docs.databricks.com/aws/en/dev-tools/cli/bundle-commands (read 2026-11-18; updated Nov 4, 2026): deployment bind, destroy, plan, run, "Execute scripts"
- [D7] Configuration reference, https://docs.databricks.com/aws/en/dev-tools/bundles/reference (read 2026-11-18; updated Nov 5, 2026): experimental, scripts, presets
- [D8] Bundle configuration, https://docs.databricks.com/aws/en/dev-tools/bundles/settings (read 2026-11-18; updated Sep 11, 2026)
- [D10] Specify a run identity, https://docs.databricks.com/aws/en/dev-tools/bundles/run-as (read 2026-11-18; updated Oct 7, 2026)
- [D11] Free Edition limitations, https://docs.databricks.com/aws/en/getting-started/free-edition-limitations (read 2026-11-18; updated Nov 16, 2026)
- [D12] Manage service principals, https://docs.databricks.com/aws/en/admin/users-groups/manage-service-principals (read 2026-11-18; updated Nov 5, 2026)
- [T1] Terraform provider, `databricks_service_principal`, https://github.com/databricks/terraform-provider-databricks/blob/main/docs/resources/service_principal.md (read 2026-11-18, main)
- Local: `databricks bundle schema`, CLI v1.26.0, offline: `config.Resources` keys (no service principal type; `model_provider_services`, `secrets`, `job_runs` present), `config.Script.env`, `config.Experimental.scripts` "The commands to run".

No `check.json` exists in the folder, so `designVerdict` was not set.

Verdict: better-alternative
