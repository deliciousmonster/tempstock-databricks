---
slug: bootstrap
target: weather-signal
task: reproduce_must_fix
round: 2
reproduced_against: review-design-r2.md candidates A and B, plan.md (round 2); source `ui` 610e551 (git archive into a scratch dir, deleted)
skeptic: fresh Reviewer; commands run before reading the review's reasoning
---

# bootstrap design review, round 2: reproduction

Measured on darwin on 2026-11-18, Databricks CLI v1.26.0, profile `weather-signal`. Databricks was read only (`apps get`, `pipelines list-pipelines`, SELECTs on `information_schema`, `bundle plan`); nothing was deployed or written there.

| Item | Verdict |
|---|---|
| A | reproduced (measured); the deploy failure is expected, not run |
| B | reproduced (measured); the count is 16, not 15 |

## A: reproduced

1. `databricks apps get dev-weather-signal-ui --profile weather-signal -o json` returns the App: id `3d1e2e09-7d55-4b77-a326-0c291784c3a0`, state RUNNING, `default_source_code_path` `.../.bundle/weather-signal-ui-app/dev/files`. It belongs to the old bundle.
2. State keys, read from `.worktrees/ui`:
   - `.databricks/bundle/dev/resources.json` (main bundle) has 27 keys, none `resources.apps.*` (dashboards, genie_spaces, jobs, pipeline, registered model, schemas, secret scope, volumes and their grants).
   - `app/.databricks/bundle/dev/resources.json` has one key, `resources.apps.ui_app`, `__id__` `dev-weather-signal-ui`.
   - The review's command path (`$HOME/Developer/databricks/weather-signal/.worktrees/ui/.databricks/...`) is correct as written.
3. Scratch clone: `git archive HEAD` of `ui` into a new directory, `app/databricks.yml` removed, a `resources/app.yml` added declaring `resources.apps.ui_app` under `targets.dev.resources` with `name: dev-weather-signal-ui`, `source_code_path: ../app`, the warehouse and `ui` volume resources (the plan's two). No local state was copied in. `databricks bundle plan -t dev` printed `create apps.ui_app` and `Plan: 1 to add, 0 to change, 0 to delete, 27 unchanged`. `-o json` gives `action: create` for `resources.apps.ui_app` and nothing else non-skip. The CLI pulled the 27 resources' state from the workspace, so the clone matches an operator's view of dev.
4. Control: `bundle plan -t dev` in `ui/app` (old bundle) gives `0 to add ... 1 unchanged`. The App is managed there today.

The plan reports `create` for a name that already exists and does not mention it. `grep -n -i "bind" plan.md` has no match, and phases 3 and 6 name no delete step (read). The deploy rejection of a duplicate name is expected from the API and was not run.

## B: reproduced

1. Pipeline id: `databricks pipelines list-pipelines` lists `0e6763d6-adb3-49ec-a92d-0973d5cd50c6  dev_weather-signal`.
2. The review's query, as written, counted on dev: `SELECT count(*) FROM workspace.information_schema.tables WHERE table_schema LIKE 'dev_%' AND table_name LIKE '__materialization_%'` returns 16. Escaping the underscores (`'\\_\\_materialization\\_%'`) also returns 16, so the unescaped wildcards add no false matches. The review's "15" is off by one; the claim stands.
3. Per schema: `dev_bronze` 1, `dev_gold` 3, `dev_silver` 12, `dev_ops` 0, all `MANAGED`. Each name is `__materialization_mat_0e6763d6_adb3_49ec_a92d_0973d5cd50c6_<table>_1`, the pipeline id with underscores.
4. The plan's baseline (plan.md, "The baseline") lists "every table, view and function in the four schemas", prefix stripped from schemas only, and pass line 1 requires the inventory equal "by key". A copy gets a new pipeline, so these 16 names cannot recur. Read from the plan; the copy was not built.

## Notes for the Engineer

- The review's header says `ui` e430a4d clean; `ui` HEAD is 610e551 (e430a4d is its parent).
- The control `bundle plan` ran in `.worktrees/ui/app`, which can refresh that folder's ignored `.databricks` state; `git status` there was clean after.
- Scratch dir `repro-r2-bootstrap-a7f3` was created in the session scratchpad and deleted.
