---
slug: ui
target: weather-signal
task: design
track: products
round: 2
written: 2026-11-17
previous: scratch/plan-r1.md (round 1)
status: design, no code
repository: ~/Developer/databricks/weather-signal (branch `ui`, worktree off `foundation`)
modules:
  - src/weather_signal/ui/ (views, UC functions, snapshot builder, export; in the wheel)
  - app/ (the Databricks App: FastAPI and a static front end; own requirements.txt; Python 3.11)
  - mcp/ (the local MCP server Claude Code starts on the Mac; own entry point in the wheel)
  - resources/ui.yml, dashboards/weather_signal.lvdash.json, genie/space.json, .mcp.json
python: "3.12 for the wheel (foundation pin); the App runs 3.11.18 (measured, review r1), so app/ targets >=3.11"
inputs:
  - targets/weather-signal/PLAN.md ("Architecture", "API and UI", stage 7, "Cost")
  - state/decisions.md, 2026-11-17: "Outlook: 7 days"; "UI and history"; "Model: Haiku 5.5 hourly, Sonnet on demand"; "On-demand Claude: Claude Code + MCP on the Mac"
  - products/ui/review-design-r1.md, repro-design-r1.md (M1 to M5 reproduced and binding; S1 to S9)
  - products/ui/framing.md (round 1, verdict revise, changes 1 to 7)
  - weather-signal-foundation 8265e9e: setup.py, setup_ddl.py, guard/check.py, jobs.py, resources/*.yml
  - products/agent/plan.md round 6 ("The invariants", "Failure semantics" A1c and A4, "MLflow tracing", "Run logging")
  - evidence/2026-11-17/ui-design/ (round 1 probes) and ui-design-r2/ (this round's)
context_brief: none written for this slug; the Databricks and MCP APIs it calls are listed in "Platform APIs called"
layers:
  - name: unit
    path: ["tests/unit/ui/test_*.py", "tests/unit/mcp/test_*.py"]
  - name: spark
    path: "tests/spark/test_ui_views.py"
  - name: app
    path: "tests/app/test_*.py"
  - name: contract
    path: "tests/contract/test_snapshot_contract.py"
  - name: browser
    path: "tests/ui/test_*.py"
  - name: integration
    path: "tests/integration/ui/test_*.py"
tests:
  - {name: tests/unit/ui/test_queries_allowlist.py, ci: [linux]}
  - {name: tests/unit/ui/test_integrity.py, ci: [linux]}
  - {name: tests/unit/ui/test_snapshot_builder.py, ci: [linux]}
  - {name: tests/unit/ui/test_trace_link.py, ci: [linux]}
  - {name: tests/unit/ui/test_sources.py, ci: [linux]}
  - {name: tests/unit/ui/test_export.py, ci: [linux]}
  - {name: tests/unit/ui/test_dashboard_file.py, ci: [linux]}
  - {name: tests/unit/mcp/test_mcp_tools.py, ci: [linux]}
  - {name: tests/spark/test_ui_views.py, ci: [linux]}
  - {name: tests/app/test_routes_read_only.py, ci: [linux]}
  - {name: tests/app/test_source_policy.py, ci: [linux]}
  - {name: tests/app/test_payload_integrity.py, ci: [linux]}
  - {name: tests/contract/test_snapshot_contract.py, ci: [linux]}
  - {name: tests/ui/test_export_renders.py, ci: [macos-local]}
  - {name: tests/integration/ui/test_ui_views_dev.py, ci: [macos-local]}
  - {name: tests/integration/ui/test_app_grants.py, ci: [macos-local]}
  - {name: tests/integration/ui/test_dashboard_datasets.py, ci: [macos-local]}
  - {name: tests/integration/ui/test_snapshot_job.py, ci: [macos-local]}
  - {name: tests/integration/ui/test_app_serves_dev.py, ci: [macos-local]}
  - {name: tests/integration/ui/test_mcp_local.py, ci: [macos-local]}
  - {name: tests/integration/test_bundle_validate.py, ci: [macos-local]}
---

# weather-signal ui: the read-only API, App, dashboard, export and Claude beat, round 2

Six views in `gold` are the only thing any surface reads: `v_ui_calls`, `v_ui_outlook`,
`v_ui_status`, `v_ui_index`, `v_ui_agent_runs` and, new this round, `v_ui_sources`. They join each
call to its model signal, the agent's action and rationale, the audit view and the guard, so a
call's integrity travels with it. Five surfaces sit on them:

- the **static export**, one folder that opens from `file://` with no workspace, which is the
  panel's surface, since nobody outside the workspace can open anything else (framing change 1);
- one **Databricks App** serving a GET-only JSON API and the same pages, live inside the workspace;
- an **AI/BI dashboard** and a **Genie space** on the warehouse, shown live when it is up;
- **Claude Code on the Mac**, on Sonnet and the owner's subscription, reading the views through Unity
  Catalog functions and an MCP server, as the walkthrough's on-demand Claude beat (owner decision
  2026-11-17, "Claude Code + MCP on the Mac"). The App holds no Claude credential.

An hourly job writes the App's payloads to one JSON file in a volume. It takes the warehouse out of
the App's path and is the export's data. The warehouse started in 16 s and 17 s in round 1, and it
has also sat in `STARTING` for 12 minutes, 300 s and twice for 20 to 40 minutes on this workspace
(foundation plan, measured by its reviewers and the Lead).

Round 2 answers review r1 (M1 to M5 reproduced and binding, S1 to S9), the framing review's seven
changes and the owner's decision on on-demand Claude. Every item has a row in "Item map".

## The invariants

**U1. No surface writes.** The App's principal holds `SELECT` on the six views, `READ VOLUME` on
`gold.ui`, `CAN USE` on the warehouse, and the `USE CATALOG` and `USE SCHEMA` the platform adds with
them (measured, review r1 S2), and nothing else. The API has no route but `GET`. Every statement the
App or the MCP server sends is one of a fixed set of `SELECT`s with bound parameters.

| Part | Mechanism | What it does not stop |
|---|---|---|
| the App's identity cannot write | App resources in the bundle: one `uc_securable` `TABLE` `SELECT` per view (a view is accepted, `securable_kind: TABLE_VIEW`, measured r1), `READ_VOLUME` on `gold.ui`; no grant on any base table | an admin granting more; `test_app_grants.py` reads the grants and also acts as a probe App's principal (below) |
| the API cannot be asked to write | FastAPI routes are `GET` only; any other method is 405 | nothing beyond the App |
| a request cannot become arbitrary SQL | `ui.queries.SQL` and `mcp.tools.SQL` are dicts of constant strings; request values go in as named parameters of the Statement Execution API; a unit test parses each string and refuses anything but one `SELECT` over `v_ui_*` or `fn_ui_*` | a bug in a constant string, which the same test reads |
| the MCP server cannot write | it exposes only `fn_ui_*` tools, each a fixed `SELECT * FROM gold.fn_ui_x(:p)` | it runs as the owner on the Mac (see "Identity"), so its read-only property comes from its tool surface, not its grants; the README says so |

**U2. A call is never shown without its integrity state, and that state is computed when the call is
shown, not when the snapshot was built.** Every call row carries the inputs (`audit_problem`, the
guard's `open_incident`, `post_verified_as_of` and `guarded_tables`, and the time they were read),
and the state is derived at render time by one rule with one fixture set, implemented twice: in
Python for the API (`integrity.state`) and in the page's script for the browser (`integrityState`).
Both run the same cases from `tests/fixtures/integrity_cases.json`.

| State | Rule, in order |
|---|---|
| `unknown: guard not set up` | `guarded_tables` is not 2, or the guard inputs are missing |
| `held` | `open_incident` true (the guard's view reads an empty `guard_state` as held; with `guarded_tables` 0 the first row wins) |
| `flagged` | `audit_problem` non-null, every problem named |
| `unknown: integrity as of <read_at>` | the guard inputs were read more than 75 minutes before render (one cadence plus the job's runtime) |
| `unknown: awaiting guard check` | `post_verified_as_of <= as_of`: the guard has not yet read the commit that wrote this call |
| `verified` | otherwise: `open_incident` false, `guarded_tables` 2, no audit problem, `post_verified_as_of > as_of`, inputs read within 75 minutes |

`verified` needs the strict `>` (review M2). The guard's post-check for `as_of` X runs in the score job
triggered at X, and it reads each guarded table's history through its latest version. The agent's
write for `as_of` Y ends by Y + 41 minutes: it may start until Y + 20 (agent A1c) and its deadline is
1260 s (agent A4). The next check, for Y + 60, runs after that, so `post_verified_as_of > Y` means a
check has read the agent's commit. The cost is plain and stated on the card: the newest outlook is
always `awaiting guard check` for up to 61 minutes after the agent writes it, and the previous hour's
calls are the newest that can be `verified`. Option (b) in the review, a guard post-check at the end
of the agent's run, would need the agent principal to read `ops`, which the foundation denies it on
purpose (foundation plan, agent grants); it is not taken.

On `dev` the guard view returns `open_incident = false`, `post_verified_as_of` null and 2 tables
(measured r1), so every call renders `awaiting guard check` until a score job runs there.

**U3. A call is shown as it was made, and only the agent's action is a call.** History is the rows as
written at their `as_of`, never restated with later data. `shown_action` is the agent's action only
(review M3). A signal with no agent row has `shown_action` null and renders as "no agent call" with
the reason (below); the model's action is shown beside it, labelled "model signal", in a neutral
colour, never as a call. The outlook is the latest `as_of`'s seven rows (`horizon_days` 0 to 6, the
owner's seven days), labelled with that `as_of` and an age computed at render. Where the audit view
finds two copies of a key, both are shown and every problem of every copy is named (framing change 6).

| Agent side of a call | Rendered as | From |
|---|---|---|
| agent row present | the agent's action, its downgrade reason and rationale | `v_ui_calls.source = 'agent'` |
| no row, `as_of` under 41 minutes old at render | "awaiting agent (runs at :40)" | render time |
| no row, `agent_runs` has the hour with an outcome other than `ok` | "no agent call: `<outcome>`" (for example `llm_unavailable`, `signal_missing`) | `v_ui_calls.run_outcome` |
| no row, no run recorded for the hour | "no agent call: no run recorded" | the same, null |

## What was measured

Round 1's table stands (`scratch/plan-r1.md`, "What was measured"; evidence in
`evidence/2026-11-17/ui-design/`). Review r1 and its reproduction measured more, cited by item in
"Item map". This round's probes, on profile `weather-signal`, evidence in
`evidence/2026-11-17/ui-design-r2/`:

| Probe | Result | File |
|---|---|---|
| Managed MCP server: `initialize`, `tools/list`, `tools/call` on `/api/2.0/mcp/functions/workspace/review_ui_r2_s`, and `tools/list` on `/api/2.0/mcp/sql` | every call HTTP 200 with JSON-RPC error -32602 "Databricks managed MCP servers are not enabled. Please ensure that Public Preview for this feature is enabled." in about 0.5 s | `mcp-probe.log` |
| An API to enable previews | `GET /api/2.0/previews` and `/api/2.0/workspace-previews` 404; `databricks settings` lists no MCP setting. Enabling it is a toggle in the workspace's Previews page, which this role did not touch | `mcp-probe.log` (commands), this table |
| UC function over `dev_gold` (`review_ui_r2_s.fn_calls(target DATE)`, a `RETURNS TABLE` SQL function) | created in 1.5 s; called in 1.8 s; returned the 2014-03-20 row | `mcp-function-setup.log` |
| A local stdio MCP server (Python `mcp` 1.x, one tool calling that function through the Statement Execution API with a bound `DATE`), driven by the `mcp` client SDK | `initialize` and `tools/list` 4.1 s including process start; `tools/call` 1.2 s, `SUCCEEDED`, the same row. `mcp` 2.x renamed `FastMCP`, so the dependency pins `mcp<2` | `mcp-local-stdio.log` |
| The sources query (`v_ui_sources`'s SQL) on `dev`, read-only | 3.6 s; `alphavantage` and `open-meteo-previous-runs` last landed 21:11, one envelope each in 24 h, none bad; forecast `known_at` 21:00; last pipeline update's expectations: 7 datasets, every `failed_records` 0 | `sources-query.log` |
| A throwaway MLflow trace (root span and three `TOOL` spans), then `mlflow.search_traces` | `trace_id` `tr-` plus 32 hex, `span_id` 16 hex; search 8.1 s for one trace; each span gives name, `span_type`, input keys and duration | `trace-summary.log` |
| A dashboard deployed by a bundle with `dataset_catalog` and `dataset_schema` | the deployed dataset carries `"catalog":"workspace","schema":"dev_gold"`; its unqualified query, run with that catalog and schema as the statement's context, `SUCCEEDED` | `dashboard-dataset-schema.log` |

Not measured this round, and why:

- **Claude Code with the MCP server.** One `claude -p --mcp-config` turn on Sonnet would show the beat
  end to end, but a Claude Code session writes under `~/.claude`, which this brief rules out. The MCP
  half is measured above; the Claude half is expected from Claude Code's documented `--mcp-config`
  and project `.mcp.json`. The Lead or the owner runs it once (see "Verification").
- **The trace URL form.** Opening a trace page needs a signed-in browser; the guard denies this role
  the Chrome tools. Both forms stay unverified (review M4). The design no longer depends on it
  ("Trace links").
- **The export in headless Chrome.** The framing review measured the `file://` module block in Chrome
  157 headless on this Mac; the reproducer's sandbox could not start Chrome. The browser test layer is
  `macos-local` until stage 8's workflow installs Chrome.

## Dependencies and changes asked of other slugs

- Foundation, as built at 8265e9e: the tables and views listed in round 1, plus `bronze.raw_envelopes`
  (`source`, `fetched_at`, `http_status`, `sha_ok`), `silver.forecast_hourly.known_at`,
  `silver.prices_daily.known_at` and `ops.pipeline_events`, which only the owner-owned views read.
- **Agent, change asked (review M4):** `trace_id` on each row is `span.trace_id` (`tr-` plus 32 hex)
  of the run's root span, not `span.span_id`. Measured (review r1, repro r1, this round): only the
  trace id opens with `mlflow.get_trace`. The agent plan's "comes from that span" is to say which.
- **Agent, read:** `agent_runs` widening (agent round 6) changes `v_ui_agent_runs` by one view edit;
  `run_outcome` in `v_ui_calls` uses only `as_of` and `outcome`, which exist in both shapes.
- **Bundle (agent plan):** the experiment `/Shared/weather-signal-agent` grants `CAN_READ` to the
  runner, which the snapshot job needs for trace summaries (framing change 5).
- History: the parallel history load scores `gold.signal` back in time, while recommendations exist
  only from the agent's first live hour, so most history is "model signal" with no agent call (U3).

## The views and functions (`src/weather_signal/ui/views.py`)

Created by `setup` after the foundation's views, owned by the owner. A new module taking `Names` and
returning SQL strings, as `views_and_functions` does. Changes from round 1 are M3, change 6, S6,
`run_outcome` and the new `v_ui_sources`.

```sql
-- v_ui_calls: one row per (as_of, target_date, copy)
CREATE OR REPLACE VIEW {gold}.v_ui_calls AS
WITH audit AS (
  SELECT as_of, target_date,
         concat_ws(',', array_sort(array_distinct(flatten(array(
           collect_set(problem), IF(max(copies) > 1, array('duplicate'), array())))))) AS problems
  FROM {gold}.v_recommendation_audit GROUP BY as_of, target_date),
runs AS (
  SELECT as_of, max_by(outcome, started_at) AS run_outcome FROM {gold}.agent_runs GROUP BY as_of)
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
       r.action AS shown_action,
       nullif(a.problems, '') AS audit_problem,
       u.run_outcome
FROM {gold}.signal s
FULL OUTER JOIN {gold}.recommendations r ON r.as_of = s.as_of AND r.target_date = s.target_date
LEFT JOIN audit a ON a.as_of = coalesce(s.as_of, r.as_of) AND a.target_date = coalesce(s.target_date, r.target_date)
LEFT JOIN runs u ON u.as_of = coalesce(s.as_of, r.as_of)

-- v_ui_outlook: the latest as_of's rows; no age column (S6: age is computed at render)
CREATE OR REPLACE VIEW {gold}.v_ui_outlook AS
SELECT c.* FROM {gold}.v_ui_calls c WHERE c.as_of = (SELECT max(as_of) FROM {gold}.signal)

-- v_ui_status: one row; the guard inputs U2 reads, and read_at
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

-- v_ui_sources (framing change 3): per source and dataset, counts only; nothing of ops leaves
CREATE OR REPLACE VIEW {gold}.v_ui_sources AS
WITH env AS (
  SELECT source, max(fetched_at) AS last_fetched_at,
         count_if(fetched_at > current_timestamp() - INTERVAL 24 HOURS) AS landed_24h,
         count_if(NOT sha_ok OR http_status <> 200) AS bad_envelopes
  FROM {bronze}.raw_envelopes GROUP BY source),
known AS (
  SELECT 'forecast' AS dataset, max(known_at) AS last_known_at FROM {silver}.forecast_hourly
  UNION ALL SELECT 'prices_daily', max(known_at) FROM {silver}.prices_daily),
last_update AS (
  SELECT origin.update_id AS update_id, timestamp AS update_at FROM {ops}.pipeline_events
  WHERE event_type = 'update_progress' ORDER BY timestamp DESC LIMIT 1),
exp AS (
  SELECT e.dataset, sum(e.passed_records) AS passed, sum(e.failed_records) AS failed
  FROM {ops}.pipeline_events p,
       LATERAL explode(from_json(p.details:flow_progress.data_quality.expectations::string,
         'array<struct<name:string,dataset:string,passed_records:bigint,failed_records:bigint>>')) AS t(e)
  WHERE p.event_type = 'flow_progress' AND p.origin.update_id = (SELECT update_id FROM last_update)
  GROUP BY e.dataset)
SELECT 'source' AS kind, source AS name, last_fetched_at AS at, landed_24h AS n_ok, bad_envelopes AS n_bad FROM env
UNION ALL SELECT 'known_at', dataset, last_known_at, NULL, NULL FROM known
UNION ALL SELECT 'expectations', dataset, (SELECT update_at FROM last_update), passed, failed FROM exp
```

`v_ui_index` and `v_ui_agent_runs` are as in round 1. The forecast side of the index stays on each
call as `forecast_anomaly_c` (what the call saw); the view does not join `forecast_index` by
`known_at` again.

A source's staleness is judged at render against a cadence table in `ui.sources.CADENCE` (Alpha
Vantage 1 h, Open-Meteo forecast 1 h, ERA5 archive 24 h, Yahoo history none: shown as "backfill,
<date>"); a source past twice its cadence renders `stale`, and a source in the table with no row
renders `not landed`, never absent (`test_sources.py`).

**UC functions for the Claude beat** (framing change 4), in `gold`, `RETURNS TABLE`, owner-owned,
each a thin `SELECT` over one view with a comment Claude reads as the tool description:
`fn_ui_outlook()`, `fn_ui_calls(target_date DATE)` (every `as_of` for one date, with model signal,
agent action, downgrade reason, rationale, audit problem and run outcome), `fn_ui_runs(hours INT)`
and `fn_ui_sources()`. Measured: a function of this shape over `dev_gold` creates and returns rows.

## The API contract

Served by the App at `https://<app-url>/api/...`. Read-only (U1). Every response:

```json
{"data": ..., "source": "snapshot" | "live", "snapshot_built_at": "...", "read_at": "...",
 "status": {"latest_signal_as_of": ..., "latest_agent_as_of": ..., "guard_inputs": {...},
            "audit_problems": 0, "snapshot_age_min": 23},
 "notice": "Personal demo. Not investment advice. Weather data by Open-Meteo.com (CC BY 4.0)."}
```

Each call in `data` carries `integrity` computed at serve time (U2) next to its raw inputs, so an
API consumer gets the state and the browser can recompute it.

| Route | Source | Returns |
|---|---|---|
| `GET /api/status` | snapshot | `v_ui_status`, snapshot age, App version |
| `GET /api/sources` | snapshot | `v_ui_sources` with each source's stale or ok state |
| `GET /api/outlook` | snapshot | the latest `as_of`'s seven calls, with integrity and agent side (U3) |
| `GET /api/calls?from=&to=&horizon=0` | snapshot inside 400 days, else live | per `target_date`, the last call at that horizon |
| `GET /api/calls/{target_date}/evolution` | snapshot for the outlook's dates and the last 30 days, else live | the last `as_of` per horizon for that date, horizon 6 down to 0 (S7), at most 7 rows |
| `GET /api/calls/{as_of}/{target_date}` | snapshot for evidence rows in it, else live | one call with its evidence and trace summary; all copies when flagged `duplicate` |
| `GET /api/index?from=&to=` | snapshot (400 days), else live | observed index, normal, anomaly and CDW close per day |
| `GET /api/runs?limit=48` | snapshot | the last agent runs |
| `GET /healthz` | none | 200 while the process serves |

Parameters are validated by pydantic before any query: dates as `date`, `as_of` an aware timestamp
on the `:30` grid, `horizon` 0 to 6, `limit` 1 to 500, ranges at most 400 days.

**Who it runs as.** The App's own service principal (measured: `current_user()` is its client id).
Not on-behalf-of-user: every viewer would need grants and the App the `sql` scope, and the only
viewer on Free Edition is the owner. Each request logs `x-forwarded-email` and the route. The
forwarded user token is never read or logged.

**Auth.** Databricks Apps' OAuth front door: no token is 401 (measured). A request without
`x-forwarded-email` gets 401 from the App, except `/healthz`. `WS_UI_LOCAL=1` serves from a snapshot
file only, with no workspace client.

**Platform APIs called:** `WorkspaceClient().statement_execution.execute_statement(warehouse_id,
statement, parameters, wait_timeout="15s", on_wait_timeout=CANCEL)`; `files.get_metadata` and
`files.download` for the snapshot; `WorkspaceClient().config.host` for links, since the App's
`DATABRICKS_HOST` has no scheme (measured, review r1). The snapshot job also calls
`mlflow.search_traces`. The MCP server calls `execute_statement` and the `mcp` package's stdio server.

## The snapshot

A job in the bundle, key `ui_snapshot`, one wheel task, `weather-signal-ui-snapshot`, on serverless
environment 4 as the runner, at minute 15 (`0 15 * * * ?` UTC). Round 1 put it at minute 2 on the
belief that the agent ends by :01; a run that starts late at :50 (agent A1c allows 20 minutes) can
run to :11 (agent A4, 1260 s), so minute 15 follows the agent in every case the agent's bounds
allow. The :05 ingest runs beside it; Free Edition allows five concurrent tasks. Paused in `dev`.

It reads the six views with Spark SQL (jobs compute, no warehouse), adds trace summaries, builds the
payloads and writes one file, `/Volumes/<catalog>/<prefix>gold/ui/snapshot.json`:
`{"schema": 2, "built_at", "read_at", "sha256", "payload": {...}}`.

- **Contents and size.** History: 400 days at horizons 0 and 6, compact columns, no rationale.
  Evidence: the last `as_of` per (`target_date`, `horizon_days`) for target dates in the last 30 days
  and the outlook, with rationale and trace summary (S4: about 37 dates by 7 horizons, 259 rows,
  where round 1's every-hour evidence was 5,040 rows and 4.5 to 6.1 MB). Evolution comes from the same
  rows. Expected about 0.5 MB with 600-character rationales; not measured, since `dev` holds three
  `as_of` values. The builder refuses to write a payload over 4 MB and fails the run, so a size the
  App's 5 s read was not measured for never ships (review r1 measured an 8 MB download from a
  deployed App in 0.9 to 3.0 s).
- **Atomic replacement, measured (review r1 S5).** Twelve overwrites by `files.upload(overwrite=True)`
  under three concurrent readers gave 39 whole reads, none torn; a PUT killed mid-body left the old
  file. `last-modified` has one-second resolution, so the App caches on `sha256`, checked after each
  download, and re-reads metadata at most every 60 s.
- **Trace summaries (framing change 5).** For each evidence row with a `tr-` id, the job reads the
  trace with `mlflow.search_traces` (runner `CAN_READ` on the experiment) and keeps tool span names in
  order, each tool's input keys (not values), durations, and the root span's `route` and token
  attributes when the agent sets them. Measured on a throwaway trace: names, `span_type`, input keys
  and durations come back; the search took 8.1 s for one trace, so the job searches once per run with
  a filter on the window, not once per row. A row whose trace can't be read gets
  `trace_summary: {"unavailable": "<reason>"}`.
- The builder (`weather_signal.ui.snapshot.build(rows, traces, now) -> dict`) is pure.

**The App's source policy.** Snapshot routes read the file through the Files API, check `sha256` and
`schema`, and keep the last good copy in memory. Integrity and ages are computed at serve time from
the payload's `read_at` (U2, M5), so a cached or stale copy can't say `verified` past 75 minutes.
Live routes go to the warehouse with a 15 s bound and cancel on timeout.

## The static export: the panel's surface

`weather-signal ui-export --out <dir>` (on the Mac, the owner's profile) downloads `snapshot.json`
with a 60 s bound, checks it, and writes `index.html`, the App's static files and
`snapshot.js` (`window.WS_SNAPSHOT = {...}`). Framing change 1 measured that a module script from
`file://` is blocked by CORS while a classic script runs, so the front end is one classic script,
`app.js`, with no `import` and no `type="module"`, and uPlot is vendored as its IIFE build
(`uPlot.iife.min.js`, MIT). `load(route)` is the one seam: `fetch('/api/...')` in the App,
`window.WS_SNAPSHOT` in the export.

In the export, the integrity rule runs in the viewer's browser against the viewer's clock, so a
snapshot opened tomorrow shows `unknown: integrity as of <read_at>` on every call and ages computed
from now (S6); nothing frozen at build time says fresh. A fixed banner reads: "Static snapshot built
<built_at>. Live drill-down is not available here." The export lands in `presentation/snapshot/`.
Hosting it publicly is an outbound act the owner names.

## The App: stack and deployment

- **Server:** FastAPI on uvicorn in `app/ws_ui/`: `main.py`, `queries.py`, `source.py`,
  `integrity.py`, `models.py`, `links.py`. `requirements.txt` pins `fastapi`, `uvicorn`,
  `databricks-sdk`, `pydantic`.
- **Front end:** `app/static/index.html`, `app.js` (classic script), `style.css`, vendored
  `uPlot.iife.min.js`. Views: Outlook, with a Sources strip above the seven cards; History; Call
  (evidence, evolution, rationale, trace summary). The notice is in every view's footer.
- **Bundle, `resources/ui.yml`, keys unique across all resource types (review M1):**

| Key | Type | What |
|---|---|---|
| `ui_app` | `apps` | `name: ${var.app_prefix}weather-signal-ui` (`dev-` in `dev`, empty in `prod`; App names take no underscore and are 2 to 30 characters, measured r1); `source_code_path: ../app`; resources `sql-warehouse` `CAN_USE`, `ui-volume` `READ_VOLUME` on `gold.ui`, one `uc_securable` `TABLE` `SELECT` per view; `config.env` passes catalog, gold schema, experiment id |
| `ui_dashboard` | `dashboards` | `file_path: ../dashboards/weather_signal.lvdash.json`, `dataset_catalog`, `dataset_schema` from the target, `embed_credentials: false` |
| `ui_genie` | `genie_spaces` | `file_path: ../genie/space.json`, over `v_ui_calls`, `v_ui_index`, `v_ui_agent_runs`, `v_ui_sources` |
| `ui` | `volumes` | `gold.ui`; runner `WRITE_VOLUME` |
| `ui_snapshot` | `jobs` | as above |

  The foundation already has `pipelines.weather_signal`, `jobs.ingest`, `jobs.score`, `schemas.*`,
  `volumes.raw`, `ledger`, `seed` and `registered_models.cdw_signal`; none of these keys collide,
  which `test_bundle_validate.py` checks against both targets.
- **The 24 h stop.** The App is started on demand, 10 minutes before a demo: `apps start` measured
  135 s to compute, then a 502 for some seconds, then 200.

## The dashboard and Genie

Five pages now; the first is new (framing change 3), the others as round 1 with M3's colouring:
calls are coloured by `shown_action` and a `signal_only` row is plotted in the neutral "model signal"
colour, never as a call. Every page has the notice and the guard banner.

| Page | Widgets | Dataset SQL (unqualified; the bundle sets catalog and schema) |
|---|---|---|
| Sources | per source: last landed, landed in 24 h, bad envelopes; known-at of forecast and prices; expectations passed and failed in the last pipeline update | `SELECT * FROM v_ui_sources` |
| Outlook | counters (latest `as_of`, guard inputs, audit problems, last run outcome); the seven calls; forecast anomaly by date coloured by call, model signal neutral | `SELECT * FROM v_ui_status`; `SELECT target_date, horizon_days, signal_action, shown_action, coalesce(shown_action, 'no agent call') AS call, signal_confidence, forecast_anomaly_c, downgrade_reason, run_outcome, coalesce(audit_problem, 'none') AS audit FROM v_ui_outlook ORDER BY horizon_days` |
| History | as round 1 | as round 1, with `shown_action` null for `signal_only` |
| How calls firmed | as round 1 | as round 1 |
| Agent and integrity | as round 1; audit table shows the full `audit_problem` list | as round 1 |

The dashboard shows a guard state but not U2's render-time rule, since a dataset can't see when the
dashboard is viewed; it shows the raw guard inputs and `read_at`, labelled, and makes no `verified`
claim. Genie gets the same instruction text as round 1 plus: "a call is `shown_action`; a null
`shown_action` is no agent call; `signal_action` is the model's, not a call."

S8: a dashboard deployed by the bundle carries `catalog` and `schema` on each dataset, and its
unqualified query runs with them as context (measured this round). `test_dashboard_datasets.py`
therefore runs each query with the dataset's own `catalog` and `schema` read from the deployed
dashboard (`lakeview get`), not with a schema it substitutes itself.

## The Claude beat: Claude Code and MCP on the Mac

Owner decision 2026-11-17: on-demand Claude is Sonnet in Claude Code on the Mac, on the owner's
subscription, reading the `v_ui_*` views through UC functions or the managed MCP server, as a live
walkthrough beat. The App holds no Claude credential. The framing review's correction stands: an
in-App Explain button was blocked by the credential (the gateway's provider is relayed and stores
none), not by route or budget.

**What is available, measured.** UC functions work. The managed MCP server is not enabled on this
workspace: it is a Public Preview, every endpoint answers "not enabled", and no API was found to
enable it. Enabling it is one toggle in the workspace's Previews page, a workspace setting, so it is
the owner's call, put to him by the Lead.

**The design works either way.** The repository's project `.mcp.json` names one server,
`weather-signal`, in one of two forms:

| Form | When | Server | Identity |
|---|---|---|---|
| managed | the owner enables the preview | `https://<host>/api/2.0/mcp/functions/<catalog>/<prefix>gold`, the `fn_ui_*` functions and the foundation's three read functions as tools | the Claude Code user's Databricks OAuth (the owner) |
| local (default today) | otherwise | `weather-signal-mcp`, a stdio server in the wheel (`weather_signal.mcp`), four tools, each one fixed `SELECT * FROM gold.fn_ui_x(:p)` with bound parameters, through the Statement Execution API with the 15 s bound | the `weather-signal` CLI profile (the owner) |

The local server is measured: `initialize` and `tools/list` in 4.1 s, a tool call in 1.2 s returning
the function's rows. It needs the warehouse, so the beat shares the dashboard's exposure to a stall,
and the runbook checks `RUNNING` before it. Both forms read as the owner, who can write; the read-only
property of the beat comes from the tool surface (U1's last row), and a read-only viewer principal
would need an OAuth secret the owner has not issued. The README names that.

On screen: in Claude Code, `/mcp` shows `weather-signal` connected; the owner asks "Why did the agent
hold Thursday's call, and was the guard satisfied?"; Sonnet calls `fn_ui_calls` and `fn_ui_status`,
quotes the downgrade reason and rationale, and names the integrity state by the same words the App
uses. The prompt history setting the agent uses (`CLAUDE_CODE_SKIP_PROMPT_HISTORY`) does not apply;
this is the owner's own interactive session.

## Trace links (review M4)

`links.trace_url(trace_id, experiment_id, template)` returns a URL only when `trace_id` matches
`^tr-[0-9a-f]{32}$`, an experiment id is configured, and `WS_UI_TRACE_URL_TEMPLATE` is set. The
template is unset by default because neither candidate form is verified:
`/ml/experiments/{experiment_id}/traces?selectedEvaluationId={trace_id}` (round 1) and
`/ml/experiments/{experiment_id}/traces/{trace_id}` (review r1, from MLflow's skills repository).
Until someone opens one in a signed-in browser and sets the template, the Call view shows the trace
id with a copy control and "Open the experiment" (`databricks experimental open experiments <id>
--url` prints a verified experiment URL form for the template's prefix). A span id (16 hex), an
`untraced:` id or null renders "untraced". The trace summary (framing change 5) shows the agent's
tool use without the link, which is what the panel can see in the export.

## Warehouse

As round 1. The App's main pages and the export never wait on it. Live drill-down waits 15 s and
cancels. The dashboard, Genie and the Claude beat are shown only once `warehouses get` reports
`RUNNING`; the runbook starts it 45 minutes ahead. Nothing in ingest, score, agent or snapshot uses
it. Probes this round waited at most 50 s and left nothing queued.

## Grants

| Principal | Gets | From |
|---|---|---|
| App principal | `SELECT` on the six views; `READ VOLUME` on `gold.ui`; `CAN_USE` on the warehouse; `USE CATALOG` and `USE SCHEMA` added by the platform (measured r1) | App resources in the bundle only; round 1's `setup --app` fallback is cut (S2) |
| runner | `SELECT` on the views (via schema `gold`); `WRITE VOLUME` on `gold.ui`; `CAN_READ` on the agent's experiment | bundle |
| owner | owns views, functions, dashboard, Genie space, App; `EXECUTE` on `fn_ui_*` by ownership | deploy, `setup` |

## Failure semantics

Unknown authorizes no claim of integrity, no substitute data and no broader identity.

| # | Probe or act | Yes | No | Unknown | Mechanism |
|---|---|---|---|---|---|
| U-a | Snapshot file read | serve it | 404: snapshot routes 503 `no_snapshot` | timeout (5 s), 5xx, bad JSON, `sha256` or `schema` mismatch: last good copy in memory, its integrity recomputed at serve time (so past 75 minutes it is `unknown`), or 503 if none | Files API, checksum |
| U-b | Guard inputs read within 75 min of render | the U2 rule runs | `unknown: integrity as of <read_at>` | `read_at` missing: as no | `integrity.state`, `integrityState` |
| U-c | Live statement | `SUCCEEDED`: serve | `FAILED`: 500 with the error class; no retry as anyone else | `PENDING` at 15 s: cancelled, 503 `warehouse_unavailable` | Statement Execution API |
| U-d | Guard state | see U2's table | `held` | `guarded_tables` not 2, or inputs missing: `unknown: guard not set up` (S1) | U2 |
| U-d2 | Guard has read the call's commit | `post_verified_as_of > as_of` | `unknown: awaiting guard check` | `post_verified_as_of` null: as no | U2 (M2) |
| U-e | Audit for the key | no row: clear | every problem named, all copies shown | audit unreadable: every call `unknown` | `v_ui_calls.audit_problem` (change 6) |
| U-f | Agent row for the key | the agent's call | no row: "no agent call" with the reason from U3's table; the model's action labelled, neutral | no row and no run recorded: "no agent call: no run recorded"; never the model's action as the call (M3) | `v_ui_calls`, render time |
| U-g | Trace link | URL (template set, `tr-` id) | "untraced" | no template or no experiment id: id shown, no link | `links.trace_url` (M4) |
| U-g2 | Trace summary | tools in order | `unavailable: <reason>`, rendered "trace not in snapshot", never an empty tool list | search times out (60 s): the whole run's rows unavailable, the snapshot still written | snapshot job (change 5) |
| U-h | Request authenticated | serve, log the email | 401 (platform, measured) | header absent inside the App: 401 | `main.require_viewer` |
| U-i | Non-GET method | n/a | 405 | n/a | route table |
| U-j | Snapshot job: views read | build | fails: no write, previous file stays, owner emailed | hangs: `timeout_seconds` 900, as no | job task |
| U-k | Snapshot job: PUT | replaced whole (measured r1) | previous file stays | as no | Files API |
| U-k2 | Payload under 4 MB | write | run fails, previous file stays | n/a | builder |
| U-l | App compute up | serve | export | `apps start` past 10 min: export | runbook |
| U-m | Warehouse `RUNNING` before the dashboard, Genie or the Claude beat | show them | leave them out; App and export | state unreadable: as no | runbook |
| U-n | Source within twice its cadence | `ok` | `stale` | no row for a source in the cadence table: `not landed` | `ui.sources` (change 3) |
| U-o | MCP tool call | rows | `FAILED`: the tool returns the error class; Claude says it could not read | 15 s: cancelled, the tool returns `warehouse_unavailable` | `weather_signal.mcp` |

Every wait has a bound: 15 s live statement and MCP tool, 5 s snapshot read, 60 s trace search, 900 s
snapshot task, 60 s export download, 10 minutes for `apps start`, 45 minutes of warehouse lead.

## Alternatives considered

Round 1's list stands (`scratch/plan-r1.md`). New this round:

- **`verified` as soon as the agent writes (review M2 option b).** A guard post-check at the end of
  the agent's run; it needs the agent principal to read `ops`, which the foundation's grants deny by
  design. Rejected for the honest delay of U2.
- **Snapshot after the next check (M2 option c).** Every call in the snapshot could be judged, but the
  outlook would always be an hour old. The render-time rule shows the newest calls as awaiting and
  the previous hour's as verified, which says the same thing with fresher data.
- **One integrity implementation.** Python only would leave the export without a render-time rule; JS
  only would leave API consumers without a state. Two implementations, one fixture file.
- **An in-App Explain button.** Needs a Claude credential in the App (framing review); the owner chose
  Claude Code and MCP on the Mac.
- **Enabling the managed MCP preview from here.** No API was found, and it is a workspace setting;
  left to the owner. The local server keeps the beat working without it.
- **Genie's MCP endpoint for the beat.** It sits behind the same preview flag (expected; only the
  functions and SQL endpoints were probed), and it would put Databricks' model between Claude and the
  data.

## What this does not do

- No write path: no override, approval or annotation of a call.
- No Claude call from the App, and no Claude credential in it.
- No backtest page until the analysis stage writes a table.
- No access for anyone outside the workspace except through the export; publishing it is the
  owner's act.
- Genie's answers and Claude's answers in the beat are not checked against U2; the beat's claim is
  that Claude reads governed data through tools, not that its prose is right.
- The dashboard shows guard inputs, not U2's render-time state.
- The trace link stays off until its URL form is verified by hand.
- No end-to-end Claude Code run was made in this design round (it writes under `~/.claude`).

## Tests

Round 1's tests stand with these changes; the mutations list follows.

| Test | Layer | Mechanism, round 2 additions |
|---|---|---|
| `tests/unit/ui/test_queries_allowlist.py` | unit | also refuses a query naming a base table |
| `tests/unit/ui/test_integrity.py` | unit | every row of U2 from `tests/fixtures/integrity_cases.json`: `post_verified_as_of == as_of` is `awaiting guard check` (M2); `built_at` 100 minutes ago with clean inputs is `unknown` (M5, the reproducer's case); `guarded_tables` 0 is `unknown: guard not set up` (S1) |
| `tests/unit/ui/test_snapshot_builder.py` | unit | evidence is one row per (`target_date`, `horizon_days`) (S4); a 4 MB payload is refused; a duplicate with one `flip` carries `duplicate,flip` (change 6); trace summary present, and `unavailable` when the trace read fails (change 5); no age field in the payload (S6) |
| `tests/unit/ui/test_trace_link.py` | unit | a 16-hex span id gives no link (M4); no template gives no link; scheme added from `config.host` |
| `tests/unit/ui/test_sources.py` | unit | stale past twice the cadence; a cadence source with no row is `not landed` |
| `tests/unit/ui/test_export.py` | unit | `snapshot.js` assigns `window.WS_SNAPSHOT`; no file in the export contains `type="module"` or `import ` at statement start (change 1); download bound 60 s |
| `tests/unit/ui/test_dashboard_file.py` | unit | datasets read only `v_ui_*`; no dataset colours `signal_action` as a call |
| `tests/unit/mcp/test_mcp_tools.py` | unit | each tool's SQL is one `SELECT` over one `fn_ui_*` with bound parameters; the tool list is exactly four |
| `tests/spark/test_ui_views.py` | spark | a `signal_only` row has `shown_action` null (M3); `run_outcome` joins by `as_of`; `v_ui_sources` over fixture envelopes and events |
| `tests/app/test_payload_integrity.py` | app | integrity is recomputed at serve time from a cached payload: freeze the clock at `read_at + 80 min` and the state is `unknown` (M5) |
| `tests/contract/test_snapshot_contract.py` | contract | schema 2 both ways |
| `tests/ui/test_export_renders.py` | browser | builds the export from `integrity_cases.json`, loads `index.html` from `file://` in headless Chrome with `--dump-dom`, and asserts each card's badge text, the "no agent call" text, the notice and the static banner (framing change 2) |
| `tests/integration/ui/test_app_grants.py` | integration | reads the grants (the U1 set plus `USE CATALOG`, `USE SCHEMA`), and deploys a probe App `ws-ui-grants-probe` with the same resource list as `ui_app` whose one route runs, as its own principal, a view read (succeeds), a base-table read, a `CREATE TABLE` and an `INSERT` (each refused), then deletes it (S3; the shape the reviewer measured). The probe App is a second principal with the same grants, not the App's own |
| `tests/integration/ui/test_dashboard_datasets.py` | integration | runs each deployed dataset's query with the deployed `catalog` and `schema` (S8) |
| `tests/integration/ui/test_mcp_local.py` | integration | starts `weather-signal-mcp` over stdio on `dev`, lists four tools, calls `fn_ui_calls` and gets rows; skips with a reason when the warehouse is not `RUNNING` in 60 s, reported as not run |
| others | as round 1 | `test_ui_views_dev.py` pins `v_ui_sources` too; `test_bundle_validate.py` validates both targets with every key in "Bundle" |

Mutations, each saved as a patch, each expected to turn the named test red:

| Mutation | Test |
|---|---|
| a `POST` route | `test_routes_read_only` |
| `>=` for `>` in the guard comparison | `test_integrity` (M2) |
| drop the 75-minute bound | `test_integrity`, `test_payload_integrity` (M5) |
| `shown_action = coalesce(r.action, s.action)` | `test_ui_views` (M3) |
| `LEFT JOIN` for `FULL OUTER JOIN` | `test_ui_views` |
| `audit_problem = 'duplicate'` when copies > 1 | `test_snapshot_builder`, `test_ui_views` (change 6) |
| store `span_id` in a fixture and link it | `test_trace_link` (M4) |
| `type="module"` on the script tag | `test_export_renders`, `test_export` (change 1) |
| `integrityState` maps `unknown` to the verified badge | `test_export_renders` (change 2) |
| drop `on_wait_timeout=CANCEL` | `test_source_policy` |
| grant the App `SELECT` on `gold.recommendations` | `test_app_grants` |
| a fifth MCP tool with free SQL | `test_mcp_tools` |

## Verification, as commands

```sh
uv run pytest -q tests/unit/ui tests/unit/mcp tests/spark/test_ui_views.py tests/contract/test_snapshot_contract.py
uv venv .venv-app --python 3.11 && .venv-app/bin/pip install -r app/requirements.txt pytest httpx && .venv-app/bin/pytest -q tests/app
uv run pytest -q tests/ui            # headless Chrome from file://, macos-local
uv run ruff check . && uv run ruff format --check . && uv run mypy
databricks bundle validate -t dev && databricks bundle validate -t prod
databricks bundle deploy -t dev && databricks bundle run -t dev ui_app
uv run weather-signal --schema-prefix dev_ setup --runner <app-id> --agent <app-id>   # v_ui_*, fn_ui_*
databricks bundle run -t dev ui_snapshot
UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-sync pytest -q tests/integration/ui tests/integration/test_bundle_validate.py
uv run weather-signal ui-export --out presentation/snapshot && open presentation/snapshot/index.html
# once, by the Lead or the owner, in a signed-in browser: open both trace URL forms; set WS_UI_TRACE_URL_TEMPLATE to the one that opens
# once, by the owner: claude --model sonnet in the repo; /mcp shows weather-signal; ask the walkthrough's question
uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir <worktree> --base foundation
uv run --project ~/Developer/crews/developercrew developer gates test-layers --repo <worktree> --base foundation --plan <this file>
uv run --project ~/Developer/crews/developercrew developer gates fails-on-base --repo <worktree> --base foundation --head ui --setup "uv sync" --test-cmd "uv run pytest -q {file}"
```

## The 5-minute walkthrough

Before: the warehouse started at T-45 and `RUNNING` at T-10; the App started at T-10 and `/healthz`
200; the export built that morning, open in a tab; Claude Code open in the repository with `/mcp`
showing `weather-signal` connected. At T-10, read `/api/status`: if the previous hour's calls are not
`verified`, the banner's reason (open incident, guard not set up, inputs old) is what step 2 names
(framing change 7). The newest hour reads `awaiting guard check` by design, and step 2 says why.

1. **0:00, sources (App, Sources strip; or the dashboard's first page).** Open-Meteo and Alpha Vantage
   landed this hour, Yahoo's history as a backfill; every envelope hash-checked; the last pipeline
   update's expectations, passed and failed counts, through bronze, silver and gold.
2. **0:45, the outlook.** Seven cards. Each shows the agent's call, or "no agent call" and why, and the
   model signal beside it in grey. The newest hour says `awaiting guard check`: the guard reads the
   agent's write at the next :30, and the card won't say verified before it has. Open the previous
   hour's call for the same date to show `verified`. "Not investment advice" on every page.
3. **1:45, one call's evidence.** The index forecast against the 1991-2020 normal, when it became
   knowable, the last close and 5-day return, the model and version, the downgrade reason and
   rationale, and the trace summary: the tools Claude called, in order, with their durations.
4. **2:30, Claude on demand.** In Claude Code on Sonnet: "Why did the agent hold Thursday's call, and
   was the guard satisfied?" Claude calls `fn_ui_calls` and `fn_ui_status` through MCP and answers
   from governed data, in the App's own words for the integrity state. Nothing in the workspace holds
   a Claude credential.
5. **3:30, history and integrity.** CDW's close with every day's call, model signal in grey where the
   agent had not yet run; the dashboard's integrity page: run outcomes, routes, the audit view, and
   the App's grants (six views, nothing to write).
6. **4:30, the export.** The same pages from one folder, opened from a file, for the panel to keep.
   Close on the bundle: one `deploy` makes all of it.

If the warehouse is not `RUNNING` at T-10, steps 4 and 5's dashboard come out; step 5 uses the App's
runs view, and step 4 is shown from a recording made that morning, said as such.

## Design note for the product (`docs/ui.md`, written at build)

The views are the contract; the App reads them as a principal that can write nothing; the snapshot
makes the App and the export independent of the warehouse; integrity is computed when a call is
shown; only the agent's action is a call. It records the measured figures, the departures from
PLAN.md and the "does not do" list.

## What changes in `../../PLAN.md`

- "API and UI": FastAPI and one classic script instead of React; the dashboard with a Sources page, a
  Genie space, the snapshot job, the export as the panel's surface, and the Claude Code and MCP beat.
- "Cost": the App started on demand; one hourly serverless task.
- Stage 7 exit: the export opens from a file with the same pages, and the browser test passes; the
  MCP beat answered once on screen.
- Agent plan: `trace_id` is the root span's `trace_id`; the experiment grants the runner `CAN_READ`.

## Cleanup

Round 1's objects were deleted then (`scratch/plan-r1.md`, "Cleanup"). This round, on 2026-11-17,
each in `evidence/2026-11-17/ui-design-r2/cleanup.log`:

- schema `workspace.review_ui_r2_s` with function `fn_calls`: dropped `CASCADE`; no `review*` schema left.
- experiment `/Shared/review-ui-r2-exp` (id 1783123830776382) and its one trace: deleted,
  `lifecycle_stage: deleted`.
- dashboard `review-ui-r2-dash` from bundle `review-ui-r2-dash`: `bundle destroy`, dashboard `TRASHED`,
  no `.bundle/review-ui-r2-dash` left.
- the local MCP server ran only as a child of the probe client and exited with it; the token file the
  MCP probe read headers from was created mode 600 in the scratch folder and removed after each call.
- `apps list`, Genie spaces and dashboards hold nothing named `review*`. Nothing under `dev_*` was
  written. The warehouse was already `RUNNING`; every statement used a 50 s wait with `CANCEL`.

## Item map

| Item | Source | Where answered | Test or evidence |
|---|---|---|---|
| M1 key collision | review r1, repro r1 (reproduced) | "Bundle" table: `ui_app`, `ui_dashboard`, `ui_genie`, `ui`, `ui_snapshot`, checked against the foundation's keys | `test_bundle_validate.py` both targets |
| M2 `verified` before the guard reads the write | review r1, repro r1 (reproduced, 88 min timeline) | U2: strict `>`, `awaiting guard check`, the bound argument from agent A1c and A4; options b and c in "Alternatives" | `test_integrity.py`; mutation `>=` |
| M3 model action shown as the call | review r1, repro r1 (reproduced on the warehouse) | U3: `shown_action = r.action`; agent-side table; dashboard and Genie colouring | `test_ui_views.py`, `test_export_renders.py`; mutation `coalesce` |
| M4 span id as trace id; URL unverified | review r1, repro r1 (id reproduced; URL not rendered) | "Trace links": `tr-` regex, template off by default; agent change asked; `config.host` | `test_trace_link.py`; trace ids measured this round |
| M5 stale or cached snapshot `verified` | review r1, repro r1 (reproduced as a unit test) | U2 render-time rule with the 75-minute bound; U-a, U-b | `test_integrity.py`, `test_payload_integrity.py`, `test_export_renders.py` |
| S1 empty guard state | review r1 | U2 first row, U-d | `test_integrity.py` |
| S2 grants measured on a deployed App | review r1 | U1, "Grants": platform adds `USE CATALOG`, `USE SCHEMA`; fallback cut | `test_app_grants.py` |
| S3 acting as the App principal is possible | review r1 | `test_app_grants.py` deploys a probe App and acts as it; says it is a second principal | `test_app_grants.py` |
| S4 snapshot size | review r1, repro r1 (arithmetic reproduced) | "The snapshot": evidence one row per (date, horizon), about 0.5 MB expected, 4 MB refusal | `test_snapshot_builder.py` |
| S5 atomic replacement measured | review r1 | "The snapshot": measured; cache on `sha256` | review r1 `atomic-reads.py` |
| S6 frozen ages | review r1 | no age in views or payload; ages at render | `test_snapshot_builder.py`, `test_export_renders.py` |
| S7 evolution rows | review r1 | API table: last `as_of` per horizon, at most 7 | `test_snapshot_builder.py` |
| S8 deployed `dataset_schema` | review r1 | "The dashboard and Genie": measured; test reads the deployed dataset's context | `dashboard-dataset-schema.log`; `test_dashboard_datasets.py` |
| S9 walkthrough step 1 | review r1 | walkthrough step 2 says `awaiting guard check` and shows the previous hour verified | runbook |
| repro r1, M4 headless Chrome did not start | repro r1 | "Not measured": browser layer `macos-local`; framing measured Chrome on this Mac | `test_export_renders.py` |
| repro r1, S4 cannot build to size on `dev` | repro r1 | size stays expected; measured at build | `test_snapshot_job.py` |
| framing 1 `file://` module block | framing r1 (measured) | "The static export": one classic script, uPlot IIFE; the export is the panel's surface | `test_export.py`, `test_export_renders.py` |
| framing 2 no browser test | framing r1 | browser layer `tests/ui/test_export_renders.py` | mutations `type="module"`, `unknown` to verified |
| framing 3 sources not on screen | framing r1 | `v_ui_sources`, `/api/sources`, Sources strip and dashboard page, walkthrough 0:00 | `sources-query.log`; `test_sources.py`, `test_ui_views*.py` |
| framing 4 decision 6 and a Claude beat | framing r1; owner decision 2026-11-17 | "The Claude beat": `fn_ui_*`, `.mcp.json` managed or local, walkthrough 2:30; deferral's reason restated as the credential | `mcp-probe.log`, `mcp-local-stdio.log`; `test_mcp_tools.py`, `test_mcp_local.py` |
| framing 5 trace summary | framing r1 | "The snapshot", trace summaries; U-g2 | `trace-summary.log`; `test_snapshot_builder.py` |
| framing 6 duplicate hides a flip | framing r1 | `v_ui_calls` `audit` CTE keeps every problem | `test_ui_views.py`, `test_snapshot_builder.py` |
| framing 7 grey cards on the day | framing r1 | walkthrough T-10 check; M2 makes the newest hour `awaiting` by design and says so | runbook |
| framing: FastAPI and static accepted on change 1 | framing r1 | "What changes in PLAN.md" | `test_export_renders.py` |
| owner: "Claude Code + MCP on the Mac" | decisions.md 2026-11-17 | "The Claude beat"; App holds no Claude credential; managed MCP not enabled, measured; enabling the preview is the owner's | `mcp-probe.log` |
| snapshot minute (found this round) | agent plan A1c, A4 | snapshot at :15, not :02 | "The snapshot" |
