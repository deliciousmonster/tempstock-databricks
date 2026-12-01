# Workspace cleanup inventory, 2026-12-01

Read-only pass over the Free Edition workspace behind TempStock, profile `weather-signal`, CLI
calls only (no SQL, so the warehouse stayed STOPPED). Nothing was deleted, renamed, granted,
deployed or run. `<owner>` stands for the owner's user name.

"Measured" means a CLI answer in this pass; "read" means taken from the repo or the record.

## Counts

| Class | Rows | Objects behind them |
|---|---|---|
| KEEP | 27 | 5 jobs, 1 pipeline, 1 App, 1 dashboard, 1 Genie space, 2 experiments, 1 model (2 versions), 1 warehouse, 1 secret scope, 4 service principals, 5 dev schemas, 3 volumes, 37 tables/views, 9 functions, the Git folder, the dev bundle root, 2 live SP homes, platform folders |
| REMOVE | 8 | 3 empty bundle roots, 1 old UI bundle root, 4 stale wheel folders, 10 orphan SP home folders, 1 sample Genie space, 9 trashed dashboards |
| ASK | 3 | prod bundle root, the egress probe, the Git folder's stale checkout |

## Workspace folders

| Path | Measured | Class | Why |
|---|---|---|---|
| `/Users/<owner>/tempstock-databricks` | Git folder id 4378943080997590, branch `main`, head `e0ec39a` | KEEP | bootstrap's `gitfolder` phase (`deploy/gitfolder.py`); no destroy removes it |
| `/Users/<owner>/.bundle/weather-signal/dev` | `artifacts files resources state` | KEEP | the dev bundle root; every job and the pipeline load the wheel from `artifacts/2676b76d5490` |
| `.../dev/artifacts/5d5d82e927f1`, `f923e8bdf6ed`, `6e6718ca0c0e`, `manual` | each holds only `.internal/` | REMOVE | no job or pipeline names them (all 6 name `2676b76d5490`); operations.md: each code change leaves one old wheel folder. `manual` is a plain `bundle deploy`'s tag |
| `/Users/<owner>/.bundle/weather-signal/accept` | one empty `files/` | REMOVE | no `accept` target in `databricks.yml`; nothing recreates it |
| `/Users/<owner>/.bundle/weather-signal/scratch-t9_`, `scratch-zr2_` | one empty `files/` each, no `state/` | REMOVE | no `t9_`/`zr2_` schema, job, App or scope exists; listed already in `evidence/2026-11-19/clean-run*/after-destroy.txt` |
| `/Users/<owner>/.bundle/weather-signal-ui-app/prod` | one empty `files/` | REMOVE | an earlier bundle name; no file in `src/`, `resources/` or `databricks.yml` names it |
| `/Users/<owner>/.bundle/weather-signal/prod` | one empty `files/`, no `state/` | ASK | prod never deployed; any `-t prod` validate or deploy makes it again (journal 2026-11-20: the Lead removed these once and they came back; read, not measured) |
| `/Users/<owner>/weather-signal/probes/egress_probe.py` | one file, 2026-11-17 | ASK | no code uses it; `agents/knowledge/workspace-weather-signal.md:12` cites its path for the 2026-11-17 egress evidence |
| `/Users/<owner>/.assistant`, `.db_internal`, `.conversations` | system | KEEP | platform-managed |
| `/Users/4288ae66-...` (App SP `app-3zry5h`) | `.db_internal .conversations src/` with 20 deployment snapshots | KEEP | the dev App's principal; Apps manages `src/` |
| `/Users/1d4f74a4-...` (`weather-signal-agent`) | system dirs only | KEEP | live principal |
| `/Users/{5b739af8, e86f9ef2, 007b3745, 863aceed, dd13dc73, 752ed42d, 52bf5232, 3d1e2e09, bb92a97f, 8005c215}` | `.db_internal` and `.conversations`, both empty, in all 10 | REMOVE | no principal with these ids: SCIM reports 4 principals in total (runner, reader, agent, App), none matching |
| `/Shared/weather-signal-agent` | experiment 3493807221268317, 0 runs, traces present (newest today) | KEEP | `agent/tracing.py` EXPERIMENT |
| `/Shared/weather-signal-dev_train` | experiment 692931315693925, 7 runs, newest 2026-11-25 | KEEP | `jobs/train.py` |
| `/Repos/.internal` | platform | KEEP | platform-managed |
| `/Users/Groups` | empty | KEEP | platform-managed |

The 10 orphan folders are what a 12-folder count with only 4 principals implies (runner and
reader never had a home). They match the pattern of scratch proofs: each `tN-weather-signal-ui`
App brings a principal, `--destroy` deletes the App and its principal, and the home folder stays.
Expected, not measured: the next proof leaves one more.

## Unity Catalog (catalog `workspace`)

| Object | Measured | Class | Why |
|---|---|---|---|
| catalog `workspace` | no comment | KEEP | Free Edition's catalog; `var.catalog` default |
| `system`, `samples` | system catalogs | KEEP | platform |
| `default` schema | empty: 0 tables, 0 volumes, 0 functions | KEEP | auto-created; no leftovers in it |
| `information_schema` | system | KEEP | platform |
| `dev_raw`, `dev_daily`, `dev_signals`, `dev_app`, `dev_ops` | comments set; `medallion_tier` property on four | KEEP | `resources/catalog.yml` |
| volumes `dev_raw.raw`, `dev_raw.ledger`, `dev_signals.ui` | | KEEP | `catalog.yml`; raw and ledger are dev's `prevent_destroy` holds |
| 37 tables and views (raw 1, daily 13, signals 10, app 8, ops 5) | all updated in the last week but `fill_alerts` (2026-11-24) and `guard_incidents` (2026-11-24) | KEEP | every name is in `src/` (pipeline, `catalog/setup.py`, `serving/views.py`, guard, agent) |
| 9 functions (`fn_agent_inputs`, `fn_forecast_index`, `fn_prices`, 5 `fn_ui_*`, plus the model entry) | | KEEP | `catalog/setup.py` |
| model `dev_signals.stock_signal` | v1, v2; no `@champion` alias | KEEP | `catalog.yml`; the missing alias is known-issues.md:19 |

No scratch, `accept`, `tN_` or prod schema exists (measured).

## Jobs, pipeline, App, dashboards, Genie, SQL

| Object | Measured | Class | Owner |
|---|---|---|---|
| jobs `dev_weather-signal-{ingest,score,ui-snapshot,train}` | UNPAUSED, tag `project=weather-signal`, no description | KEEP | dev bundle |
| job `dev_weather-signal-backtest` | no schedule | KEEP | dev bundle |
| pipeline `dev_weather-signal` | RUNNING | KEEP | dev bundle |
| App `dev-weather-signal-ui` | ACTIVE, deployed today | KEEP | dev bundle |
| dashboard `TempStock` 01f1e840... | published, embedded credentials | KEEP | dev bundle |
| 9 trashed dashboards (6 `dev_weather-signal-2026-11-*` copies, `dev_weather-signal`, `review-ui-r2-dash`, `review_ui_dash_probe`) | TRASHED | REMOVE | in Trash; Databricks purges trash after 30 days (read, not measured), so emptying it only speeds that |
| Genie `dev_weather-signal` 01f1e85e... | | KEEP | bootstrap's genie phase (`deploy/genie.py`) |
| Genie `Bakehouse Sales Starter Space` 01f1e2aa... | Free Edition sample on `samples` data | REMOVE | nothing in the repo names it; `genie.found` matches only its own title, so destroy's residue check is unaffected |
| warehouse `Serverless Starter Warehouse` 5614ef5d... | 2X-Small, auto-stop 10 min, no tags | KEEP | the one warehouse; preflight picks it as the only row |
| queries, alerts, clusters | none | | |
| secret scope `weather-signal-dev` | ACL: owner MANAGE, runner READ | KEEP | dev bundle |
| principals `weather-signal-{runner,agent,reader}`, `app-3zry5h` | active | KEEP | bootstrap and the dev App |

## What comes back

- The stale wheel folders: each code change through bootstrap adds one; a plain `bundle deploy`
  writes `manual`. Removing them now does not touch the live jobs, which name `2676b76d5490`.
- `prod/files`: any `bundle validate` or `deploy -t prod`.
- `scratch-<prefix>/`: the next `proof`/scratch run creates its own root and `--destroy` removes
  it; the old `t9_` and `zr2_` roots are not needed by any later run.
- Orphan SP homes: one more per scratch run with an App, as above.
- Nothing recreates `accept`, `weather-signal-ui-app`, the Bakehouse space or the trashed dashboards.

## Presentation, ranked

Structural (changes code or a resource):

1. Two names for one product. The dashboard is `TempStock`; the App (`dev-weather-signal-ui`, its
   description "weather-signal, read-only..."), the Genie space (`dev_weather-signal`), the jobs,
   the pipeline, the experiments and the `project` tag all say weather-signal. Renaming the App
   or the jobs recreates them (an App name is its URL), so this is a decision, not a sweep.
2. Catalog documentation. 2 of 37 tables carry a comment (`raw_envelopes`, `prices_intraday`); no
   column of any table has one; no view in `dev_app` has one; `fn_agent_inputs`,
   `fn_forecast_index`, `fn_prices` have none; volumes `raw` and `ledger` have none; model versions
   have none. Comments belong in the pipeline definitions and `catalog/setup.py`, so a recreation
   keeps them.
3. Tiers are a schema property (`medallion_tier`), not Unity Catalog tags; `dev_ops` has neither.
   Tags on tables and schemas are not measured here (needs SQL on `information_schema`).
4. The model's comment says `@champion` is what `score` loads, and no `@champion` exists on dev
   (known issue). A reader browsing the model sees the contradiction.
5. Experiments live under `/Shared` by fixed path and outside the bundle; the train one carries the
   `dev_` prefix in a hyphenated name (`weather-signal-dev_train`).

Cosmetic (no code change):

6. Jobs have no description; the warehouse keeps its starter name and has no tags, so cost
   attribution by `project` stops at jobs and the pipeline.
7. The Git folder is at `e0ec39a`, which the local clone doesn't know; origin `main` is `42b654e`.
   The `gitfolder` phase's `repos update` would bring it to `main`.
8. The catalog `workspace` has no comment (Free Edition's own catalog).
