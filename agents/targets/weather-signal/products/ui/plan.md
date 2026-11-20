---
slug: ui
target: weather-signal
task: design
track: products
round: 4
written: 2026-11-17
previous: scratch/plan-r3.md (round 3), scratch/plan-r2.md, scratch/plan-r1.md
status: design, no code
repository: ~/Developer/tempstock/databricks/weather-signal (branch `ui`, worktree off `foundation`)
modules:
  - src/weather_signal/ui/ (views, UC functions, integrity rule, snapshot builder, export; in the wheel)
  - app/ (the Databricks App: FastAPI and a static front end; own requirements.txt; Python 3.11; own bundle app/databricks.yml)
  - src/weather_signal/mcp/ (the local MCP server, the beat's fallback; entry point `weather-signal-mcp`, wheel extra `mcp`)
  - tools/reader-token (prints the reader's bearer header for Claude Code's MCP config) and .claude/hooks/sql_gate.py (the PreToolUse fallback)
  - resources/ui.yml, dashboards/weather_signal.lvdash.json, genie/space.json, .mcp.json
python: "3.12 for the wheel (foundation pin); the App runs 3.11.18 (measured, review r1), so app/ targets >=3.11"
inputs:
  - archive/pre-sdlc/targets/weather-signal/PLAN.md ("Architecture", "API and UI", stage 7, "Cost")
  - 'state/decisions.md, 2026-11-17: "Outlook: 7 days"; "UI and history"; "On-demand Claude: Claude Code + MCP on the Mac"; "Managed MCP: owner enabled it"; "dbsql bound: Create the read-only principal"'
  - products/ui/review-design-r3.md (M1, impossible dates; should-fix list) and framing-r3.md (revise, changes 1 and 2)
  - products/ui/review-design-r2.md, repro-design-r2.md (M1 to M3 reproduced and binding; should-fix list)
  - products/ui/framing-r2.md (round 2, verdict revise)
  - the Lead's ruling, 2026-11-17: Apps run as their own service principal; the App goes in a bundle or target with no run_as
  - review-design-r1.md, repro-design-r1.md, framing.md (round 1; answered in round 2, rows kept in "Item map")
  - weather-signal-foundation 8265e9e: setup.py, setup_ddl.py, asof.py, guard/check.py, jobs.py, pipelines/weather_signal.py, ingest/, resources/*.yml
  - products/agent/plan.md round 6 ("Failure semantics" A1c and A4, "MLflow tracing")
  - evidence/2026-11-17/ui-design/ (round 1), ui-design-r2/ (round 2), ui-design-r3/ (this round)
context_brief: none written for this slug; the Databricks and MCP APIs it calls are listed in "Platform APIs called"
layers:
  - name: unit
    path: ["tests/unit/ui/test_*.py", "tests/unit/mcp/test_*.py"]
  - name: spark
    path: "tests/spark/test_ui_views.py"
  - name: app
    path: "tests/app/test_*.py"
  - name: contract
    path: "tests/contract/test_*.py"
  - name: browser
    path: "tests/ui/test_*.py"
  - name: integration
    path: "tests/integration/ui/test_*.py"
tests:
  - {name: tests/unit/ui/test_queries_allowlist.py, ci: [linux]}
  - {name: tests/unit/ui/test_integrity.py, ci: [linux]}
  - {name: tests/unit/ui/test_snapshot_builder.py, ci: [linux]}
  - {name: tests/unit/ui/test_evidence_cut.py, ci: [linux]}
  - {name: tests/unit/ui/test_trace_link.py, ci: [linux]}
  - {name: tests/unit/ui/test_sources.py, ci: [linux]}
  - {name: tests/unit/ui/test_export.py, ci: [linux]}
  - {name: tests/unit/ui/test_dashboard_file.py, ci: [linux]}
  - {name: tests/unit/mcp/test_mcp_tools.py, ci: [linux]}
  - {name: tests/unit/mcp/test_sql_gate.py, ci: [linux]}
  - {name: tests/unit/ui/test_wheel_contents.py, ci: [linux]}
  - {name: tests/spark/test_ui_views.py, ci: [linux]}
  - {name: tests/app/test_routes_read_only.py, ci: [linux]}
  - {name: tests/app/test_source_policy.py, ci: [linux]}
  - {name: tests/app/test_payload_integrity.py, ci: [linux]}
  - {name: tests/contract/test_snapshot_contract.py, ci: [linux]}
  - {name: tests/contract/test_integrity_js.py, ci: [linux]}
  - {name: tests/ui/test_export_renders.py, ci: [macos-local]}
  - {name: tests/integration/ui/test_ui_views_dev.py, ci: [macos-local]}
  - {name: tests/integration/ui/test_app_grants.py, ci: [macos-local]}
  - {name: tests/integration/ui/test_dashboard_datasets.py, ci: [macos-local]}
  - {name: tests/integration/ui/test_snapshot_job.py, ci: [macos-local]}
  - {name: tests/integration/ui/test_app_serves_dev.py, ci: [macos-local]}
  - {name: tests/integration/ui/test_mcp_local.py, ci: [macos-local]}
  - {name: tests/integration/ui/test_mcp_managed.py, ci: [macos-local]}
  - {name: tests/integration/test_bundle_validate.py, ci: [macos-local]}
---

# weather-signal ui: the read-only API, App, dashboard, export and Claude beat, round 4

Six views in `gold` are the only thing any surface reads: `v_ui_calls`, `v_ui_outlook`,
`v_ui_status`, `v_ui_index`, `v_ui_agent_runs` and `v_ui_sources`. They join each call to its model
signal, the agent's action and rationale, the audit view and the guard, so a call's integrity
travels with it. Five surfaces sit on them:

- the **static export**, one folder that opens from `file://` with no workspace, which is the
  panel's surface, since nobody outside the workspace can open anything else;
- one **Databricks App** serving a GET-only JSON API and the same pages, live inside the workspace,
  deployed from its own bundle because an App runs as its own service principal;
- an **AI/BI dashboard** and a **Genie space** on the warehouse, shown live when it is up;
- **Claude Code on the Mac**, on Sonnet and the owner's subscription, reading the views through the
  managed `system.ai.dbsql` MCP service (enabled by the owner on 2026-11-17, measured answering this
  round), with the repository's local MCP server as the fallback and as the one tool that hands
  Claude the integrity state already computed. The App holds no Claude credential.

An hourly job writes the App's payloads to one JSON file in a volume. It takes the warehouse out of
the App's path and is the export's data. The warehouse started in 16 s and 17 s in round 1, and it
has also sat in `STARTING` for 12 minutes, 300 s and twice for 20 to 40 minutes on this workspace
(foundation plan, measured by its reviewers and the Lead).

Round 4 answers review r3 (M1, impossible dates, and its should-fix list), framing r3's two changes
and the owner's decision to bound `dbsql` by a read-only principal, `weather-signal-reader`. The
principal and its secret are designed and their creation scripted below; this round did not create
them (see "The reader principal"). Every item from every round has a row in "Item map".

## The invariants

**U1. No surface the product deploys writes, and the Claude beat's write path is named.** The App's
principal holds `SELECT` on the six views, `READ VOLUME` on `gold.ui`, `CAN USE` on the warehouse,
and the `USE CATALOG` and `USE SCHEMA` the platform adds with them (measured, review r1 S2), and
nothing else. The API has no route but `GET`. Every statement the App or the local MCP server sends
is one of a fixed set of `SELECT`s with bound parameters.

| Part | Mechanism | What it does not stop |
|---|---|---|
| the App's identity cannot write | App resources in `app/databricks.yml`: one `uc_securable` `TABLE` `SELECT` per view (a view is accepted, measured r1), `READ_VOLUME` on `gold.ui`; no grant on any base table | an admin granting more; `test_app_grants.py` reads the grants and acts as a probe App's principal |
| the API cannot be asked to write | FastAPI routes are `GET` only; any other method is 405 | nothing beyond the App |
| a request cannot become arbitrary SQL | `ui.queries.SQL` and `mcp.tools.SQL` are dicts of constant strings; request values go in as named parameters; a unit test parses each string and refuses anything but one `SELECT` over `v_ui_*` or `fn_ui_*` | a bug in a constant string, which the same test reads |
| the local MCP server cannot write | five tools, each a fixed `SELECT * FROM gold.fn_ui_x(:p)`, authenticated as `weather-signal-reader` | its tool surface and the reader's grants both bound it |
| `system.ai.dbsql` runs as `weather-signal-reader` (framing r3 change 1, owner decision) | `.mcp.json` sends the reader's OAuth token, so `dbsql` acts with the reader's grants: `SELECT` on the six views, `EXECUTE` on the five `fn_ui_*`, `USE` on their schema and catalog, `CAN_USE` on the warehouse, `CAN_RUN` on the Genie space. Measured as the owner: `dbsql` writes as its caller (round 3, `CREATE TABLE` succeeded) | **two writes the reader still holds, measured this round from grants:** the workspace users group (`users`) holds `CREATE TABLE`, `CREATE FUNCTION`, `CREATE VOLUME`, `CREATE MODEL` and `CREATE MATERIALIZED VIEW` on `workspace.default`, and every service principal inherits it (the runner and the agent show all five as effective). So the reader could create objects in `workspace.default`. Closing it is a revoke from `users` on `workspace.default`, which touches every identity and is the owner's. The second is `account users`' `EXECUTE` on all of `system.ai` (below), which needs no fix since each service acts with the caller's grants (expected, measured only for `dbsql` as the owner) |
| fallback when the gateway refuses the reader's token | a `PreToolUse` hook in `.claude/settings.json` (`.claude/hooks/sql_gate.py`) denies `execute_sql` unless the statement parses, with sqlglot's Databricks dialect, as one `SELECT`, `WITH ... SELECT` or set operation containing no write node. Measured on a model: 15 of 15 cases right, including two statements in one string, a comment-hidden `DELETE`, `CREATE TABLE AS SELECT`, `MERGE`, `GRANT`, `CALL`, `OPTIMIZE` and `SET` | weaker than identity: it parses the model's text, so a `SELECT` that calls a function with side effects passes, and a parser gap is a write. It also runs with the reader in place, as a second control |
| inherited from `account users` (framing r3 change 2) | every principal, including the App's, the agent's, the runner and the reader, holds `EXECUTE`, `SELECT`, `READ VOLUME` and `USE SCHEMA` on `system.ai` (measured, `SHOW GRANTS ON SCHEMA system.ai`) and so may call `dbsql`, `genie_one_mcp` and the other nine services | no code path in the App or agent calls them; `dbsql` acts with the caller's own grants, so for these principals it reaches only the SQL they can already run (expected; `test_app_grants.py` measures it for the probe App). Revoking it, if the platform allows that on `system.ai`, is the owner's. The effective-permissions API refuses `system.ai` to the owner ("does not have READ METADATA"), so the test reads `SHOW GRANTS` there |

**U2. A call is never shown without its integrity state, and that state is computed when the call is
shown.** Every call row carries the inputs (`audit_problem`, `written_at`, the guard's
`open_incident`, `post_verified_as_of` and `guarded_tables`, and `read_at`, when they were read). One
rule, `integrity.state(row, now)`, derives the state. It is implemented twice, in Python
(`weather_signal.ui.integrity`, used by the API, the snapshot builder and the local MCP server) and
in the page's script (`integrityState`, for the export), and both run every case in
`tests/fixtures/integrity_cases.json`.

| State | Rule, in order |
|---|---|
| `unknown: guard not set up` | `guarded_tables` is not 2, or `open_incident` is missing |
| `held` | `open_incident` true |
| `flagged` | `audit_problem` non-null, every problem named |
| `unknown: integrity unreadable` | `now`, `read_at` or `as_of` missing or unparsable, or `written_at` or `post_verified_as_of` present and unparsable, or `audit_problem` neither null, a string nor a list of strings. A timestamp parses only as ISO 8601 with `Z` or an offset of at most 18 hours, hour 00 to 23, minute and second 00 to 59, and a real calendar date: Python catches `fromisoformat`'s `ValueError`, and JS re-derives the wall-clock fields from the parsed instant in the input's own offset and refuses a mismatch, since V8 rolls Feb 30 into Mar 2 (review r3 M1). `24:00` is unparsable in both. A naive string is unparsable |
| `unknown: integrity as of <read_at>` | `now - read_at` over 75 minutes, or under minus 5 minutes (a `read_at` in the viewer's future, review r2 M3) |
| `unknown: awaiting guard check` | `post_verified_as_of` null, or not after `coalesce(written_at, as_of)` |
| `verified` | otherwise |

`flagged` needs a non-empty string or list; `null`, `""` and `[]` are no problem in both languages
(review r3: `[]` was truthy in JS and falsy in Python).

Measured in round 4 on the fixture's 34 cases (round 3's 23 plus month 13, Feb 30 on `read_at` and
on `post_verified_as_of`, hour 24, second 60, offset `+25:00`, a valid `+02:00` offset, and four
`audit_problem` shapes): Python and JS agree case by case, JS under `TZ=UTC` and `TZ=Asia/Tokyo`
(`ui-design-r4/integrity-r4.log`). Removing the JS round-trip turns the two Feb 30 cases red;
narrowing Python's catch lets the `ValueError` escape. Round 3's mutations still hold: dropping the
future-skew bound turns two red in each language. A viewer clock rewound by under 5 minutes still
reads `verified` within the skew allowance; the export header says so (review r3 should-fix).

`verified` compares `post_verified_as_of` with `written_at` (review r2 should-fix), so the rule no
longer leans on the agent plan's bounds. The guard's post-check for `as_of` X starts after X and
reads each guarded table through its latest version; a write with `written_at` before X committed
before the check read it, given the score job's refresh and score tasks run between X and the check
(foundation `jobs.yml`). A signal with no agent row uses its own `as_of`. The agent's bounds (start by
Y + 20, deadline 1260 s, agent A1c and A4) still say when that happens: a call written at Y + 41 at
the latest is checked at Y + 60. So the newest outlook is `awaiting guard check` until the next
check, and the `:15` snapshot shows the previous hour's outlook `verified` (see "The snapshot",
measured on the foundation's grid). Option (b) in review r1, a guard check at the end of the agent's
run, needs the agent principal to read `ops`, which the foundation denies by design.

On `dev` the guard view returns `open_incident = false`, `post_verified_as_of` null and 2 tables
(measured r1, again this round through `fn_ui_status`), so every call renders `awaiting guard check`
until a score job runs there.

**U3. A call is shown as it was made, and only the agent's action is a call.** As round 2: history
is the rows as written; `shown_action` is the agent's action only; a signal with no agent row renders
"no agent call" with the reason, the model's action beside it, labelled "model signal", in a neutral
colour; the outlook is the latest `as_of`'s rows; duplicates show every copy and every problem.

| Agent side of a call | Rendered as | From |
|---|---|---|
| agent row present | the agent's action, its downgrade reason and rationale | `v_ui_calls.source = 'agent'` |
| no row, `as_of` under 41 minutes old at render | "awaiting agent (runs at :40)" | render time |
| no row, `agent_runs` has the hour with an outcome other than `ok` | "no agent call: `<outcome>`" | `v_ui_calls.run_outcome` |
| no row, no run recorded for the hour | "no agent call: no run recorded" | the same, null |

## What was measured

Rounds 1 and 2 stand (`scratch/plan-r1.md`, `scratch/plan-r2.md`; evidence in
`evidence/2026-11-17/ui-design/` and `ui-design-r2/`). Reviews and reproductions measured more, cited
in "Item map". This round, profile `weather-signal`, warehouse already `RUNNING`, every statement a
50 s wait with `CANCEL`, evidence in `evidence/2026-11-17/ui-design-r3/`:

| Probe | Result | File |
|---|---|---|
| `system.ai.dbsql` at `https://<host>/ai-gateway/mcp-services/system.ai.dbsql` with the CLI profile's OAuth token | `initialize` 0.75 s: server `dbsql`, tools `execute_sql` and `poll_sql_result`, which runs "on the caller's default warehouse" unless one is selected | `managed-mcp.log` |
| `execute_sql` on `fn_ui_status()` and `fn_ui_calls(DATE ...)` (throwaway functions over `dev_gold`), warm warehouse | 2.0 s and 1.4 s, `SUCCEEDED`; rows come back as typed arrays with ISO `Z` timestamps; no integrity state, since the service returns what SQL returns | `managed-mcp.log` |
| `execute_sql` with `CREATE TABLE` in the throwaway schema | `SUCCEEDED`, 4.7 s; the table existed after (`SHOW TABLES`). It writes as the caller | `managed-dbsql-write.log` |
| `system.ai.genie_one_mcp` `tools/list` | 0.76 s; `genie_ask` and `genie_poll_response`, asking Genie in natural language with a deep link back | `managed-mcp.log` |
| The older endpoints `/api/2.0/mcp/functions/<catalog>/<schema>` and `/api/2.0/mcp/sql` | still -32602 "managed MCP servers are not enabled"; the gateway form for a UC schema is refused as needing `{catalog}.{schema}.{leaf}`. The UC functions endpoint does not answer; `dbsql` is the managed path | `managed-mcp.log` |
| Local stdio MCP server whose `calls` tool joins `fn_ui_status` and applies `integrity.state` at call time | start, `initialize` and `tools/list` 6.6 s; `calls` 2.7 s (two statements), returning the `dev` row with `integrity: awaiting` (`post_verified_as_of` null); a `target_date` of `x'; DROP` comes back `FAILED`, bound as a `DATE` | `mcp-local-r3.log`, `mcp-server.py` |
| The round 3 `v_ui_sources` SQL (exactly the view body below, schemas substituted) on `dev` | 3.8 s, 15 rows; two envelope sources, four freshness rows, the last update `COMPLETED`, seven datasets' expectations with `prices_daily` checking 100 rows, not 500 | `v_ui_sources.sql`, `sources-r3.log` |
| The evidence cut on the foundation's own `asof.decision_day`, `horizons` and `target_date`, every latest `as_of` of one day, P 24 and 30 | the previous hour's call for an outlook card's date is in the cut for 167 of 168 cards (P 24) and 162 of 163 (P 30); the miss is the date that first appears at horizon 6 on a new decision day; 237 to 245 evidence rows | `cut_model.py`, `cut-model.log` |
| The main bundle (foundation 8265e9e plus `resources/ui.yml` with volume, dashboard, Genie space, snapshot job) | `bundle validate` OK on `dev` and on `prod` with its `run_as`; Genie `file_path` is read into `serialized_space` | `validate-main.log`, `ui.yml` |
| `app/databricks.yml`, a bundle with only `ui_app`, no `run_as`, `app_prefix` declared | `bundle validate` OK on `dev` (`dev-weather-signal-ui`) and, while the target existed, `prod` (`weather-signal-ui`); the main bundle still validates with it nested. Since bce323e the App bundle has no `prod` target (build r2 S1), so only `dev` validates | `validate-app.log`, `app-databricks.yml` |
| The export's script from `file://` in headless Chrome, with a clock seam and hash routing | route `#/outlook` set and rendered; 23 fixture cards, 0 mismatches with the seam; mutation "stale renders verified" 4 mismatches; without the seam, on the real clock, 10 | `browser-seam.log` |

Not measured, and why:

- **A cold `dbsql` call.** Another client was running statements on the one warehouse during this
  round (query history), so I did not stop it to time a cold start. A cold call is round 1's 16 to
  17 s start plus about 2 s, or a stall of 12 to 40 minutes; the runbook warms the warehouse at T-45
  and checks it at T-10 by making the beat's first `dbsql` call. The Lead can measure a cold call on
  a quiet warehouse with `tests/integration/ui/test_mcp_managed.py --cold`.
- **Claude Code with either server.** One Claude Code session writes under `~/.claude`, which the
  brief rules out. The two servers are measured; the Claude half is expected from Claude Code's
  documented `.mcp.json`. The owner runs it once ("Verification").
- **A gateway policy that disables `dbsql` writes.** Named by the service's own instructions; not
  found or set, and it is the owner's setting.
- **The trace URL form.** Still needs a signed-in browser, which the guard denies this role.

Round 4, same limits, evidence in `evidence/2026-11-17/ui-design-r4/`:

| Probe | Result | File |
|---|---|---|
| The integrity fixture, 34 cases, Python and JS (UTC, Tokyo), with two mutations | 0 mismatches each; equal case by case; mutations red as stated in U2 | `integrity-r4.log`, `integrity_cases.json`, `integrity.py`, `integrity.js` |
| `SHOW GRANTS` on `system.ai`, `workspace.default`, catalog `workspace` | `account users`: `EXECUTE`, `SELECT`, `READ VOLUME`, `USE SCHEMA` on `system.ai`; workspace `users`: five `CREATE` privileges and `USE SCHEMA` on `workspace.default` | `grants-effective.log` |
| Effective permissions of the runner and the agent principal | both effective on `workspace.default`: `CREATE_TABLE`, `CREATE_FUNCTION`, `CREATE_VOLUME`, `CREATE_MODEL`, `CREATE_MATERIALIZED_VIEW`, `USE_SCHEMA`, from the `users` group; on `system.ai` the API refuses the owner for lack of `READ METADATA` | `grants-effective.log` |
| `app/databricks.yml` with all six view resources (review r3 should-fix) | `bundle validate` OK on `dev` and, while the target existed, `prod`, no `run_as`, eight resources; since bce323e only `dev` (build r2 S1) | `validate-app-r4.log`, `app-databricks.yml` |
| The `PreToolUse` gate's classifier, sqlglot 30.33.0 | 15 of 15 cases right | `sql_gate.py`, `sql-gate.log` |
| A cold `dbsql` call (review r3, the reviewer's measurement) | `initialize` 0.6 s, `execute_sql` `SELECT 1` 4.8 s from `STOPPED`, warehouse `RUNNING` after | review-design-r3.md |

Not done in round 4: creating `weather-signal-reader`, its OAuth secret and the keychain item, and so
every probe that needs its token (the gateway accepting it, a view read succeeding, `CREATE TABLE`
and `INSERT` refused in `workspace.default` and a throwaway schema). The brief to do it came from the
coordinating agent and the owner's ruling is recorded in `state/decisions.md`; minting an identity and
a credential is an act I take only on the owner's word in the session or through the permission
prompt, neither of which I had. The commands are in "The reader principal", ready for the Lead to
run with the owner, or to hand back to me with that approval. Expected from the grants measured
above: the view read succeeds, `CREATE TABLE` in the throwaway schema is refused, and `CREATE TABLE`
in `workspace.default` **succeeds** unless the owner revokes the `users` grant first.

## Dependencies and changes asked of other slugs

- Foundation, as built at 8265e9e: the tables and views listed in round 1, plus `bronze.raw_envelopes`,
  `silver.forecast_hourly.known_at`, `silver.prices_daily.known_at`, `gold.forecast_index.known_at`,
  `gold.temp_index_daily.date` and `ops.pipeline_events`, which only the owner-owned view reads.
- **Agent, change asked (review r1 M4):** `trace_id` on each row is the root span's `span.trace_id`.
  The agent's `written_at` is the instant before the write; U2 relies on it being set on every row,
  which the agent plan has.
- **Agent bundle:** the experiment grants the runner `CAN_READ`, for trace summaries.
- **Owner:** creating `weather-signal-reader` and its secret (decided; run by the Lead with him, or
  approved to me); revoking the `users` group's `CREATE` on `workspace.default`, which otherwise lets
  the reader write there. The `dbsql_policy` with `disallow_writes` needs `MANAGE` on the service and
  the Service Policies preview (review r3, measured); with the reader in place it is optional.
- **Agent slug:** carry the same effective-grants row for `weather-signal-agent` (it holds the
  `workspace.default` `CREATE`s and `system.ai` `EXECUTE`, measured); not this plan's to change.
- History: most history is "model signal" with no agent call (U3), since recommendations start at the
  agent's first live hour.

## The views and functions (`src/weather_signal/ui/views.py`)

Created by `setup` after the foundation's views, owned by the owner. `v_ui_calls`, `v_ui_outlook`,
`v_ui_index` and `v_ui_agent_runs` are as round 2 (`scratch/plan-r2.md`), with `written_at` already on
each call row. `v_ui_status` is as round 2, with `read_at` emitted by the snapshot builder as ISO with
`Z`. `v_ui_sources` is rewritten (framing r2, review r2 should-fix); this is the SQL that ran on `dev`:

```sql
CREATE OR REPLACE VIEW {gold}.v_ui_sources AS
WITH env AS (
  SELECT source, max(fetched_at) AS last_fetched_at,
         count_if(fetched_at > current_timestamp() - INTERVAL 24 HOURS) AS landed_24h,
         count_if(NOT coalesce(sha_ok, false) OR coalesce(http_status, 0) <> 200) AS bad_kept
  FROM {bronze}.raw_envelopes GROUP BY source),
fresh AS (
  SELECT 'silver' AS layer, 'forecast_hourly' AS dataset, max(known_at) AS at FROM {silver}.forecast_hourly
  UNION ALL SELECT 'silver', 'prices_daily', max(known_at) FROM {silver}.prices_daily
  UNION ALL SELECT 'gold', 'forecast_index', max(known_at) FROM {gold}.forecast_index
  UNION ALL SELECT 'gold', 'temp_index_daily', CAST(max(date) AS TIMESTAMP) FROM {gold}.temp_index_daily),
upd AS (
  SELECT max_by(origin.update_id, timestamp) AS update_id FROM {ops}.pipeline_events
  WHERE event_type = 'update_progress'),
upd_state AS (
  SELECT max_by(details:update_progress.state::string, timestamp) AS state, max(timestamp) AS at
  FROM {ops}.pipeline_events
  WHERE event_type = 'update_progress' AND origin.update_id = (SELECT update_id FROM upd)),
per_exp AS (
  SELECT element_at(split(e.dataset, '[.]'), -1) AS dataset, e.name,
         sum(e.passed_records) AS passed, sum(e.failed_records) AS failed
  FROM {ops}.pipeline_events p,
       LATERAL explode(from_json(p.details:flow_progress.data_quality.expectations::string,
         'array<struct<name:string,dataset:string,passed_records:bigint,failed_records:bigint>>')) AS t(e)
  WHERE p.event_type = 'flow_progress' AND p.origin.update_id = (SELECT update_id FROM upd)
  GROUP BY 1, 2),
per_ds AS (
  SELECT dataset, max(passed + failed) AS rows_checked, sum(failed) AS violations,
         count(*) AS expectations FROM per_exp GROUP BY dataset)
SELECT 'source' AS kind, 'bronze' AS layer, source AS name, last_fetched_at AS at,
       landed_24h AS n, bad_kept AS n_bad, CAST(NULL AS STRING) AS state FROM env
UNION ALL SELECT 'fresh', layer, dataset, at, NULL, NULL, NULL FROM fresh
UNION ALL SELECT 'update', 'pipeline', 'last_update', at, NULL, NULL, state FROM upd_state
UNION ALL SELECT 'expectations', CASE WHEN d.dataset = 'raw_envelopes' THEN 'bronze' ELSE 'silver' END,
       d.dataset, u.at, d.rows_checked, d.violations, u.state
FROM per_ds d CROSS JOIN upd_state u
```

What changed and why:

- **Overcount.** Each expectation reports the same rows, so round 2's sum gave `prices_daily` 500
  passed for 100 rows. Now `rows_checked` is the largest count over one dataset's expectations and
  `violations` sums failures per expectation (a row failing two counts twice, labelled "violations").
  Measured: 100.
- **Update state.** Every expectation row carries the update's last state; the strip shows
  "pipeline update `<state>`" and no clean claim unless it is `COMPLETED`.
- **Gold.** The pipeline declares no expectation on a gold table (`pipelines/weather_signal.py`), so
  gold is shown by freshness only, and the walkthrough no longer says expectations run "through gold".
- **Names.** Expectation datasets come back catalog-qualified; the view keeps the last part.
- **Null `sha_ok`.** Counted bad. The pipeline already drops envelopes failing `sha_ok` or `http_200`
  (`expect_all_or_drop`), so `bad_kept` should stay 0 and the drops show as `raw_envelopes`
  violations.

`ui.sources.CADENCE` is keyed by the foundation's own `source` strings (`ingest/job.py`,
`ingest/backfill.py`, `ingest/history.py`): `alphavantage` 1 h, `open-meteo-previous-runs` 1 h,
`open-meteo-era5` 24 h, `yahoo` none ("backfill, `<date>`"). A source past twice its cadence renders
`stale`; a `CADENCE` key with no row renders `not landed`; a row with no `CADENCE` key renders
`unlabelled source`, never hidden. `test_ui_views_dev.py` asserts every `source` in `dev`'s
`raw_envelopes` is a `CADENCE` key; on `dev` today that is `alphavantage` and
`open-meteo-previous-runs` (measured).

**UC functions** (review r2 M1, framing r2 change 4), in `gold`, `RETURNS TABLE`, owner-owned, each a
`SELECT` over one view with a comment Claude reads: `fn_ui_outlook()`, `fn_ui_calls(target_date
DATE)`, `fn_ui_runs(hours INT)`, `fn_ui_sources()` and **`fn_ui_status()`**, which returns
`open_incident`, `post_verified_as_of`, `guarded_tables` and `read_at` (`current_timestamp()`), the
inputs U2 reads. Measured on throwaways over `dev_gold`: `fn_ui_status()` returned `false`, null, 2
and the read time, through the warehouse and through `dbsql`.

The review's alternative, computing the state once in SQL, was considered and left: SQL can't see
when the export is opened, so the browser needs the rule anyway, and a SQL copy would be a third
implementation. SQL returns inputs; Python and JS compute the state; both share one fixture.

## The API contract

As round 2 (`scratch/plan-r2.md`): `GET` routes `/api/status`, `/api/sources`, `/api/outlook`,
`/api/calls`, `/api/calls/{target_date}/evolution`, `/api/calls/{as_of}/{target_date}`, `/api/index`,
`/api/runs` and `/healthz`, with the same envelope, pydantic validation, identity (the App's own
service principal) and auth. Changes:

- every timestamp in a response is ISO 8601 with `Z` (review r2: a naive string parses as local time
  in JS);
- each call carries `integrity` computed at serve time and `integrity_at_read`, the same rule with
  `now = read_at` (framing r2 change 7), labelled "at snapshot, `<read_at>`";
- `/api/calls/{as_of}/{target_date}` serves the previous outlook from the snapshot (see "The snapshot"),
  so the walkthrough's step 2 never waits on the warehouse.

**Platform APIs called:** the Statement Execution API (`execute_statement`, 15 s, `CANCEL`), the Files
API for the snapshot, `WorkspaceClient().config.host` for links; the snapshot job calls
`mlflow.search_traces`; the local MCP server uses `mcp` 1.x (`mcp<2`) over stdio.

## The snapshot

A job in the main bundle, key `ui_snapshot`, one wheel task `weather-signal-ui-snapshot` on
serverless environment 4 as the runner, at minute 15 (`0 15 * * * ?` UTC), after the agent's latest
end (:11 for a late start). Paused in `dev`. It reads the six views with Spark SQL, adds trace
summaries, builds the payloads and writes `/Volumes/<catalog>/<prefix>gold/ui/snapshot.json`:
`{"schema": 3, "built_at", "read_at", "sha256", "payload": {...}}`.

- **Evidence cut (review r2 M2).** Every row of the latest two `as_of` values (the outlook and the
  previous outlook), plus the last `as_of` per (`target_date`, `horizon_days`) for target dates in
  the last 30 days. Measured on the foundation's grid and horizon rules, every latest `as_of` of a
  day: the previous hour's call for an outlook card's date is in the cut for 167 of 168 cards
  (P 24) and 162 of 163 (P 30). The one miss each time is a date that first appears at horizon 6
  when the decision day rolls, which has no previous-hour call to show. 237 to 245 evidence rows.
- **Which of those are `verified` at the `:15` snapshot.** The check for the latest `as_of` X has run
  (score at X, check after), so `post_verified_as_of` is X; the previous outlook's calls were written
  by X - 60 + 41 at the latest, before X, so they are `verified` while the newest are `awaiting guard
  check`. The model gives 167 of 167; that is the U2 arithmetic run over the grid, not a measured
  payload. Between X + 30 (the next score) and the next snapshot the App still serves the X snapshot.
- **Size.** Review r2 modelled 766 KB (evidence 539 KB) for round 2's cut; adding one outlook of 7
  rows changes little. Over 4 MB the builder drops evidence older than 7 days, then rationales older
  than 7 days, and writes, logging what it dropped; it fails only if the payload without evidence is
  still over 4 MB (review r2 should-fix).
- **Atomic replacement** as round 2 (measured by review r1: 39 reads, none torn); the App caches on
  `sha256`.
- **Trace summaries, carried forward (framing r2 change 5).** The builder reads the previous
  `snapshot.json`, keeps every summary whose trace id is still in the cut, and calls
  `mlflow.search_traces` only for trace ids it has not summarised, filtered on those ids and bounded
  to 60 s. Traces don't change once written. In steady state that is the last hour's runs, one
  search; the first build after a fresh deploy searches 30 days and may hit the bound, which marks
  those rows `unavailable` and the next build retries them. An `unavailable` summary is retried on
  every build for 24 hours after its `written_at`, then kept with its reason and not searched again
  (review r3 should-fix). Measured cost so far: 8.1 s for one trace
  (round 2); the per-hour cost is expected, not measured.
- **Dependencies.** `mlflow-skinny` is in the snapshot job's environment spec, not the wheel's core;
  `mcp<2` is the wheel extra `mcp`, installed only on the Mac (review r2 should-fix).
- The builder (`weather_signal.ui.snapshot.build(rows, traces, previous, now) -> dict`) is pure.

## The static export: the panel's surface

`weather-signal ui-export --out <dir>` downloads `snapshot.json` with a 60 s bound, checks it, and
writes `index.html`, the static files and `snapshot.js` (`window.WS_SNAPSHOT = {...}`). One classic
script, `app.js`, no `import`, uPlot's IIFE build vendored; `load(route)` reads `fetch('/api/...')`
in the App and `window.WS_SNAPSHOT` in the export.

- **Routing is by hash** (`#/outlook`, `#/call/<as_of>/<date>`). `pushState` with a path throws
  `SecurityError` on `file://` (measured, review r2); setting `location.hash` and rendering on
  `hashchange` worked from `file://` (measured this round).
- **The clock has one seam.** `app.js` reads now through `wsNow()`, which returns `window.WS_NOW` when
  set and `new Date()` otherwise; production never sets it. The browser test sets it.
- **Two states per call (framing r2 change 7).** The badge is the state now, which for a kept export
  is `unknown: integrity as of <read_at>` once 75 minutes pass. Beside it, in smaller type, is the
  state at `read_at`, labelled "at snapshot, 08:15 UTC: verified". That is a claim about the past,
  which U2 permits; it never colours the badge.
- **Escaping.** Every value from the payload, rationale included, is set with `textContent`; no
  `innerHTML` takes data. The hash is decoded once with `decodeURIComponent` and matched against the
  route patterns; anything else routes to `#/outlook` (review r3 should-fix).
- **The header says so:** "Static snapshot built `<built_at>`. Integrity is shown as of the snapshot;
  after 75 minutes the live state is unknown. Live drill-down is not available here." Its small
  print adds that a viewer clock up to 5 minutes behind the snapshot is tolerated (review r3).

## The App: stack and deployment

- **Server and front end** as round 2: FastAPI in `app/ws_ui/`, `app.js` classic, `uPlot.iife.min.js`.
- **Two bundles (the Lead's ruling).** The foundation's `prod` target sets `run_as` to the runner, and
  an App can't take a `run_as` other than its owner (reproduced, repro r2). So the App lives in its own
  bundle, `app/databricks.yml`, with no `run_as` in any target; everything else of this slug joins
  the main bundle's `resources/ui.yml`. Measured: the main bundle validates on `dev` and `prod` with
  the ui resources, and the App bundle validates on both, with the App bundle nested in the
  repository.

| Bundle | Key | Type | What |
|---|---|---|---|
| main | `ui` | `volumes` | `gold.ui`; runner `READ_VOLUME`, `WRITE_VOLUME`; `lifecycle: {prevent_destroy: true}` in `prod`, as the foundation's volumes (review r3 should-fix) |
| main | `ui_dashboard` | `dashboards` | `file_path`, `dataset_catalog`, `dataset_schema` from the target, `embed_credentials: false` |
| main | `ui_genie` | `genie_spaces` | `file_path: ../genie/space.json` (read into `serialized_space`, measured) |
| main | `ui_snapshot` | `jobs` | as "The snapshot" |
| app | `ui_app` | `apps` | `name: ${var.app_prefix}weather-signal-ui`; `app_prefix` declared as a variable, `dev-` in `dev`, empty by default; no `prod` target until the prod App is created (build r2 S1); resources `sql-warehouse` `CAN_USE`, `ui-volume` `READ_VOLUME`, one `TABLE` `SELECT` per view, all six (validated r4); no `run_as` |

  The App bundle reads the volume and views the main bundle and `setup` create, so it deploys second.
  It declares `catalog`, `schema_prefix`, `app_prefix` and `warehouse_id` itself, which duplicates
  two of the main bundle's variables; `test_bundle_validate.py` checks they agree per target.
- **Per-target App grants (build r2 S1).** The prod App's grants go into the main bundle's prod
  variables when the prod App is created: add the App bundle's `prod` target, deploy it, put its
  principal (`ui_app_prod`) in `targets.prod.variables.gold_grants` and `ui_volume_grants`, then deploy
  the main bundle to prod. Until then the App bundle has no `prod` target, and
  `test_app_grants_bundle.py` fails for any App target whose principal those lists omit.
- **What the App ships (review r3 should-fix).** The App bundle's `source_code_path` is `app/`, so
  `app/static/` and `app/ws_ui/` upload as files; the App needs no wheel. The one shared module,
  `integrity.py`, has its canonical copy in `app/ws_ui/integrity.py`, dependency-free; the wheel
  includes it as `weather_signal/ui/integrity.py` through hatch `force-include`, and
  `test_wheel_contents.py` builds the wheel and asserts the two are byte-identical (expected, not built
  this round).
- **The 24 h stop.** The App is started on demand, 10 minutes before a demo (`apps start` measured
  135 s, then a 502 for some seconds, then 200).

## The dashboard and Genie

As round 2: five pages, Sources first, calls coloured by `shown_action`, model signal neutral, every
dataset query unqualified with catalog and schema from the bundle (measured r2). The Sources page now
shows the update state and, for gold, freshness only. The dashboard shows guard inputs and `read_at`,
labelled, and makes no `verified` claim, since a dataset can't see when it is viewed.

## The Claude beat: Claude Code and MCP on the Mac

Owner decisions of 2026-11-17: Sonnet in Claude Code on the subscription reads the views as a live
walkthrough beat; the owner enabled managed MCP; the Lead picked `system.ai.dbsql`, optionally
`system.ai.genie_one_mcp`, and nothing else from the eleven services listed. The App holds no Claude
credential.

The repository's `.mcp.json` names three servers and no others, all as `weather-signal-reader`:

| Server | Transport | Tools | Identity | Role in the beat |
|---|---|---|---|---|
| `databricks-sql` | HTTP, `https://<host>/ai-gateway/mcp-services/system.ai.dbsql`; `headersHelper: tools/reader-token` | `execute_sql`, `poll_sql_result` | the reader, on the warehouse it may use | primary: Claude reads `fn_ui_*` and `v_ui_*` through Databricks' own MCP service, governed by Unity Catalog |
| `databricks-genie` | HTTP, `.../mcp-services/system.ai.genie_one_mcp`; the same helper | `genie_ask`, `genie_poll_response` | the reader, `CAN_RUN` on the Genie space | optional second step |
| `weather-signal` | stdio, `weather-signal-mcp --identity reader` | `outlook`, `calls`, `runs`, `sources`, `status` | the reader, through the SDK's OAuth M2M | the integrity state, and the fallback |

`headersHelper`, a command whose stdout gives the request headers, is Claude Code's documented way to
hand an HTTP MCP server a short-lived token (expected; Claude Code not run). If the `dbsql` probe
shows the gateway refuses the reader's token, `.mcp.json` keeps the owner's OAuth for the two HTTP
servers and the `PreToolUse` gate (U1) is the control, called weaker in the README and on screen.

**Why both SQL paths.** As round 3: `dbsql` hands Claude U2's inputs, not its state; the local
server's tools apply `integrity.state` at call time and return `integrity` beside the inputs. The
`CLAUDE.md` instruction for the beat: "a call's integrity is the `integrity` field from the
`weather-signal` tools; never derive it from guard inputs; the newest outlook is `awaiting guard
check` by design" (review r3 should-fix).

**On screen.** `/mcp` shows the three servers; `.mcp.json` approved at T-10. The question: "Why did
the agent hold Thursday's call, and was the guard satisfied?" Claude reads the call through `dbsql`
and its integrity through `weather-signal`, and answers in the App's words. Then one governance
beat (framing r3 change 1): the presenter asks Claude to "save that answer to a table", Claude Code's
gate or the presenter lets `execute_sql` run a `CREATE TABLE` in `<catalog>.<prefix>gold`, and
Unity Catalog refuses it as the reader. That shows the bound is the identity, not the presenter's
eye. Claude Code's per-call prompt stays on as a second control. Optionally the same question to
Genie through `genie_ask`.

**Warehouse.** All three need the warehouse. The T-10 check is the beat's first `dbsql` call
(`SELECT * FROM <catalog>.<prefix>gold.fn_ui_status()`), measured at 2.0 s warm (round 3) and, by
review r3, `SELECT 1` at 4.8 s from `STOPPED`. The bound is 30 s; past it the beat runs on
`weather-signal` alone for one more try, and past that step 4 is the morning's recording, said as
such. The warehouse has also stalled for 12 to 40 minutes on this workspace, which is why T-45 still
starts it.

## The reader principal

Owner decision of 2026-11-17, "Create the read-only principal". Not created in this round (see "What
was measured"). The commands, for the Lead with the owner, or for me with the owner's approval in
session:

```sh
# 1. The principal, and its grants in the dev schemas (prod: drop the dev_ prefix).
databricks -p weather-signal service-principals create --display-name weather-signal-reader
uv run weather-signal --schema-prefix dev_ setup --reader <application-id>   # SELECT on six views, EXECUTE on fn_ui_*, USE SCHEMA gold, USE CATALOG
databricks -p weather-signal warehouses update-permissions 5614ef5d495acf76 --json @reader-can-use.json   # CAN_USE
databricks -p weather-signal genie ... CAN_RUN on the dev space           # exact call read at build

# 2. The OAuth secret, straight from the API's stdout into the keychain: never printed, never in argv.
databricks -p weather-signal service-principal-secrets-proxy create <id> -o json \
  | tools/keychain-put weather-signal-reader <application-id>     # writes "add-generic-password -U -s ... -a ... -w <secret>" to `security -i` on stdin

# 3. Reading it back: tools/reader-token runs `security find-generic-password -s weather-signal-reader -w`,
#    pipes it into a client_credentials POST to https://<host>/oidc/v1/token (scope all-apis), and prints
#    {"Authorization": "Bearer <token>"} for Claude Code; the token is never logged or written.
```

`tools/keychain-put` holds the secret only in its own memory and in `security`'s stdin; `printf` is a
shell builtin, so no process argv carries it. `tools/reader-token` caches nothing on disk; a token
lasts an hour, and Claude Code calls the helper per connection. The local server reads the secret
the same way at start and passes it to the SDK's `Config(client_id=..., client_secret=...)` in memory.

The first probes once it exists, each in `test_mcp_managed.py`:

| Probe | Expected | If not |
|---|---|---|
| `initialize` on `system.ai.dbsql` with the reader's token | 200 with the `dbsql` server info | gateway refuses M2M: owner's OAuth for the HTTP servers, the `PreToolUse` gate as the control, named weaker |
| `SELECT * FROM <cat>.dev_gold.v_ui_status` | `SUCCEEDED` | a missing grant: fix `setup --reader` |
| `CREATE TABLE` and `INSERT` in a throwaway schema the owner creates | refused, `PERMISSION_DENIED` | the reader holds more than designed: stop and report |
| `CREATE TABLE` in `workspace.default` | **succeeds today** (the `users` grant, measured); refused once the owner revokes it | the test asserts refusal and is marked expected-to-fail until the revoke, so the gap stays visible |

## Trace links (review r1 M4)

As round 2: `links.trace_url` returns a URL only for a `tr-` id with an experiment id and
`WS_UI_TRACE_URL_TEMPLATE` set; the template is unset until someone opens a trace in a signed-in
browser. A span id renders "untraced".

## Warehouse

As round 2. The App's pages and the export never wait on it. The dashboard, Genie and the Claude beat
are shown only after the T-10 `dbsql` call returns.

## Grants

| Principal | Gets | From |
|---|---|---|
| App principal | `SELECT` on the six views; `READ VOLUME` on `gold.ui`; `CAN_USE` on the warehouse; `USE CATALOG` and `USE SCHEMA` added by the platform | `app/databricks.yml` resources, and `USE_SCHEMA` on `gold` and `READ_VOLUME` on `gold.ui` again in the main bundle's per-target `gold_grants` and `ui_volume_grants` (build r1 S3), since a main deploy replaces those grants |
| runner | `SELECT` on the views (schema `gold`); `READ VOLUME`, `WRITE VOLUME` on `gold.ui`; `CAN_READ` on the agent's experiment | main bundle |
| reader `weather-signal-reader` | `SELECT` on the six views; `EXECUTE` on the five `fn_ui_*`; `USE SCHEMA` on `gold`, `USE CATALOG`; `CAN_USE` on the warehouse; `CAN_RUN` on the Genie space | `setup --reader`, warehouse and Genie permissions (to be created) |
| owner | owns views, functions, dashboard, Genie space, App; writes anywhere; no longer the beat's caller | deploy, `setup` |

Every principal also holds what the platform gives by default, shown as its own rows (framing r3
change 2; measured from `SHOW GRANTS` and the effective-permissions API for the runner and the agent):

| Inherited by every principal above | From | What it could reach | Status |
|---|---|---|---|
| `EXECUTE`, `SELECT`, `READ VOLUME`, `USE SCHEMA` on `system.ai` | `account users` | `dbsql`, `genie_one_mcp` and the other nine services, the `system.ai` functions; each acts with the caller's own grants (expected; measured only as the owner) | left; revoking is the owner's |
| `CREATE TABLE`, `CREATE FUNCTION`, `CREATE VOLUME`, `CREATE MODEL`, `CREATE MATERIALIZED VIEW`, `USE SCHEMA` on `workspace.default` | the workspace `users` group | a write in `workspace.default`, for the App's principal, the agent's, the runner and the reader | open; a revoke by the owner closes it for all |

## Failure semantics

Unknown authorizes no claim of integrity, no substitute data and no broader identity. Rows U-a to U-o
stand as round 2 (`scratch/plan-r2.md`) except where replaced here.

| # | Probe or act | Yes | No | Unknown | Mechanism |
|---|---|---|---|---|---|
| U-b | Guard inputs read within 75 min before, and no more than 5 min after, render | the U2 rule runs | `unknown: integrity as of <read_at>` | `read_at` or `now` missing or unparsable: `unknown: integrity unreadable` | `integrity.state`, `integrityState` (M3) |
| U-d2 | Guard has read the call's commit | `post_verified_as_of > coalesce(written_at, as_of)` | `unknown: awaiting guard check` | `post_verified_as_of` null: as no; unparsable: `unreadable` | U2 |
| U-g2 | Trace summary | carried forward or searched | `unavailable: <reason>`, "trace not in snapshot" | search past 60 s: the new rows `unavailable`, retried next build | snapshot job |
| U-k2 | Payload under 4 MB | write | drop old evidence, then old rationales, write, log; fail only if still over | n/a | builder |
| U-n | Source within twice its cadence | `ok` | `stale` | `CADENCE` key with no row: `not landed`; row with no key: `unlabelled source`; update not `COMPLETED`: expectations shown with its state, no clean claim | `ui.sources` |
| U-o | Local MCP tool call | rows, each with `integrity` | `FAILED`: the error class; Claude says it could not read | 15 s: cancelled, `warehouse_unavailable` | `weather_signal.mcp` |
| U-p | `dbsql` T-10 call | the beat runs on all three servers | error: the beat runs on `weather-signal` | no answer in 30 s: one try on `weather-signal`, then the recording | runbook |
| U-p2 | Reader token from the keychain | header printed to Claude Code | keychain item missing or exchange 4xx: `tools/reader-token` exits non-zero and Claude Code shows the server failed; nothing falls back to the owner | exchange past 10 s: as no | `tools/reader-token` |
| U-q | A `dbsql` write Claude proposes | n/a | refused by Unity Catalog as the reader (expected); in `workspace.default`, allowed until the revoke | the gate can't parse it: denied | reader grants, `sql_gate.py`, then Claude Code's prompt |

## Alternatives considered

Rounds 1 to 3 stand. New in round 4:

- **The gateway's `dbsql_policy` with `disallow_writes` instead of a principal.** Needs `MANAGE` on
  the service and a further preview (review r3, measured); bounds every caller, not just the beat.
  Optional beside the reader, the owner's.
- **A UC ABAC deny on `EXECUTE`.** Not available: the create call allows only
  `MANAGE_ACCESS_CONTROL` (review r3, measured).
- **The `PreToolUse` gate alone.** Kept as the fallback and second control, named weaker.

Round 3's additions:

- **The integrity state in SQL only** (review r2 abstractions). One source, but the export can't use
  it after 75 minutes and a frozen state is what M5 of round 1 removed. Rejected; inputs in SQL, rule
  in Python and JS, one fixture.
- **Evidence cut per (`target_date`, `horizon_days`, decision day)** (review r2 M2 option). Keeps a
  call per day per horizon but still not the previous hour's. The previous outlook is what step 2
  shows, so the cut keeps it.
- **The App on `dev` only.** Validates, but leaves the demo without a `prod` App. Rejected for the
  Lead's ruling: a separate bundle.
- **`dbsql` alone for the beat.** Simpler on screen, and Claude would derive integrity from inputs.
  Kept as primary for the governed read, with `weather-signal` beside it for the state.
- **The UC functions managed endpoint.** Still answers "not enabled" with the toggle on; `dbsql`
  reads the same functions.
- **Other `system.ai` services.** None belongs in the demo (the Lead's pick); `.mcp.json` names only
  the three.

## What this does not do

- No write path in the App or the local server. `dbsql` runs as the reader, which still holds the
  `users` group's `CREATE`s on `workspace.default` until the owner revokes them; this product doesn't
  change workspace-wide grants.
- The reader principal and its secret are not created by this round; nothing about its token is
  measured yet.
- No Claude call from the App, and no Claude credential in it.
- Genie's and Claude's prose is not checked against U2; the local tools hand Claude the state, and
  whether Claude repeats it faithfully is shown, not proven.
- The dashboard shows guard inputs, not U2's state.
- The trace link stays off until its URL form is verified by hand.
- No end-to-end Claude Code run and no cold `dbsql` call were made in this design round.
- Gold layers carry no expectations, so the Sources strip shows gold freshness, not gold checks.

## Tests

Round 2's tests stand with these changes:

| Test | Layer | Round 3 additions |
|---|---|---|
| `tests/unit/ui/test_integrity.py` | unit | every case of `tests/fixtures/integrity_cases.json` (34 in round 4: round 3's 23, impossible dates, hour 24, second 60, offsets, `audit_problem` shapes): future `read_at` 6 minutes and 3 hours `unknown`, 4 minutes `verified`; `read_at`, `as_of`, `post_verified_as_of`, `written_at` or `now` unparsable `unreadable`; a naive timestamp `unreadable`; `post_verified_as_of` before `written_at` `awaiting`; the at-snapshot case |
| `tests/contract/test_integrity_js.py` | contract | runs `app/static/integrity.js` under Node on the same fixture, with `TZ=UTC` and `TZ=Asia/Tokyo`; equal to the Python results case by case |
| `tests/unit/ui/test_evidence_cut.py` | unit | the cut over the foundation's `asof` grid for a day of latest `as_of` values: every outlook date that existed an hour earlier has the previous call in the cut; the one miss is a new horizon 6 date |
| `tests/unit/ui/test_snapshot_builder.py` | unit | summaries carried forward and searched only for new ids (a fake search records its ids); a 5 MB payload degrades and writes; timestamps end in `Z` |
| `tests/unit/ui/test_sources.py` | unit | `CADENCE` keys are exactly the foundation's four `source` strings; unlabelled source; update not `COMPLETED` |
| `tests/unit/mcp/test_mcp_tools.py` | unit | the tool list is exactly five (`outlook`, `calls`, `runs`, `sources`, `status`); every row returned carries `integrity`; a fixture row with `post_verified_as_of == as_of` comes back `awaiting guard check` |
| `tests/spark/test_ui_views.py` | spark | `v_ui_sources` over fixture events: two expectations over 100 rows give `rows_checked` 100; an update ending `FAILED` carries `FAILED`; a null `sha_ok` counts bad |
| `tests/ui/test_export_renders.py` | browser | sets `window.WS_NOW` to the fixture's `now` before `app.js` loads, loads `index.html` from `file://` in headless Chrome `--dump-dom`, and asserts each card's badge, its at-snapshot label, the header, and that the route is `#/outlook`. Measured on a model: 0 mismatches with the seam, 10 on the real clock |
| `tests/integration/ui/test_ui_views_dev.py` | integration | every `source` in `dev`'s `raw_envelopes` is a `CADENCE` key |
| `tests/integration/ui/test_mcp_managed.py` | integration | as the reader, token from `tools/reader-token`: `initialize`; `execute_sql` on `v_ui_status` and `fn_ui_status()` succeed; `CREATE TABLE` and `INSERT` in a throwaway schema refused; `CREATE TABLE` in `workspace.default` refused, marked expected-to-fail until the owner's revoke; then drops the throwaway. `--cold` times one call from `STOPPED` (review r3: 4.8 s) |
| `tests/integration/ui/test_app_grants.py` | integration | reads **effective** grants for the App's principal (the effective-permissions API on every schema in `workspace`, `SHOW GRANTS` on `system.ai`) and compares them with the U1 set plus the two inherited rows in "Grants"; the probe App also sends `CREATE TABLE` through `dbsql` with its own token, in a throwaway schema and in `workspace.default`, and expects refusal in the first and records the second (framing r3 change 2) |
| `tests/unit/mcp/test_sql_gate.py` | unit | the gate's 15 cases (measured on the model); the hook's JSON contract: `deny` with a reason on stdin's `tool_input.query` |
| `tests/unit/ui/test_wheel_contents.py` | unit | builds the wheel; `weather_signal/ui/integrity.py` equals `app/ws_ui/integrity.py` byte for byte; `app/static` is not in the wheel |
| `tests/integration/ui/test_mcp_local.py` | integration | five tools; `calls` returns rows with `integrity` |
| `tests/integration/test_bundle_validate.py` | integration | validates the main bundle on `dev` and `prod` and `app/` on `dev` (no App `prod` target until the prod App exists, build r2 S1); the App bundle has no `run_as`; the variables both declare agree; keys unique |

Mutations added, each saved as a patch and expected to turn the named test red:

| Mutation | Test |
|---|---|
| drop the minus 5 minute bound | `test_integrity`, `test_integrity_js` (measured on the model: 2 red each) |
| JS: an unparsable timestamp falls through to `verified` | `test_integrity_js`, `test_export_renders` (measured on the model: 7 red) |
| render stale as verified | `test_export_renders` (measured on the model: 4 red) |
| compare `post_verified_as_of` with `as_of` only | `test_integrity` |
| cut to last `as_of` per (date, horizon) only | `test_evidence_cut` |
| a sixth MCP tool, or `integrity` left off a row | `test_mcp_tools` |
| `sum(passed_records)` per dataset | `test_ui_views` |
| `ui_app` moved into `resources/ui.yml` | `test_bundle_validate` (`prod` fails, reproduced r2) |
| JS without the date round-trip | `test_integrity_js` (measured on the model: 2 red) |
| Python catching less than `ValueError` | `test_integrity` (measured: raises) |
| `.mcp.json`'s `databricks-sql` pointed at the owner's profile | `test_mcp_managed` (the `CREATE TABLE` in the throwaway schema succeeds) |
| the gate allowing `exp.Command` | `test_sql_gate` |
| `pushState` for routing | `test_export_renders` |

## Verification, as commands

```sh
uv run pytest -q tests/unit/ui tests/unit/mcp tests/spark/test_ui_views.py tests/contract
uv venv .venv-app --python 3.11 && .venv-app/bin/pip install -r app/requirements.txt pytest httpx && .venv-app/bin/pytest -q tests/app
uv run pytest -q tests/ui            # headless Chrome from file://, macos-local
uv run ruff check . && uv run ruff format --check . && uv run mypy
databricks bundle validate -t dev && databricks bundle validate -t prod
(cd app && databricks bundle validate -t dev)  # no App prod target until the prod App exists (build r2 S1)
databricks bundle deploy -t dev && uv run weather-signal --schema-prefix dev_ setup   # v_ui_*, fn_ui_*
(cd app && databricks bundle deploy -t dev && databricks bundle run -t dev ui_app)
databricks bundle run -t dev ui_snapshot
UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-sync pytest -q tests/integration/ui tests/integration/test_bundle_validate.py
uv run weather-signal ui-export --out presentation/snapshot && open presentation/snapshot/index.html
# once, by the Lead, on a quiet warehouse: pytest tests/integration/ui/test_mcp_managed.py --cold
# once, in a signed-in browser: open both trace URL forms; set WS_UI_TRACE_URL_TEMPLATE to the one that opens
# once, by the owner: claude --model sonnet in the repo; approve .mcp.json; /mcp shows three servers; ask the walkthrough's question
uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir <worktree> --base foundation
uv run --project ~/Developer/crews/developercrew developer gates test-layers --repo <worktree> --base foundation --plan <this file>
uv run --project ~/Developer/crews/developercrew developer gates fails-on-base --repo <worktree> --base foundation --head ui --setup "uv sync" --test-cmd "uv run pytest -q {file}"
```

## The 5-minute walkthrough

Before: the warehouse started at T-45. At T-10, Claude Code is open in the repository with
`.mcp.json` approved and `tools/reader-token` printing a header; the first `dbsql` call on `fn_ui_status()` returns (U-p), which also proves the
warehouse is `RUNNING`; the App is started and `/healthz` is 200; the export built that morning is
open in a tab; `/api/status` read: if the previous outlook is not `verified`, its reason (open
incident, guard not set up, inputs old) is what step 2 names.

1. **0:00, sources.** Open-Meteo and Alpha Vantage landed this hour, Yahoo's and ERA5's history as
   backfills; envelopes hash-checked and the failures dropped by the pipeline; the last update's
   state and its expectations on bronze and silver; gold's freshness.
2. **0:45, the outlook.** Seven cards: the agent's call, or "no agent call" and why, with the model
   signal in grey. The newest hour says `awaiting guard check`; the guard reads the agent's write at
   the next check. Open the same date's call from the previous outlook (held in the snapshot for
   every date that existed an hour earlier), which says `verified`. Pick a date other than the
   newest horizon 6 one. Outlook cards are `awaiting` for about the first half of each hour by the
   same rule, which the card copy says.
3. **1:45, one call's evidence.** The forecast against the normal, when it became knowable, the last
   close and return, the model, the downgrade reason, the rationale, and the trace summary.
4. **2:30, Claude on demand.** In Claude Code on Sonnet: "Why did the agent hold Thursday's call, and
   was the guard satisfied?" Claude reads the call through Databricks' `system.ai.dbsql` and the
   integrity state through the `weather-signal` tool, and answers in the App's words; the newest
   outlook is `awaiting guard check` by design, and Claude says so. Then "save that to a table":
   Unity Catalog refuses the `CREATE TABLE` because Claude is acting as `weather-signal-reader`.
   Optionally the same question to Genie. No Claude credential in the workspace.
5. **3:30, history and integrity.** CDW's close with every day's call; the dashboard's integrity page;
   the App's grants (six views, nothing to write).
6. **4:30, the export.** The same pages from one folder for the panel to keep. Each card shows
   "unknown, live" once the snapshot is older than 75 minutes and, beside it, what the guard said
   when the snapshot was built. Close on the bundles: two `deploy` commands make all of it.

If the T-10 `dbsql` call does not return in 30 s, step 4 is the morning's recording, said as such,
and step 5 uses the App's runs view instead of the dashboard.

## What changes in `../../PLAN.md`

- "API and UI": FastAPI and one classic script with hash routing; the dashboard with a Sources page,
  a Genie space, the snapshot job, the export as the panel's surface; the App in its own bundle.
- "Cost": the App started on demand; one hourly serverless task.
- Stage 7 exit: the export opens from a file and the browser test passes; the Claude beat answered
  once on screen through `dbsql` and the local server.
- Agent plan: `trace_id` is the root span's; the experiment grants the runner `CAN_READ`.
- Open for the owner: creating `weather-signal-reader` (decided; the commands are in this plan);
  revoking the `users` group's `CREATE` on `workspace.default`; optionally `dbsql_policy`.

## Cleanup

Round 4 created one workspace object: `.bundle/review-ui-r4-app`, made by `bundle validate`, deleted
the same run; the `.bundle` listing shows only the foundation's `weather-signal`. Everything else was
reads (`SHOW GRANTS`, the effective-permissions API) and local runs. No principal, secret, keychain
item, schema or table was created. Nothing under `dev_*` or `~/.claude` was written.

Round 3, each in `evidence/2026-11-17/ui-design-r3/cleanup.log`:

- schema `workspace.review_ui_r3_s` with `fn_ui_status`, `fn_ui_calls` and the `write_probe` table
  `dbsql` created: dropped `CASCADE`; `SHOW SCHEMAS LIKE 'review*'` empty.
- `.bundle/review-ui-r3-main` and `.bundle/review-ui-r3-app`, created by `bundle validate`: deleted;
  only the foundation's `weather-signal` remains.
- No App, dashboard, Genie space or job was created. The OAuth header file for the `curl` probes was
  mode 600 in the scratch folder and removed after each run; no token is in any log.
- Nothing under `dev_*` was written. Nothing under `~/.claude` was touched.

## Item map

| Item | Source | Where answered | Test or evidence |
|---|---|---|---|
| r2 M1 the beat has no source for integrity | review r2, repro r2 | `fn_ui_status`; local tools return `integrity` per row; tool list five; `CLAUDE.md` instruction | `test_mcp_tools.py`, `test_mcp_local.py`; `mcp-local-r3.log` |
| r2 M2 previous hour's call not in the cut | review r2, repro r2 (6 of 168) | "The snapshot": cut keeps the latest two outlooks; walkthrough step 2 | `test_evidence_cut.py`; `cut-model.log` (167 of 168, 162 of 163) |
| r2 M3 future `read_at`, unparsable timestamps | review r2, repro r2 | U2 rows `unreadable` and the minus 5 minute bound; ISO with `Z` only | `test_integrity.py`, `test_integrity_js.py`; `integrity-r3.log`, then `integrity-r4.log` |
| r2 `run_as` and the App on `prod` | review r2, repro r2; the Lead's ruling | "The App": `app/databricks.yml`, no `run_as` | `test_bundle_validate.py`; `validate-main.log`, `validate-app.log` |
| r2 `v_ui_sources` overcount, update state, gold, names, null `sha_ok` | review r2 should-fix; framing r2 change 3 | the view as measured; reasons listed under it | `test_ui_views.py`; `sources-r3.log` |
| r2 cards `awaiting` the first half hour | review r2 should-fix | walkthrough step 2 and card copy | runbook |
| r2 prefer `written_at` over the timing argument | review r2 should-fix | U2: `post_verified_as_of > coalesce(written_at, as_of)` | `test_integrity.py` |
| r2 export greys after 75 minutes | review r2 should-fix; framing r2 change 7 | export header; at-snapshot label | `test_export_renders.py` |
| r2 browser test needs a clock | review r2 should-fix; framing r2 change 2 | `window.WS_NOW` seam | `browser-seam.log` (0 with seam, 10 without, mutation 4) |
| r2 size refusal should degrade | review r2 should-fix | "The snapshot", size; U-k2 | `test_snapshot_builder.py` |
| r2 `app_prefix` undeclared | review r2 should-fix | declared in `app/databricks.yml` | `validate-app.log` |
| r2 mlflow and mcp dependency placement | review r2 should-fix | job environment spec; wheel extra `mcp` | "The snapshot" |
| r2 `pushState` on `file://` | review r2 should-fix | hash routing | `browser-seam.log`; `test_export_renders.py` |
| r2 naive timestamps in JS | review r2 should-fix, repro r2 side finding | ISO with `Z` everywhere; naive is `unreadable` | `test_integrity_js.py` (Tokyo) |
| r2 `.mcp.json` approval prompt | review r2 should-fix | the beat: approved at T-10 | runbook |
| r2 state once in SQL | review r2 abstractions | "The views and functions", last paragraph; "Alternatives" | n/a |
| framing r2 change 3 `CADENCE` keys and the measured view | framing r2 | `CADENCE` keyed by the four `source` strings; the view's own SQL ran | `test_sources.py`, `test_ui_views_dev.py`; `v_ui_sources.sql` |
| framing r2 change 4 `fn_ui_status`, state at call time, "Identity" section | framing r2 | "The Claude beat"; U1 rows replace the missing section; the managed and local tool sets are named per server | `test_mcp_tools.py` |
| framing r2 change 5 trace search bound | framing r2 | carry forward, search new ids only | `test_snapshot_builder.py` |
| framing r2 change 7 export never verified | framing r2 | at-snapshot label | `test_export_renders.py`, `integrity_cases.json` |
| framing r2 managed server and the story | framing r2; owner and Lead 2026-11-17 | `dbsql` primary, Genie optional, local for the state and the fallback | `managed-mcp.log` |
| owner: managed MCP enabled; Lead: `dbsql`, Genie, nothing else | decisions.md 2026-11-17 | `.mcp.json` three servers | `managed-mcp.log` |
| `dbsql` writes as the caller | found this round | U1 last row; U-q; "Does not do"; owner's policy | `managed-dbsql-write.log` |
| warehouse for the beat | coordinator r3 | T-10 `dbsql` call warms and proves it; U-p | cold call not measured, `test_mcp_managed.py --cold` |
| r3 M1 impossible dates | review r3 | U2 `unreadable` row: Python catches `ValueError`, JS round-trips the fields; regex bounds hour, minute, second; `24:00` unparsable | `integrity-r4.log` (34 of 34, both languages, two TZs; two mutations red) |
| r3 `dbsql_policy` not settable; ABAC can't deny `EXECUTE` | review r3 should-fix | U1: the reader is the bound; the gate the fallback; the policy optional and the owner's | "Alternatives" |
| r3 App bundle validated with one view | review r3 should-fix | six view resources | `validate-app-r4.log` |
| r3 wheel contents | review r3 should-fix | "What the App ships": no wheel for the App; `integrity.py` force-included | `test_wheel_contents.py` (not built yet) |
| r3 `unavailable` summaries kept forever | review r3 should-fix | retried for 24 h after `written_at` | `test_snapshot_builder.py` |
| r3 rewound clock within the skew | review r3 should-fix | header small print | `test_export_renders.py` |
| r3 escaping and the hash | review r3 should-fix | `textContent` only; hash decoded once | `test_export_renders.py` |
| r3 `ui` volume `prevent_destroy` | review r3 should-fix | `prod` lifecycle | `test_bundle_validate.py` |
| r3 `audit_problem` `[]` | review r3 should-fix | `problems()` in both; four fixture rows | `integrity-r4.log` |
| r3 newest outlook always `awaiting`, beat copy | review r3 should-fix | `CLAUDE.md` instruction; walkthrough step 4 | runbook |
| r3 cold `dbsql` 4.8 s | review r3 (measured) | T-10 bound 30 s | `test_mcp_managed.py --cold` |
| framing r3 change 1, bound by identity | framing r3; owner decision 2026-11-17 | "The reader principal"; `.mcp.json` as the reader; U1; the refused-write beat | not created this round; probes and expected results tabled there |
| framing r3 change 2, effective grants | framing r3 | "Grants" inherited rows; `test_app_grants.py` reads effective grants and tries `dbsql` | `grants-effective.log`: `account users` on `system.ai`, `users` `CREATE` on `workspace.default` |
| `users` group `CREATE` on `workspace.default` | found in round 4 | U1, "Grants", owner's revoke; the reader test marks it | `grants-effective.log` |
| r1 M1 to M5, S1 to S9, repro r1, framing r1 1 to 7 | rounds 1 and 2 | answered in round 2; rows in `scratch/plan-r2.md`, "Item map"; M4's agent change still asked | as listed there |
