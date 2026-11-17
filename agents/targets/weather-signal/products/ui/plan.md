---
slug: ui
target: weather-signal
task: design
track: products
round: 1
written: 2026-11-17
status: design, no code
repository: ~/Developer/databricks/weather-signal (branch `ui`, worktree off `foundation`)
modules:
  - src/weather_signal/ui/ (views, snapshot builder, export; in the wheel)
  - app/ (the Databricks App: FastAPI and a static front end; its own requirements.txt)
  - resources/ui.yml, dashboards/weather_signal.lvdash.json, genie/space.json
python: "3.12 for the wheel (foundation pin); the App's runtime Python is expected 3.11 or later, not measured, so app/ targets >=3.11"
inputs:
  - targets/weather-signal/PLAN.md ("Architecture", "API and UI", stage 7, "Cost")
  - state/decisions.md, 2026-11-17: "Outlook: 7 days"; "UI and history: yes, start the UI design"; "Model: Haiku 5.5 hourly, Sonnet on demand"
  - weather-signal-foundation at the worktree head read 2026-11-17: setup_ddl.py, setup.py, config.py, resources/*.yml, docs/design.md
  - targets/weather-signal/products/agent/plan.md round 6 ("Run logging: gold.agent_runs", "MLflow tracing and evaluation")
  - evidence/2026-11-17/ui-design/ (this round's probes)
context_brief: none written for this slug; the Databricks APIs it calls are listed in "Platform APIs called"
layers:
  - name: unit
    path: "tests/unit/ui/test_*.py"
  - name: spark
    path: "tests/spark/test_ui_views.py"
  - name: app
    path: "tests/app/test_*.py"
  - name: contract
    path: "tests/contract/test_snapshot_contract.py"
  - name: integration
    path: "tests/integration/ui/test_*.py"
tests:
  - {name: tests/unit/ui/test_queries_allowlist.py, ci: [linux]}
  - {name: tests/unit/ui/test_integrity.py, ci: [linux]}
  - {name: tests/unit/ui/test_snapshot_builder.py, ci: [linux]}
  - {name: tests/unit/ui/test_trace_link.py, ci: [linux]}
  - {name: tests/unit/ui/test_export.py, ci: [linux]}
  - {name: tests/unit/ui/test_dashboard_file.py, ci: [linux]}
  - {name: tests/spark/test_ui_views.py, ci: [linux]}
  - {name: tests/app/test_routes_read_only.py, ci: [linux]}
  - {name: tests/app/test_source_policy.py, ci: [linux]}
  - {name: tests/app/test_payload_integrity.py, ci: [linux]}
  - {name: tests/contract/test_snapshot_contract.py, ci: [linux]}
  - {name: tests/integration/ui/test_ui_views_dev.py, ci: [macos-local]}
  - {name: tests/integration/ui/test_app_grants.py, ci: [macos-local]}
  - {name: tests/integration/ui/test_dashboard_datasets.py, ci: [macos-local]}
  - {name: tests/integration/ui/test_snapshot_job.py, ci: [macos-local]}
  - {name: tests/integration/ui/test_app_serves_dev.py, ci: [macos-local]}
  - {name: tests/integration/test_bundle_validate.py, ci: [macos-local]}
---

# weather-signal ui: the read-only API, App, dashboard and fallback, round 1

Five views in `gold`, `v_ui_calls`, `v_ui_outlook`, `v_ui_status`, `v_ui_index` and
`v_ui_agent_runs`, are the only thing any surface reads. They join each call to its signal, its
agent rationale and trace, the audit view and the guard's hold state, so the integrity of a call
travels with it into every page. Four surfaces sit on them. An AI/BI dashboard is the showcase. A
Genie space answers questions in words. One Databricks App serves a GET-only JSON API and three
detail views: the seven-day outlook, the history of calls and the evidence behind one call. An
hourly job writes the same payloads to one JSON file in a volume, and that file is how the App
answers without the SQL warehouse and how the static fallback works with no workspace at all.

The warehouse decides the shape. It started in 16 s and 17 s today (measured below), and it has also sat in
`STARTING` for 12 minutes, 300 s and twice for 20 to 40 minutes on this workspace (foundation plan,
measured by the reviewers and the Lead). The dashboard and Genie need it; the App's main pages do
not.

## The invariants

**U1. No surface writes.** The App's identity holds `SELECT` on the five views, `READ VOLUME` on
`gold.ui` and `CAN USE` on the warehouse, and nothing else; the API has no route but `GET`; every
statement it sends is one of a fixed set of `SELECT`s over `v_ui_*` with bound parameters.

| Part | Mechanism | What it does not stop |
|---|---|---|
| the identity cannot write | Unity Catalog grants: the App's service principal gets `SELECT` on each view as an App resource (`uc_securable`, type `TABLE`, permission `SELECT`; accepted by `bundle validate`, measured), and no grant on any base table | an admin granting it more; `test_app_grants.py` reads the grants and fails on any extra |
| the API cannot be asked to write | FastAPI routes are `GET` only; any other method is 405 | nothing beyond the App |
| a request cannot become arbitrary SQL | `ui.queries.SQL` is a dict of constant strings; request values go in as named parameters of the Statement Execution API; a unit test parses each string and refuses anything but one `SELECT` over `v_ui_*` | a bug in a constant string, which the same test reads |

**U2. A call is never shown without its integrity state.** Every row any surface shows carries
`audit_problem` (from `gold.v_recommendation_audit`) and every payload carries the guard's state
(from `gold.v_guard_hold`). The App renders three states and only three: `verified` (no audit
problem, guard not holding and `post_verified_as_of` at or after the call's `as_of`), `held` or
`flagged` (a guard incident open, or an audit problem, named), and `unknown` (any input missing or
unreadable). Unknown never renders as verified. On `dev` today the guard view returns
`open_incident = false` with `post_verified_as_of` null (measured, `sql-reads.log`), so every call
there renders `unknown`, not `verified`; that is the rule working, not a defect.

**U3. A call is shown as it was made.** History is the rows as written at their `as_of`, never
restated with later data. The outlook is the latest `as_of`'s seven rows (`horizon_days` 0 to 6,
the owner's seven days) and is labelled with that `as_of` and its age. A row that has a signal and
no agent recommendation is labelled `signal only`; it is the model's call, not the agent's, and
it has no rationale. Where the audit view finds two copies of a key, both are shown, flagged; the
UI never picks one.

## What was measured (2026-11-17, profile `weather-signal`)

Evidence in `evidence/2026-11-17/ui-design/`. Every object created is named in "Cleanup".

| Probe | Result | File |
|---|---|---|
| Warehouse `5614ef5d495acf76` (2X-Small, Pro, serverless, auto-stop 10 min) start from `STOPPED` | `RUNNING` after 16 s | `warehouse-start-1.log` |
| Second cold start, after the 10-minute auto-stop | `RUNNING` after 17 s | `warehouse-start-2.log` |
| Reads on a warm warehouse via Statement Execution API | first statement 10.4 s wall, next seven 1.9 to 3.3 s | `sql-reads.log` |
| `dev_gold` contents | `signal` 14 rows (`as_of` 2014-02-03 to 2014-03-19), `recommendations` 2, `agent_runs` 0, `temp_index_daily` 0, `forecast_index` 28 (2026-11-16 to 22), `dev_silver.prices_daily` 100; audit view 1 row; guard view `false`, null, 2 | `sql-reads.log` |
| Lakeview dashboard create via API, then publish with `embed_credentials` | create 0.7 s, publish 0.7 s; trash leaves `get` `TRASHED` while `list` still showed it `ACTIVE` minutes later | `dashboard-probe.log` |
| Genie: availability, create a space over two `dev_gold` tables, one question | a sample space exists; create 2.0 s; "How many recommendations are there per action?" answered `COMPLETED` in 20.5 s with correct SQL and "2 ... hold"; trashed | `genie-probe.log` |
| App create (compute to `ACTIVE`) | 127 s; service principal `app-... review-ui-probe` made with it; default user scopes `iam.access-control:read`, `iam.current-user:read` | `app-probe.log` |
| App deploy from a workspace folder; redeploy | 13 s; 9 s | `app-probe.log` |
| App request with the owner's OAuth token | 200; `current_user()` in SQL is the App's principal; `x-forwarded-email` is the owner; a forwarded user token is present; first SQL 4.1 s, then 0.3 s | `app-probe.log` |
| App request with no token | 401 | `app-probe.log` |
| App principal reading `dev_gold.recommendations` with no grant | refused: `INSUFFICIENT_PERMISSIONS`, no `USE SCHEMA` | `app-probe.log` |
| App stop; start | stop 41 s; start 135 s to compute `ACTIVE`; the first request right after got 502 from the Apps proxy, and a poll started a few seconds later got 200 at its first try (22:00:57); the last deployment was redeployed without a deploy call | `app-probe.log` |
| `bundle validate` with a dashboard (`file_path`, `dataset_schema`), a Genie space and an App with `sql_warehouse` and `uc_securable` resources | `Validation OK!`; resource keys share one namespace across types (the first try, three resources keyed `review_ui`, failed) | `bundle-validate-1.log`, `bundle-validate-2.log` |

Read, not measured: Free Edition stops an App 24 h after it starts and allows three Apps (PLAN.md,
"Cost", from Databricks' Free Edition page read 2026-11-17). Whether an App `uc_securable` of type
`TABLE` accepts a view, and whether it also grants `USE CATALOG` and `USE SCHEMA`, is validated in
the bundle's schema but not deployed; the build's first `dev` deploy measures it and, failing,
`setup.grants` makes the grants (see "Grants").

## Dependencies

- Foundation, as built: `gold.signal`, `gold.recommendations`, `gold.agent_runs` (foundation
  columns: `run_id`, `as_of`, `started_at`, `finished_at`, `route`, `outcome`, `detail`),
  `gold.v_guard_hold`, `gold.v_recommendation_audit`, `gold.temp_index_daily`, `gold.normals`
  (`day_of_year`, `normal_c`), `gold.forecast_index`, `silver.prices_daily`.
- Agent round 6 widens `agent_runs` (outcome, route and fallback columns) and adds `llm_route` to
  recommendations (its change 12). `v_ui_agent_runs` selects only the foundation's columns until the
  agent lands; widening it is one view change whose column list `test_ui_views_dev.py` pins. The
  branch is cut from `foundation` and rebased onto `agent` when that merges.
- The agent's experiment `/Shared/weather-signal-agent` and its `trace_id` per row. The trace link
  needs the experiment id; see "Trace links".
- History: the parallel history load scores `gold.signal` back in time; `gold.recommendations` only
  exists from the agent's first live hour. So most of the history the UI shows is `signal only`, and
  it says so (U3).

## The views (`src/weather_signal/ui/views.py`)

Created by `setup` after the foundation's views (`setup.run` gains one call), owned by the owner,
`CREATE OR REPLACE VIEW`. A new module, taking `Names` as its argument and returning SQL strings, as
`views_and_functions` does, so `tests/spark/test_ui_views.py` builds them over fixtures.

```sql
-- v_ui_calls: one row per (as_of, target_date, copy), signal and agent side by side
CREATE OR REPLACE VIEW {gold}.v_ui_calls AS
WITH audit AS (
  SELECT as_of, target_date, max(problem) AS problem, max(copies) AS copies
  FROM {gold}.v_recommendation_audit GROUP BY as_of, target_date)
SELECT coalesce(s.as_of, r.as_of) AS as_of,
       coalesce(s.target_date, r.target_date) AS target_date,
       coalesce(s.horizon_days, r.horizon_days) AS horizon_days,
       s.action AS signal_action, s.score, s.confidence AS signal_confidence, s.reasons,
       s.model_name, s.model_version, s.inputs_max_known_at,
       CAST(get_json_object(s.features, '$.forecast_anomaly_c') AS DOUBLE) AS forecast_anomaly_c,
       CAST(get_json_object(s.features, '$.forecast_known_at') AS TIMESTAMP) AS forecast_known_at,
       CAST(get_json_object(s.features, '$.last_close') AS DOUBLE) AS last_close,
       CAST(get_json_object(s.features, '$.cdw_ret_5d') AS DOUBLE) AS ret_5d,
       r.action AS agent_action, r.downgrade_reason, r.rationale, r.trace_id,
       r.llm_model_id, r.agent_version, r.written_at,
       CASE WHEN r.as_of IS NULL THEN 'signal_only' ELSE 'agent' END AS source,
       coalesce(r.action, s.action) AS shown_action,
       CASE WHEN a.copies > 1 THEN 'duplicate' ELSE a.problem END AS audit_problem
FROM {gold}.signal s
FULL OUTER JOIN {gold}.recommendations r ON r.as_of = s.as_of AND r.target_date = s.target_date
LEFT JOIN audit a ON a.as_of = coalesce(s.as_of, r.as_of) AND a.target_date = coalesce(s.target_date, r.target_date)

-- v_ui_outlook: the latest as_of's rows
CREATE OR REPLACE VIEW {gold}.v_ui_outlook AS
SELECT c.*, (unix_timestamp(current_timestamp()) - unix_timestamp(c.as_of)) / 3600.0 AS hours_old
FROM {gold}.v_ui_calls c WHERE c.as_of = (SELECT max(as_of) FROM {gold}.signal)

-- v_ui_status: one row for the banner on every page
CREATE OR REPLACE VIEW {gold}.v_ui_status AS
SELECT (SELECT max(as_of) FROM {gold}.signal) AS latest_signal_as_of,
       (SELECT max(as_of) FROM {gold}.recommendations) AS latest_agent_as_of,
       g.open_incident, g.post_verified_as_of, g.tables AS guarded_tables,
       (SELECT count(*) FROM {gold}.v_recommendation_audit) AS audit_problems,
       (SELECT max_by(outcome, started_at) FROM {gold}.agent_runs) AS last_run_outcome,
       (SELECT max_by(route, started_at) FROM {gold}.agent_runs) AS last_run_route,
       (SELECT max(finished_at) FROM {gold}.agent_runs) AS last_run_finished_at,
       current_timestamp() AS read_at
FROM {gold}.v_guard_hold g

-- v_ui_index: observed index against normal, and CDW's close, per day
CREATE OR REPLACE VIEW {gold}.v_ui_index AS
SELECT t.date, t.index_c, n.normal_c, t.index_c - n.normal_c AS anomaly_c, t.n_metros, p.close AS cdw_close, p.ret AS cdw_ret
FROM {gold}.temp_index_daily t
LEFT JOIN {gold}.normals n ON n.day_of_year = dayofyear(t.date)
LEFT JOIN {silver}.prices_daily p ON p.ticker = 'CDW' AND p.trade_date = t.date

-- v_ui_agent_runs: the run log, foundation columns until the agent widens it
CREATE OR REPLACE VIEW {gold}.v_ui_agent_runs AS
SELECT run_id, as_of, started_at, finished_at, route, outcome, detail,
       (unix_timestamp(finished_at) - unix_timestamp(started_at)) AS duration_s
FROM {gold}.agent_runs
```

The forecast side of the index (how the seven-day forecast anomaly compares with what was later
observed) is already on each call as `forecast_anomaly_c`, which is what the call saw. The view does
not join `forecast_index` by `known_at` again: the call row is the record of what was knowable (U3,
and the foundation's invariant), and a second join could disagree with it.

Why views and not queries in each surface: the guard and audit joins live in one place, so the
dashboard, Genie, the App and the snapshot cannot drift on what "flagged" means (DRY across four
surfaces), and the App's grants are one list of five objects.

## The API contract

Served by the App at `https://<app-url>/api/...`. Read-only (U1). JSON. Every response has this
envelope:

```json
{"data": ..., "source": "snapshot" | "live", "snapshot_as_of": "2026-11-18T14:30:00Z",
 "status": {"latest_signal_as_of": ..., "latest_agent_as_of": ..., "guard": "verified|held|unknown",
            "audit_problems": 0, "stale": false},
 "notice": "Personal demo. Not investment advice. Weather data by Open-Meteo.com (CC BY 4.0)."}
```

| Route | Source | Returns |
|---|---|---|
| `GET /api/status` | snapshot | `v_ui_status`, plus snapshot age and the App's version |
| `GET /api/outlook` | snapshot | the latest `as_of`'s seven calls, each with integrity state and trace link |
| `GET /api/calls?from=&to=&horizon=0` | snapshot when the range is inside it (the last 400 days), else live | per `target_date`, the last call made at that horizon: the history chart's markers |
| `GET /api/calls/{target_date}/evolution` | snapshot for the outlook's dates and the last 30 days, else live | every `as_of` for that date, horizon 6 down to 0: how the call firmed |
| `GET /api/calls/{as_of}/{target_date}` | snapshot for the last 30 days, else live | one call with its evidence: signal, score, reasons, forecast anomaly and when it was known, last close, 5-day return, agent action, downgrade reason, rationale, model ids, trace link, integrity state; all copies if the audit says `duplicate` |
| `GET /api/index?from=&to=` | snapshot (400 days), else live | observed index, normal, anomaly and CDW close per day |
| `GET /api/runs?limit=48` | snapshot | the last agent runs |
| `GET /healthz` | none | 200 while the process serves; no data |

Parameters are validated by pydantic before any query: dates as `date`, `as_of` as an aware
timestamp on the `:30` grid, `horizon` in 0 to 6, `limit` 1 to 500, ranges at most 400 days.

**Who it runs as.** The App's own service principal, which Databricks creates with the App (measured:
`current_user()` returned its client id). Not the viewer: on-behalf-of-user would need every viewer
to hold `SELECT` on the views and the App to request the `sql` scope, and on Free Edition the only
viewer is the owner. The viewer's identity is still recorded: the App logs `x-forwarded-email` and the
route for each request (measured present), so an access log names who looked at what. The forwarded
user token is never read or logged.

**Auth.** Databricks Apps' own OAuth front door: no token, 401 (measured); a workspace user with
`CAN_USE` on the App gets through. The App adds no auth of its own and serves nothing on a request
without `x-forwarded-email` except `/healthz`, which keeps a local run from looking authenticated. In
local development, `WS_UI_LOCAL=1` serves from a snapshot file only, with no workspace client.

**Platform APIs called** (databricks-sdk, the version pinned in `app/requirements.txt`):
`WorkspaceClient().statement_execution.execute_statement(warehouse_id, statement, parameters,
wait_timeout="15s", on_wait_timeout=CANCEL)`; `files.download(path)` for the snapshot; nothing
else. The SQL connector the probe used is not needed: the Statement Execution API has the bound and
the cancel built in.

## The snapshot: the App without the warehouse

A third job in the bundle, `ui-snapshot`, one wheel task, `weather-signal-ui-snapshot`, on serverless
environment 4 as the runner, at minute 2 (`0 2 * * * ?` UTC): after the agent's deadline (it starts
at :40 and its `faulthandler` bound is 1260 s, so it has ended by :01, agent plan "Failure
semantics" A4) and before the ingest at :05. Paused in `dev` like every schedule. It reads the five
views with Spark SQL (jobs compute, no warehouse), builds the payloads the App serves from the
snapshot, and writes them as one file, `/Volumes/<catalog>/<prefix>gold/ui/snapshot.json`:
`{"schema": 1, "snapshot_as_of", "built_at", "sha256" of the payload, "payload": {...}}`.

- One file, one PUT. A reader sees the whole old file or the whole new one, expected from the object
  store's single-object semantics and not measured; several files would let a reader mix two
  hours. The payload is bounded: 400 days of history at horizons 0 and 6, evidence for 30 days, the
  outlook with its evolutions, 48 runs; estimated under 2 MB, measured at build.
- The builder (`weather_signal.ui.snapshot.build(rows) -> dict`) is pure: it takes the rows as an
  argument, so `test_snapshot_builder.py` runs it on fixtures without Spark.
- Cost against Free Edition's fair-usage quota: one short serverless task an hour. The foundation's
  jobs already log runtime per run; this one does too.

**The App's source policy.** Snapshot-backed routes read the file through the Files API as the App's
principal (`READ VOLUME`, an App resource), cache it in memory by its `last-modified`, and check
`sha256` and `schema` before use. Live routes go to the warehouse with a 15 s bound and cancel on
timeout. The App never starts the warehouse on purpose; a live query on a stopped warehouse does
start it (auto-start), so a live miss during a stall costs the 15 s bound and a 503, then the
warehouse is warm for the next try.

**The static fallback.** `weather-signal ui-export --out <dir>` (on the Mac, owner's profile)
downloads `snapshot.json`, checks it, and writes `<dir>/index.html`, the App's static files and
`<dir>/snapshot.js` (`window.WS_SNAPSHOT = {...}`), loaded by a script tag so it opens from `file://`
(a `fetch` of a local JSON file is blocked from `file://`). The front end's data layer is one
function, `load(route)`, that calls `/api/...` in the App and reads `window.WS_SNAPSHOT` in the
export. Same code, same views, same integrity badges, plus a fixed banner: "Static snapshot taken
<snapshot_as_of>; live drill-down unavailable." The export lands in `presentation/snapshot/` in the
repository. Hosting it anywhere public is an outbound act the owner names.

## The App: stack and deployment

- **Server:** FastAPI on uvicorn, one module per concern in `app/ws_ui/`: `main.py` (routes),
  `queries.py` (the SQL constants), `source.py` (snapshot or live, with the bounds), `integrity.py`
  (the three states, pure), `models.py` (pydantic response models), `links.py` (trace URLs).
  `app.yaml` runs `uvicorn ws_ui.main:app`; `requirements.txt` pins `fastapi`, `uvicorn`,
  `databricks-sdk`, `pydantic`.
- **Front end:** `app/static/`: `index.html`, `app.js` (ES modules, no build step), `style.css` and a
  vendored `uPlot` (MIT, about 50 KB) for the two time series. Three views: Outlook (seven cards,
  each with the action, the signal's action when the agent held, confidence, forecast anomaly,
  integrity badge, and "evidence"), History (CDW close with call markers coloured by action, index
  anomaly below, date range), and Call (the evidence for one call, how the call for that date
  firmed from horizon 6 to 0, the rationale, and "Open trace"). The notice is in the page footer of
  every view.
- **Bundle:** `resources/ui.yml` adds `apps.weather_signal_ui` (`name: ${var.app_prefix}weather-signal-ui`,
  a new variable, `dev-` in `dev` and empty in `prod`, since App names take no underscore; `source_code_path: ../app`; resources `sql-warehouse`
  `CAN_USE`, `ui-volume` `READ_VOLUME` on `gold.ui`, and one `uc_securable` `SELECT` per view;
  `config.env` passes catalog, gold schema and the experiment id), `dashboards.weather_signal`
  (`file_path: ../dashboards/weather_signal.lvdash.json`, `dataset_catalog`, `dataset_schema` from
  the target, `embed_credentials: false`), `genie_spaces.weather_signal`, `volumes.ui`, and
  `jobs.ui_snapshot`. Resource keys are unique across types (measured). `bundle deploy -t dev`
  creates the App; deploying code is `databricks bundle run weather_signal_ui` (expected from the
  CLI's App support, measured at build), which is the 9 to 13 s deploy measured above.
- **The 24 h stop.** The App is started on demand: `databricks apps start` measured 135 s to compute
  and a 502 for some seconds after, then 200. The demo runbook starts it 10 minutes ahead. A daily restart from the Mac's
  launchd is the alternative PLAN.md named; it keeps the App up all day for no demo, so it is left
  out (see "Alternatives").
- **Three Apps.** This is the only App the demo deploys; `dev` and `prod` would be two of the three.
  Probes use the third and delete it.

## The dashboard (AI/BI, Lakeview)

`dashboards/weather_signal.lvdash.json`, written by hand and checked by a unit test that every
dataset reads only `v_ui_*` and sets no catalog or schema of its own (the bundle's `dataset_catalog`
and `dataset_schema` set them, so `dev` and `prod` share the file). Four pages, each with a text
widget carrying the notice and the guard banner dataset.

| Page | Widgets | Dataset SQL |
|---|---|---|
| Outlook | counters: latest `as_of` and hours old, guard state, audit problems, last agent run outcome; table of the seven calls; bar of forecast anomaly by target date, coloured by `shown_action` | `SELECT * FROM v_ui_status`; `SELECT target_date, horizon_days, signal_action, agent_action, shown_action, signal_confidence, forecast_anomaly_c, downgrade_reason, source, coalesce(audit_problem, 'none') AS audit FROM v_ui_outlook ORDER BY horizon_days` |
| History | line of CDW close with points at each day's horizon-0 call coloured by action; line of index anomaly; date-range filter; table of calls | `SELECT date, cdw_close, anomaly_c FROM v_ui_index WHERE date BETWEEN :from AND :to`; `SELECT target_date, shown_action, source, audit_problem, last_close FROM v_ui_calls WHERE horizon_days = 0 QUALIFY row_number() OVER (PARTITION BY target_date ORDER BY as_of DESC) = 1` |
| How calls firmed | heatmap, target date by horizon, coloured by `shown_action`, last 30 days; count of calls that changed between horizon 6 and 0 | `SELECT target_date, horizon_days, max_by(shown_action, as_of) AS action FROM v_ui_calls WHERE target_date >= current_date() - 30 GROUP BY ALL`; `SELECT count_if(a6 <> a0) AS changed, count(*) AS dates FROM (SELECT target_date, max_by(shown_action, as_of) FILTER (WHERE horizon_days = 6) AS a6, max_by(shown_action, as_of) FILTER (WHERE horizon_days = 0) AS a0 FROM v_ui_calls GROUP BY target_date) WHERE a6 IS NOT NULL AND a0 IS NOT NULL` |
| Agent and integrity | stacked bar of run outcomes per day; route share; duration p50 and max; table of audit problems; guard state | `SELECT date(started_at) AS day, outcome, count(*) AS runs FROM v_ui_agent_runs GROUP BY ALL`; `SELECT route, count(*) FROM v_ui_agent_runs GROUP BY route`; `SELECT percentile(duration_s, 0.5) AS p50, max(duration_s) AS max_s FROM v_ui_agent_runs`; `SELECT as_of, target_date, signal_action, agent_action, audit_problem FROM v_ui_calls WHERE audit_problem IS NOT NULL` |

Published with `embed_credentials: false`, so a viewer reads with their own grants; the owner is
the only viewer on Free Edition, and a published dashboard with embedded credentials would let any
viewer it is shared with read as the owner. Publishing takes 0.7 s (measured); rendering needs the
warehouse running.

## Genie

`genie/space.json`, deployed as `genie_spaces.weather_signal` over `v_ui_calls`, `v_ui_index` and
`v_ui_agent_runs`, with text instructions ("`shown_action` is the call; `source = signal_only` means
no agent rationale; never call a row verified when `audit_problem` is set; this is not investment
advice") and four example questions with their SQL. Measured available and correct on one question
in 20.5 s. It runs on the warehouse, so it shares the dashboard's exposure to a stall. It is a demo
of governed natural-language query, not a surface the integrity rule (U2) can be proven on, since
its answers are generated; the plan claims no more for it.

## Trace links

A row's `trace_id` is the agent's span id or `untraced:<run_id>` (agent plan, "Tracing"). The link is
`https://<host>/ml/experiments/<experiment_id>/traces?selectedEvaluationId=<trace_id>`, an expected
URL form, not verified: no trace exists yet. `experiment_id` comes from the bundle (the agent plan
makes the experiment a bundle resource) through `config.env`. `links.trace_url` returns `None` for a
null id, an `untraced:` id, or no experiment id, and the UI then shows "untraced" or "trace
unavailable", never a broken link. Following the link needs the viewer's own `CAN_READ` on the
experiment; the App does not proxy traces. If the agent moves traces to Unity Catalog tables (its
plan weighs it), a `v_ui_trace` view joins them on `trace_id` and the link stays as a second path.

## Warehouse

Two cold starts measured today: 16 s and 17 s. Against them, four
stalls of 5 to 40 minutes measured on other days by the foundation's reviewers and the Lead. So the
design treats a start as anything from seconds to most of an hour:

- The App's main pages read the snapshot and never wait on the warehouse.
- Live drill-down waits 15 s, cancels, and says so.
- The dashboard and Genie are shown only once `warehouses get` reports `RUNNING`. The runbook
  starts the warehouse 45 minutes before a demo and checks it at T-10; auto-stop is 10 minutes, so
  a check every 5 minutes or a dashboard refresh keeps it up.
- Nothing in the ingest, score, agent or snapshot path uses the warehouse (foundation F21 holds).

## Grants (`setup.grants` and the bundle)

| Principal | Gets | From |
|---|---|---|
| App principal (`app-... weather-signal-ui`) | `SELECT` on the five views; `READ VOLUME` on `gold.ui`; `CAN_USE` on the warehouse | App resources in the bundle; if a `TABLE` resource refuses a view or omits `USE SCHEMA`, `setup --app <client-id>` grants `USE CATALOG`, `USE SCHEMA` on `gold` and `SELECT` on each view |
| runner | `SELECT` on the views (it has `SELECT` on schema `gold` already); `WRITE VOLUME` on `gold.ui` | bundle `volumes.ui` grants |
| owner | owns views, dashboard, Genie space, App | deploy |

The App principal gets nothing on `gold.signal`, `gold.recommendations`, `gold.agent_runs`, `ops`,
`silver` or the guard's tables; the views are owner's views, so reading through them needs no grant
on what they read.

## Failure semantics

Under the lens in `knowledge/quality.md`: unknown authorizes nothing, here meaning no claim of
integrity, no substitute data and no broader identity.

| # | Probe or act | Yes | No | Unknown | Mechanism |
|---|---|---|---|---|---|
| U-a | Snapshot file read | serve it, `source: snapshot` | 404: snapshot routes 503 `no_snapshot`; `/api/status` says so | timeout (5 s), 5xx, bad JSON, `sha256` or `schema` mismatch: serve the last good copy in memory with its own `snapshot_as_of`, or 503 if none; never a partial file | Files API, checksum |
| U-b | Snapshot age under 2 h | `stale: false` | `stale: true`, banner on every view | `snapshot_as_of` missing: as no | `integrity.stale` |
| U-c | Live statement | `SUCCEEDED`: serve, `source: live` | `FAILED` (permission or SQL error): 500 with the error class, logged; no retry as anyone else | `PENDING` at 15 s: cancelled, 503 `warehouse_unavailable`, and the snapshot is offered if it covers the request | Statement Execution API `wait_timeout`, `on_wait_timeout=CANCEL` |
| U-d | Guard state | `open_incident` false and `post_verified_as_of >= as_of`: `verified` | `open_incident` true: `held`, banner names it | null `post_verified_as_of` (measured on `dev` today), no guard row, or the status unreadable: `unknown` | `integrity.state`; `v_guard_hold` already reads no rows as held |
| U-e | Audit for the key | no row: clear | `problem` or `duplicate`: `flagged`, named, all copies shown | audit unreadable: every call `unknown` | `v_ui_calls.audit_problem` |
| U-f | Agent row for the key | `source: agent`, rationale shown | `signal_only`, labelled, no rationale | n/a: the outer join answers yes or no | view |
| U-g | Trace link | URL | `untraced` | no experiment id: "trace unavailable" | `links.trace_url` |
| U-h | Request authenticated | `x-forwarded-email` present: serve, log the email | 401 from the platform before the App (measured) | header absent inside the App: 401 from the App | Apps front door; `main.require_viewer` |
| U-i | Non-GET method | n/a | 405 | n/a | route table |
| U-j | Snapshot job: views read | build and PUT | read fails: no write, previous file stays, run fails, owner emailed | read hangs: task `timeout_seconds` 600, as no | job task |
| U-k | Snapshot job: PUT | file replaced whole | failure: previous file stays; run fails | timeout: as no; the object is old or new, never a mix (expected, single PUT) | Files API in the task |
| U-l | App compute (24 h stop, or start fails) | serve | static export | `apps start` past 10 min: static export | runbook |
| U-m | Warehouse `RUNNING` before dashboard or Genie | show them | do not show; App and static | state unreadable: as no | runbook, `warehouses get` |

Every wait has a bound: 15 s live statement, 5 s snapshot read, 600 s snapshot task, 10 minutes for
`apps start` in the runbook, 45 minutes of warehouse lead time.

## Alternatives considered

- **Dashboard and Genie only, no App (doing less).** Meets "a UI"; misses "APIs", and a dashboard
  shows a rationale or a trace link only as a table cell. It also goes dark with the warehouse. The
  dashboard stays as the showcase; the App carries the API and the evidence.
- **The App reads the base tables directly.** Fewer objects, but the guard and audit joins would be
  written four times (App, dashboard, Genie, snapshot) and the App's grants would include the
  decision tables themselves. Rejected for the views.
- **On-behalf-of-user reads.** Per-viewer UC audit for free, but every viewer needs grants and the
  App needs the `sql` scope; on Free Edition there is one viewer. The App's principal plus a logged
  viewer email is the choice; a paid multi-user workspace would revisit it.
- **FastAPI and React (PLAN.md's line).** React needs a Node build on deploy and a second toolchain
  in CI for three views. A static ES-module front end has none and the export reuses it file for
  file. A departure from PLAN.md the Lead may want to put to the owner; the API does not change
  either way.
- **Streamlit or Dash from the Apps templates.** Fast to a first screen, but no clean JSON API, a
  rerun per interaction that hits the warehouse, and no static export.
- **The App builds the snapshot on a timer.** It would need the warehouse, and it stops every 24 h.
  The job uses serverless jobs compute, which the foundation's jobs already run on without the
  warehouse.
- **Folding the snapshot into the score job.** No new job, but the score job ends before the agent
  writes, so the snapshot would lag the agent by an hour.
- **Lakebase or synced tables for serving.** Availability on Free Edition unknown and a larger
  surface than one JSON file.
- **Embedding the published dashboard in the App (an upstream primitive).** Reuses its charts, but
  needs the workspace's embedding setting, still needs the warehouse, and cannot show the evidence
  view. A link from the App to the dashboard is kept instead.
- **A daily App restart from launchd.** Keeps it always up, which the demo does not need, and a
  failed start at 03:00 is found at demo time anyway. On demand, with a measured 2.5 minute start.

Copied premises checked: the 24 h stop and three Apps (read, PLAN.md, not measured); the warehouse
stall (measured by others; two starts measured here); Genie availability (measured); dashboard
create and publish by API (measured).

## What this does not do

- No write path of any kind: no override, approval or annotation of a call.
- No on-demand Sonnet explanation (decision 6, "Sonnet on demand"). That makes the App an LLM
  caller with its own route, budget and identity, and it is its own slug.
- No backtest page: the analysis stage writes no table yet. When it writes `gold.backtest_daily`,
  one dashboard page and one view follow.
- No MCP server or Claude Code session over the views; stage 7 names it, and it is its own slug.
- No access for anyone outside the workspace. A reviewer at Lovelytics sees the static export or a
  screen share; publishing the export is the owner's act.
- Genie's answers are not checked against U2.
- No proof of the App principal's refusal by acting as it: there is no OAuth secret for it here, as
  for the agent principal (foundation design note, "Not covered"). The grants are read instead
  (`test_app_grants.py`), and the probe measured an ungranted App principal refused.

## Tests

| Test | Layer | Mechanism | Fails on base because |
|---|---|---|---|
| `tests/unit/ui/test_queries_allowlist.py` | unit | parses every `queries.SQL` value: one statement, `SELECT`, identifiers only `v_ui_*`, request values only as `:named` parameters; a planted `f"... {x}"` query and an `INSERT` are refused by the checker itself | `ws_ui.queries` does not exist |
| `tests/unit/ui/test_integrity.py` | unit | the U-d, U-e and U-b tables, each cell, including null `post_verified_as_of` giving `unknown` and never `verified` | `integrity` does not exist |
| `tests/unit/ui/test_snapshot_builder.py` | unit | fixture rows with a duplicate key, a `signal_only` row, an `untraced:` id and 401 days of history: duplicates both kept and flagged, window cut at 400, `sha256` matches the payload | builder absent |
| `tests/unit/ui/test_trace_link.py` | unit | null, `untraced:`, no experiment id, a real id | absent |
| `tests/unit/ui/test_export.py` | unit | export writes `snapshot.js` assigning `window.WS_SNAPSHOT`, refuses a snapshot with a bad checksum, and copies exactly the App's static files | absent |
| `tests/unit/ui/test_dashboard_file.py` | unit | every dataset in the `.lvdash.json` reads only `v_ui_*`, names no catalog or schema, and every page has the notice widget | file absent |
| `tests/spark/test_ui_views.py` | spark | builds the five views from `views.py` over fixture tables in local Spark 4 (as `test_gold_views.py` does): a recommendation with no signal survives the outer join with `no_signal`; two copies give two rows marked `duplicate`; the outlook has only the latest `as_of`; `shown_action` is never a third value | views absent |
| `tests/app/test_routes_read_only.py` | app | FastAPI `TestClient` over a fake source: `POST`, `PUT`, `PATCH`, `DELETE` on every path are 405; the route table holds only `GET` | App absent |
| `tests/app/test_source_policy.py` | app | fake SDK: snapshot 404, bad checksum, timeout; statement `PENDING` past the bound is cancelled and 503; `FAILED` is 500 and no second statement is sent | absent |
| `tests/app/test_payload_integrity.py` | app | every route's envelope carries `status.guard`, `notice` and `source`; a missing `x-forwarded-email` is 401 | absent |
| `tests/contract/test_snapshot_contract.py` | contract | the wheel's builder output parses with the App's pydantic models, both ways (the two packages share no import) | absent |
| `tests/integration/ui/test_ui_views_dev.py` | integration | `dev` over Databricks Connect: the five views exist with the pinned column lists and read without error | views not in `dev` |
| `tests/integration/ui/test_app_grants.py` | integration | `SHOW GRANTS` and `information_schema` on `dev`: the App principal holds exactly the U1 set and nothing on any base table | no App |
| `tests/integration/ui/test_dashboard_datasets.py` | integration | runs each dataset query of the `.lvdash.json` on the warehouse with `dev_gold` substituted, asserting columns; skips with a reason if the warehouse is not `RUNNING` in 60 s, which is reported as not run | file absent |
| `tests/integration/ui/test_snapshot_job.py` | integration | runs `ui-snapshot` once on `dev` (`bundle run`), downloads the file, checks `sha256` and that its outlook equals `v_ui_outlook` read over Connect | job absent |
| `tests/integration/ui/test_app_serves_dev.py` | integration | deployed `dev` App with the owner's token from stdin: every route 200 with `source`; no token 401 | App absent |
| `tests/integration/test_bundle_validate.py` (extended) | integration | `bundle validate -t dev` and `-t prod` with the new resources | resources absent |

Control against the built artifact: the App's tests run against `app/` as deployed (its
`requirements.txt` installed into a fresh venv, not the wheel's environment); the spark tests load
the view SQL from the built wheel, as the foundation's do. Mutations, each saved as a patch and
expected to turn a named test red: add a `POST` route (`test_routes_read_only`); render `verified`
on a null `post_verified_as_of` (`test_integrity`); replace the `FULL OUTER JOIN` with a `LEFT JOIN`
(`test_ui_views`); drop `on_wait_timeout=CANCEL` (`test_source_policy`); grant the App `SELECT` on
`gold.recommendations` in the bundle (`test_app_grants`); interpolate `target_date` into a query
string (`test_queries_allowlist`).

The repository has no CI workflow yet (foundation tree read 2026-11-17); `ci: [linux]` is where the
stage 8 workflow will collect them, and until then they run on this Mac, recorded as such.

## Verification, as commands

```sh
uv run pytest -q tests/unit/ui tests/spark/test_ui_views.py tests/contract/test_snapshot_contract.py
uv venv .venv-app && .venv-app/bin/pip install -r app/requirements.txt pytest httpx && .venv-app/bin/pytest -q tests/app
uv run ruff check . && uv run ruff format --check . && uv run mypy
databricks bundle validate -t dev && databricks bundle validate -t prod
databricks bundle deploy -t dev && databricks bundle run -t dev weather_signal_ui
uv run weather-signal --schema-prefix dev_ setup --runner <app-id> --agent <app-id>   # creates v_ui_*
databricks bundle run -t dev ui_snapshot
UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-sync pytest -q tests/integration/ui tests/integration/test_bundle_validate.py
uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir <worktree> --base foundation
uv run --project ~/Developer/crews/developercrew developer gates test-layers --repo <worktree> --base foundation --plan <this file>
uv run --project ~/Developer/crews/developercrew developer gates fails-on-base --repo <worktree> --base foundation --head ui --setup "uv sync" --test-cmd "uv run pytest -q {file}"
uv run weather-signal ui-export --out presentation/snapshot && open presentation/snapshot/index.html
```

## The 5-minute walkthrough

Before: warehouse started at T-45 and `RUNNING` at T-10; App started at T-10 and `/healthz` 200;
static export taken that morning, open in a tab.

1. **0:00, the outlook (App).** Seven cards for the next seven days, as of the last `:30`. Each says
   buy, sell or hold, the signal's own call where the agent held, the confidence, and the forecast
   temperature anomaly it rests on. The banner: guard state, audit problems, the agent's last run
   and its route through the Unity AI Gateway. "Not investment advice" on every page.
2. **1:00, one call's evidence.** Open a card: the index forecast against the 1991-2020 normal, when
   that forecast became knowable, the last close and 5-day return, the model and version, the
   agent's rationale and downgrade reason. "Open trace" lands in the MLflow trace of that hour's
   Claude session: the tool calls, the inputs it read, the submit.
3. **2:00, how the call firmed.** The same date at horizons 6 down to 0, each row as written then,
   never restated.
4. **2:45, history and the honest result.** CDW's close with every day's call on it; most of the
   history is `signal only`, labelled, because the agent has run only since it went live. The
   analysis finding goes here in one sentence, whatever it is.
5. **3:30, integrity.** The dashboard's integrity page: run outcomes per hour, routes, the audit
   view, the guard. Show that a flagged call is visible and red, not hidden, and that the App's
   identity can read five views and write nothing (its grants, on screen).
6. **4:15, Genie.** "How often did the agent downgrade a buy to hold last week, and why?" answered
   from the same views.
7. **4:45, the fallback.** The static export, same pages from one file, for when the workspace is
   asleep. Close on the bundle: one `deploy` makes all of it.

If the warehouse is not `RUNNING` at T-10, steps 5 and 6 come out and step 5 uses the App's runs
view; the timing stays at five minutes.

## Design note for the product (`docs/ui.md`, written at build)

The views are the contract, the App reads them as a principal that can write nothing, the snapshot
makes the App independent of the warehouse, and integrity travels with each call. It records the
measured figures above, the departures from PLAN.md (no React; App started on demand), and the
"does not do" list.

## What changes in `../../PLAN.md`

- "API and UI": FastAPI with a static front end instead of React; the dashboard and a Genie space
  added; the snapshot job and static export added.
- "Cost": the App is started on demand, not restarted daily by the Mac; one more hourly serverless
  task (the snapshot).
- Stage 7 exit adds: the static export opens from a file with the same pages.

## Cleanup (this round's probes)

Created and removed on 2026-11-17, each logged in the evidence folder:

- Lakeview dashboard `review_ui_dash_probe` (`01f1e2d151511ddba97bd6570ae8938c`): trashed; `get`
  reports `TRASHED`; the workspace file is gone; workspace trash purges it after its retention.
- Genie space `review_ui_genie_probe` (`01f1e2d164ae13d98f25c66195cd6e7e`): trashed; absent from
  `list-spaces`.
- App `review-ui-probe` (App names allow no underscore, so the `review_ui_*` prefix became
  `review-ui-*`): deleted with its service principal; its source folder
  `/Workspace/Users/<owner>/review_ui_probe_src` deleted. `apps list` empty after.
- A scratch bundle was only validated, never deployed. `bundle validate` still created
  `/Workspace/Users/<owner>/.bundle/review-ui-validate/dev` (measured), which was deleted; validating
  a bundle is not free of workspace writes.
- The warehouse was started twice by the probes and left to auto-stop. Nothing under `dev_*` was
  written; the probes read `dev_gold` and `dev_silver` only.
