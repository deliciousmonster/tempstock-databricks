---
slug: foundation
target: weather-signal
task: framing_review
round: 2
reviewed: 2026-11-17
plan: products/foundation/plan.md (round 5, 101,598 bytes, 1,069 lines, read whole 2026-11-17)
prior: products/foundation/framing.md (round 1, Verdict: revise, ten changes)
reviewer: maintainer proxy, Claude Opus 5.5. The plan's author is also Claude, so this is a same-family review. No second opinion ran: no key file under ~/.config/developercrew/.
upstream: Databricks platform, read as a Databricks field engineer or a partner reviewer would
---

# Framing review, round 2: weather-signal foundation

All ten round-1 changes are in the round-5 text, nine of them fully. The plan is still a Databricks build
and the guard is now an honest detection design with measured mechanics. What a Databricks practitioner
would stop on has moved from the pipeline to the edges of the platform: one identity holds every write
privilege including the LLM agent's, the grants a `run_as` principal needs to run the pipeline are not
listed, the bronze volume that is the system of record lives under a schema the bundle can destroy, and
the one hourly source with no fallback, Alpha Vantage, has never been reached from serverless compute.
The guard is compared with nothing the platform offers for audit. Each is a plan edit; none reopens the
design. The ledger arithmetic is round 5 design review's (`review-design-r5.md`, R5-1 and R5-2) and is
not repeated here.

## What this review could not check

Still no `targets/weather-signal/UPSTREAM-PRACTICE.md` and no `products/foundation/context.md` (plan
line 23 and "What this plan could not cite"). Parity items 1 and 9 stay unmet, and the Databricks checks
below come from docs pages read today and the saved bundle schema, not from a checklist the folder keeps.
This file's "Databricks practice" section is a fair seed for one; writing it is the intake's task, not
the plan's, so it is not a verdict item.

## Read and measured for this review (2026-11-17)

Read-only CLI, profile `weather-signal`, measured today:

- `system-schemas list <metastore>`: `access`, `billing`, `compute`, `lakeflow`, `query`, `storage`
  and others are `MANAGED` (enabled); `information_schema` `ENABLE_COMPLETED`.
- `tables list system access`: `audit`, `table_lineage`, `column_lineage`, `outbound_network` and
  four others. Whether a `SELECT` on them returns rows on Free Edition was not run (it needs compute).

From the plan's `scratch/bundle-schema.json` (the CLI the workspace record names): `schemas`, `volumes`
and `pipelines` take `lifecycle.prevent_destroy`; pipelines take `environment`; the bundle takes
`artifacts`; there is a `data_quality_monitors` resource.

From the record: `evidence/2026-11-17/databricks/egress-output.txt` and `-2.txt` list four hosts
reached from a serverless job: Open-Meteo forecast and archive, Yahoo chart, `api.anthropic.com`. No
file in `agents/` names `alphavantage.co` or `previous-runs-api` as probed from serverless.

Docs pages, each read today:

- Row filters and column masks: `docs.databricks.com/aws/en/tables/row-and-column-filters` (managed by
  "`ALTER TABLE` by the table owner or a user with `MANAGE`").
- Row tracking: `docs.databricks.com/aws/en/delta/row-tracking` (`_metadata.row_id`,
  `_metadata.row_commit_version`; "you must explicitly enable row tracking"; can be set `false`).
- Predictive optimization: `docs.databricks.com/aws/en/optimizations/predictive-optimization`
  ("enabled by default"; runs `OPTIMIZE`, `VACUUM`, `ANALYZE`; `VACUUM` honours
  `delta.deletedFileRetentionDuration`, "defaults to 7 days"; history in
  `system.storage.predictive_optimization_operations_history`).
- Query history: `docs.databricks.com/aws/en/admin/system-tables/query-history` (covers "SQL
  warehouses, serverless compute for notebooks and jobs" and pipelines; Databricks Connect not named;
  `statement_text` is `<REDACTED>` "unless you are an account admin").
- Lineage system tables: `docs.databricks.com/aws/en/admin/system-tables/lineage` (write events with
  `entity_type`, `entity_id`, `created_by`; "a subset of all read/write events"; Connect not named).
- Data quality monitoring, anomaly detection: `docs.databricks.com/aws/en/data-governance/unity-catalog/data-quality-monitoring/anomaly-detection/`
  (freshness and completeness per table; the search summary says it modifies no table; read from the
  search result, the page itself not fetched).
- Bundle `destroy` on schemas and volumes: no official page found that says whether a non-empty
  bundle-managed schema or volume is dropped. The CLI reference says destroy "permanently deletes a
  bundle's previously-deployed jobs, pipelines, and artifacts"; forum answers say managed schemas and
  volumes go too and recommend `prevent_destroy`. Unverified.

## Round-1 changes

| # | Round-1 change | Status | Plan line |
|---|---|---|---|
| 1 | Raw text body, hash it, `parse_json` in bronze, spark-local envelope test | closed | 502-503 (`body_sha256` "over the exact bytes, and `body_text`"); 607 (`sha2(body_text, 256) = body_sha256`, `parse_json(body_text)`); 919 `test_bronze_envelope.py`, mutation "store the parsed body". Nit: `body = parse_json(body_text)` sits in the Expectations column but is a derived column. |
| 2 | `delta.appendOnly` on both job tables, honest wording, `UPDATE`/`DELETE` rejections tested | closed in design, one test short | 104-124 (each part of I2 with what prevents, detects and does not stop it, measured); 767-770 `setup`; 930 `test_signal_table.py` asserts `UPDATE` and `DELETE` fail on `gold.signal`. 931 `test_recommendations_table.py` still does not assert them on `gold.recommendations`, which is what round 1 asked; change R2-9. |
| 3 | `forecast_hourly` streaming, `forecast_daily` MV | closed | 612, 615; first sightings by AUTO CDC, 385-394 |
| 4 | Bitemporal AUTO CDC weighed | closed, thinly | 826-828: four reasons in one bullet (pandas parity, system time would have to be `known_at`, per-lead observations, Free Edition status). It does not walk `__START_AT`/`__END_AT` or an as-of query, but the second reason is the one that decides it, and it is right. |
| 5 | Scoring out of the MV; `planning_information` | closed | 646 `score` job task, version per row 724; 829; 662 and 955 |
| 6 | Modes, `run_as`, `permissions`, `grants`, service-principal sentence | closed in text, grants incomplete | 251-275; the principal is now tried with a measured precedent (221). The grants row (264) misses what a `run_as` pipeline and the model load need; change R2-3. |
| 7 | CI credentials or `bundle validate` local | closed | 73, 926 `macos-local`; 916 `test_bundle_schema.py` in CI |
| 8 | Job `health` and `timeout_seconds` | closed | 638-639, 302 |
| 9 | Files API claims as expected; "or the rest of the month" | closed | CAS now measured, 226 and 519-526; 240, 664-666, 872 |
| 10 | File arrival trigger and custom data source in the alternatives | closed | 656, 823-825 |

## Databricks practice

### Premise: the job-only source has never left serverless

Alpha Vantage is called "from the job only" (405, 453), and the Mac deliberately cannot call it, so
the key lives only in the secret scope. The serverless egress probe reached four hosts (record above);
`www.alphavantage.co` was not one, nor `previous-runs-api.open-meteo.com`, which the hourly forecast
feed uses. PLAN.md's own row (248) records that Free Edition's docs restrict outbound to trusted
domains and that the measured hosts happened to pass. Previous Runs has the Mac's :20 fallback; Alpha
Vantage has none, so a block there means no steady price for any ticker and every hour holds
`stale_prices`, which no failure-semantics row covers. Expected to pass, by analogy with the measured
hosts; not measured. `system.access.outbound_network` exists on this metastore (measured) and should
show a denial if one happens.

### Identity and grants

**One principal holds everything, including the agent's credential.** The grants row (264) gives the
single `runner` principal `MODIFY` on `gold.signal`, `gold.recommendations` and all three guard tables,
`WRITE VOLUME` on both volumes, and the agent uses the same principal through profile
`weather-signal-agent` (265). The agent is the LLM-driven writer on the Mac; its M2M secret sits in
`~/.databrickscfg`. Holding `MODIFY` on `gold.guard_state` it can clear `open_incident` or move
`checked_version`, which is exactly the hole the plan accepts at 201-202 ("a tamper that also rewrites
them is not caught"). A practitioner's first fix is not more guard logic but a second principal: the
agent gets `USE` on catalog and schemas, `SELECT` on `gold.signal` and the guard state, `EXECUTE` on
the three functions and `MODIFY` on `gold.recommendations` only. The job principal keeps the rest and
needs no `MODIFY` on `gold.recommendations`. Round 3 created a principal on this workspace (221), so a
second is expected to work; not measured. The plan's guarantee then becomes stronger for the identity
that matters, and the README's "not caught" sentence narrows to the job principal and the owner.

The split reads better with the guard tables and the event log out of `gold`. `gold` is the consumer
layer; `guard_state`, `guard_acts`, `guard_incidents` and `pipeline_events` are operations tables. In
an `ops` schema, schema-level grants carry the split instead of per-table grants that a new table
silently escapes.

**The `run_as` principal cannot run the pipeline with the listed grants.** With `prod` `run_as:
${var.runner}` (275) the pipeline runs as the principal and creates and owns its streaming tables and
materialized views, which needs `CREATE TABLE` and `CREATE MATERIALIZED VIEW` on `bronze`, `silver`,
`gold`, and `READ VOLUME` on `bronze.raw` and `bronze.seed` (the pipeline reads `metros.csv` and
`sessions.csv` from `seed`, 277-278). Row 264 lists `SELECT` on silver and gold and volume rights on
`raw` and `ledger` only. `score` loads `gold.cdw_signal@champion`; loading a Unity Catalog registered
model needs `EXECUTE` on the model, also absent. Read from the UC privilege model, not run; the first
`prod` deploy shows it, and `test_bundle_schema.py` can assert the grant set before that.

### The system of record and the bundle lifecycle

"Code deletes nothing" (541, 815) holds for the plan's code. The bundle is not the plan's code: `bronze`,
`gold` and the `bronze.raw` volume are bundle resources, so a `bundle destroy -t prod`, or a rename that
the bundle applies as delete and create, can take the envelopes with them, and with them every rebuild
F20 promises. Whether destroy drops a non-empty schema or managed volume is unverified (no official page
found); `UNDROP` covers tables, not volume files. The saved schema has `lifecycle.prevent_destroy` on
schemas, volumes and pipelines (measured from `bundle-schema.json`). Set it on the `prod` schemas and
both volumes, assert it in `test_bundle_schema.py`, or create the schemas and volumes in `setup` and
keep them out of the bundle. Pipeline-owned tables dropping with the pipeline is acceptable, since
they rebuild from envelopes.

### Delta properties and the guard's repair window

Predictive optimization is on by default (docs) and runs `VACUUM` on Unity Catalog managed tables at
`delta.deletedFileRetentionDuration`, seven days unless set. That is the bound on `guard repair`'s
`RESTORE`, which round 5 design review raised as S4; the Databricks answer is a table property, not
a README sentence. `setup` should set `delta.deletedFileRetentionDuration` and
`delta.logRetentionDuration` (for example 30 days each) on the job-owned tables, and step 2 of the guard
should hold them as it holds `appendOnly`, so shortening the window is an incident. Predictive
optimization's own commits also decide the allowlist: the three maintenance names in step 3 came from
one hand-run `OPTIMIZE` and `VACUUM` (222), while predictive optimization also runs `ANALYZE`, whose
history entry, if any, is unmeasured. Build the allowlist from a week of real history and
`system.storage.predictive_optimization_operations_history`; F12e already turns an unseen name into a
warning, so this is noise, not a hole.

Row filters and column masks change what every reader, the guard's `EXCEPT ALL` included, sees without
a row or a property changing. Setting one needs ownership or `MANAGE` (docs), which the principal lacks
and the owner has; in the fallback the writer is the owner. Whether they appear in `DESCRIBE HISTORY`
is not documented. Step 2 can read `information_schema.row_filters` and `column_masks` for the two
tables and require none; cheap, and it closes a path the history read may not see.

### Serverless jobs, pipelines and how the code gets there

The plan never says how `weather_signal` reaches serverless compute. The ingest, guard, score and check
tasks import it, and the pipeline imports `weather_signal.transform` (601). On serverless that means a
bundle `artifacts` entry building the wheel, an `environments` block on each job with an
`environment_version` and the wheel in `dependencies`, and the pipeline's `environment.dependencies`
(both fields in the saved schema). The serverless environment version also fixes the Python and the
Databricks Connect line the Mac must match (front matter, line 11: "3.12 (Databricks Connect 17.x)");
the plan should name the version and `test_bundle_schema.py` should assert it. Expected to fail at the
first deploy without it.

Smaller, not verdict items. Serverless jobs take a `performance_target`; the egress probe ran
`PERFORMANCE_OPTIMIZED`, and against a quota with no published number the plan should choose and
record it. `system.lakeflow` is enabled (measured), so stage 3's duration measurement can be a query
over the job-run timeline instead of `jobs list-runs --expand-tasks`. The plan publishes pipeline
tables into three schemas from one pipeline; that is the default publishing mode for new pipelines and
fine, but the first deploy should confirm it.

### Lineage

Unity Catalog records lineage for the pipeline and jobs on its own, so `metros.csv` to `gold` and
`gold.signal` to `gold.recommendations` (if the agent's Connect `MERGE` is captured, which the lineage
page does not say) appear without work. Two pieces are missing. The registered model carries no link to
the tables it was fitted on: the notebook should log the training tables as MLflow dataset inputs when
it registers `gold.cdw_signal`, so a reviewer can walk from a recommendation to the model version (on
every row, 724) to its training data in Catalog Explorer. And the lineage the volume writes cannot have
(REST `PUT`s from the job and the Mac) is what the envelope's `source`, `request` and `fetched_at` stand
in for; the README should say so. Should-fix, not verdict items.

### The guard against what the platform offers

The guard is justified, and the plan says why at 115-121: `MODIFY` is enough to unset `appendOnly` and
drop constraints (measured), and no UC privilege the writers can hold prevents it. What the alternatives
lack is any platform detection option, weighed clause by clause (parity item 4):

| Native option | What it gives | Against the guard |
|---|---|---|
| Row tracking (`delta.enableRowTracking`) | stable `_metadata.row_id` and `row_commit_version` per row | repair candidates become "row ids absent at `V_good`" and a changed pre-existing row is a row id whose commit version moved, without a full-table `EXCEPT ALL`; turning it off is a `SET TBLPROPERTIES`, already an incident. A simplification of steps 2 and 4 of repair, not a replacement for detection. |
| `system.access.audit`, `system.query.history` | Databricks-written records of who did what, which no workspace identity can edit | the only record outside the writer's reach, so the only answer to 201-202. Latency is not hourly; Connect coverage is not documented; `statement_text` is redacted unless account admin, and Free Edition has no account console, so text is likely unreadable. Readability on this workspace not run. |
| `system.access.table_lineage` | write events per table with `entity_type`, `entity_id`, `created_by` | a daily reconciliation can list every entity that wrote `gold.signal` or `gold.recommendations` and flag any that is not the score job or the agent principal; a subset of events by the docs' own words, so a check, not a proof |
| Data quality monitoring (anomaly detection) | freshness and completeness per table | covers "signal rows exist" and staleness, not tampering; status on Free Edition unknown |
| Least privilege across two principals | the agent cannot touch guard state or `gold.signal` | covered above; the cheapest of these |

The plan should adopt the second principal, and add the others to "Alternatives considered" with the
reason for each. A daily read of `table_lineage` or `audit` for writers to the two tables is the one I
would add if it reads on Free Edition, since it is the second channel the guard's own tables cannot be.

## Tests

The test table carries over round 1's three gaps as closed (envelope through the reader, 919;
`run_as`, `permissions`, `grants` in `prod`, 916; `UPDATE`/`DELETE` on `gold.signal`, 930) except the
recommendations-table assertion. Against this round's changes, `test_bundle_schema.py` is the natural
home for most: two principals and their grant sets including the pipeline's create privileges, the
model `EXECUTE` and `bronze.seed`; `prevent_destroy` on the `prod` schemas and volumes; the
environment version and wheel dependency. Each has a one-line mutation (drop the grant, drop the flag).
The retention properties belong in `test_setup_ddl.py` (setup sets them) and `test_table_guard.py`
(a shortened retention outside an act is an incident). The egress probe is a stage 3 verification
command, not a test. `test_agent_contract.py` should run as the agent principal and assert that a
`MODIFY` on `gold.signal` and on the guard state is refused.

## Enterprise read

To a partner panel the guard now reads as measured engineering, and the round-5 probe table is the
strongest page in the plan. What a Databricks reviewer would say first is that an LLM agent holds the
same write privileges as the pipeline; second, that the raw volume can be destroyed by a bundle command.
Both are configuration, and both are the kind of finding that panel expects an FDE lead to catch before
the customer does.

Verdict: revise

1. Probe egress from a serverless job to `www.alphavantage.co` and `previous-runs-api.open-meteo.com`
   before the ingest job is built (stage 3 verification command), and add a failure-semantics row for
   Alpha Vantage unreachable from serverless: what holds, how `check` names it, and whether the Mac may
   then call Alpha Vantage (an owner decision if so).
2. Split the identity: a job principal and an agent principal, each with its own grant set; the agent
   gets no `MODIFY` except on `gold.recommendations` and no volume privileges. Move `guard_state`,
   `guard_acts`, `guard_incidents` and `pipeline_events` to an `ops` schema and grant by schema. Update
   201-204 and the README sentence to what the split leaves uncaught. Keep the owner fallback as one
   column.
3. Complete the job principal's grants: `CREATE TABLE` and `CREATE MATERIALIZED VIEW` on the three
   pipeline schemas, `READ VOLUME` on `bronze.seed`, `EXECUTE` on `gold.cdw_signal`; assert them in
   `test_bundle_schema.py`.
4. Protect the system of record: `lifecycle.prevent_destroy: true` on the `prod` schemas and both
   volumes (or create them in `setup` outside the bundle), asserted in `test_bundle_schema.py`; state
   that destroy behaviour on a non-empty schema is unverified.
5. Set `delta.deletedFileRetentionDuration` and `delta.logRetentionDuration` on the job-owned tables in
   `setup`, hold them in guard step 2, name the resulting repair window; build the maintenance
   allowlist from a week of history and predictive optimization's history table; add
   `information_schema.row_filters` and `column_masks` to step 2.
6. Name how the package reaches serverless: bundle `artifacts`, job `environments` with an
   `environment_version` and the wheel, pipeline `environment.dependencies`, and the Connect version
   matched to that environment; assert in `test_bundle_schema.py`.
7. Add row tracking, `system.access.audit` and `system.query.history`, `system.access.table_lineage`
   and data quality monitoring to "Alternatives considered", each with what it gives against the guard
   and why it is or is not adopted.
8. Add the `UPDATE` and `DELETE` rejections on `gold.recommendations` to
   `test_recommendations_table.py` (round-1 change 2, still open), and run `test_agent_contract.py` as
   the agent principal with refused writes to `gold.signal` and the guard state.
