---
slug: foundation
target: weather-signal
task: design
track: products
round: 6
written: 2026-11-17
revised: 2026-11-17 round 2 (review-design.md, framing.md, repro-round1.md); round 3 (review-design-r2.md, repro-round2.md); round 4 (review-design-r3.md, repro-round3.md); round 5 (review-design-r4.md, repro-round4.md); round 6 (review-design-r5.md, repro-round5.md, framing-r2.md)
status: design, no code
repository: ~/Developer/tempstock/databricks/weather-signal (not created yet)
python: "3.12 (Databricks Connect 17.x, serverless environment)"
inputs:
  - archive/pre-sdlc/targets/weather-signal/PLAN.md
  - targets/weather-signal/INTAKE.md
  - knowledge/workspace-weather-signal.md
  - state/decisions.md (through "Agent identity: Try a second principal, fall back to one", 2026-11-17)
  - evidence/2026-11-17/alphavantage-probe.md, stooq.csv
  - products/foundation/review-design.md, framing.md, repro-round1.md
  - products/foundation/review-design-r2.md, repro-round2.md
  - products/foundation/review-design-r3.md, repro-round3.md
  - products/foundation/review-design-r4.md, repro-round4.md
  - products/foundation/review-design-r5.md, repro-round5.md, framing-r2.md
  - products/foundation/scratch/design5/ (probe.py, probe.out, slots5.py, slots5.out)
  - products/foundation/scratch/design6/ (probe.py, probe.out, probe_b.py, probe_b.out, ledger6.py, ledger6.out)
context_brief: none written for this slug (see "What this plan could not cite")
layers:
  - name: unit
    path: "tests/unit/**/test_*.py"
  - name: contract
    path: "tests/contract/**/test_*.py"
  - name: spark-local
    path: "tests/spark/**/test_*.py"
  - name: integration
    path: "tests/integration/**/test_*.py"
tests:
  - {name: tests/unit/test_om_cost.py, ci: [linux]}
  - {name: tests/unit/test_ledger.py, ci: [linux]}
  - {name: tests/unit/test_av_ledger.py, ci: [linux]}
  - {name: tests/unit/test_backfill_driver.py, ci: [linux]}
  - {name: tests/unit/test_http_retry.py, ci: [linux]}
  - {name: tests/unit/test_history_backfill.py, ci: [linux]}
  - {name: tests/unit/test_files_put.py, ci: [linux]}
  - {name: tests/unit/test_landing_key.py, ci: [linux]}
  - {name: tests/unit/test_validate_before_land.py, ci: [linux]}
  - {name: tests/unit/test_secrets_redaction.py, ci: [linux]}
  - {name: tests/unit/test_price_bars.py, ci: [linux]}
  - {name: tests/unit/test_sessions.py, ci: [linux]}
  - {name: tests/unit/test_run_known_at.py, ci: [linux]}
  - {name: tests/unit/test_lead_boundary.py, ci: [linux]}
  - {name: tests/unit/test_decision_day.py, ci: [linux]}
  - {name: tests/unit/test_known_at.py, ci: [linux]}
  - {name: tests/unit/test_no_lookahead.py, ci: [linux]}
  - {name: tests/unit/test_as_of_grid.py, ci: [linux]}
  - {name: tests/unit/test_index.py, ci: [linux]}
  - {name: tests/unit/test_features_parity.py, ci: [linux]}
  - {name: tests/unit/test_signal_model.py, ci: [linux]}
  - {name: tests/unit/test_score_frame.py, ci: [linux]}
  - {name: tests/unit/test_analysis_stats.py, ci: [linux]}
  - {name: tests/unit/test_backtest.py, ci: [linux]}
  - {name: tests/unit/test_metros_seed.py, ci: [linux]}
  - {name: tests/unit/test_setup_ddl.py, ci: [linux]}
  - {name: tests/unit/test_table_guard.py, ci: [linux]}
  - {name: tests/unit/test_guard_repair.py, ci: [linux]}
  - {name: tests/unit/test_check_report.py, ci: [linux]}
  - {name: tests/unit/test_bundle_schema.py, ci: [linux]}
  - {name: tests/contract/test_open_meteo_payloads.py, ci: [linux]}
  - {name: tests/contract/test_price_payloads.py, ci: [linux]}
  - {name: tests/spark/test_bronze_envelope.py, ci: [linux]}
  - {name: tests/spark/test_silver_known_at_bounds.py, ci: [linux]}
  - {name: tests/spark/test_forecast_first_sighting.py, ci: [linux]}
  - {name: tests/spark/test_first_seen.py, ci: [linux]}
  - {name: tests/spark/test_prices_overlap.py, ci: [linux]}
  - {name: tests/spark/test_silver_transforms.py, ci: [linux]}
  - {name: tests/spark/test_gold_views.py, ci: [linux]}
  - {name: tests/integration/test_bundle_validate.py, ci: [macos-local]}
  - {name: tests/integration/test_volume_landing.py, ci: [macos-local]}
  - {name: tests/integration/test_pipeline_dev.py, ci: [macos-local]}
  - {name: tests/integration/test_setup_rerun.py, ci: [macos-local]}
  - {name: tests/integration/test_signal_table.py, ci: [macos-local]}
  - {name: tests/integration/test_recommendations_table.py, ci: [macos-local]}
  - {name: tests/integration/test_tamper_detection.py, ci: [macos-local]}
  - {name: tests/integration/test_guard_maintenance.py, ci: [macos-local]}
  - {name: tests/integration/test_agent_contract.py, ci: [macos-local]}
---

# weather-signal foundation: stages 3 and 4, and the contract stage 5 builds on

This slice lands weather and prices in Unity Catalog, refines them through one declarative pipeline,
settles in a notebook whether CDW's returns move with US temperature, registers a deterministic
signal model, scores it hourly into an append-only table, and fixes the functions the local agent
reads and the one table it writes. It runs on Databricks Free Edition at $0 beyond the owner's Claude
plan, as a personal, non-commercial demo.

Round 6, scoped by the owner: R5-1, R5-2, framing round 2's eight changes and round 5 review's six
should-fix items, then one confirming review and framing check, then the build. The Item map at the end
ties every review item, rounds 1 to 6, to its change and its test.

## The invariants

**I1. No value enters a decision at `as_of = T` unless it was knowable at `T`.** Every silver row
carries `known_at`, the earliest UTC instant at which that value existed outside Open-Meteo, Alpha
Vantage or Yahoo. `known_at` is computed in one place per source (`weather_signal.asof.known_at_*`);
silver checks it against a lower bound recomputed in SQL from the source's own timestamps by a
different computation; every read that feeds a signal, a backtest or the agent goes through
`weather_signal.asof.visible(df, as_of)`, which keeps `known_at <= as_of` and the latest row per key.

**I2. Each recommendation's `signal_action` is the scored signal's action, its `action` is that or
`hold`, and a written row is never changed.** Each part has its own mechanism:

| Part | Prevented by | Detected by | Not stopped |
|---|---|---|---|
| `signal_action` equals `gold.signal.action` | the agent's `MERGE` sources it from `gold.signal`; the statement takes no action parameter | `gold.v_recommendation_audit` | a hand-written `INSERT` by an identity with `MODIFY` |
| `action in (signal_action, 'hold')`, non-null `action` and `confidence` | Delta CHECKs, against a writer that does not first drop them (measured: they reject a flip and reject NULL) | `guard` and `check`: constraint state and history | any identity with `MODIFY` (measured) |
| no row updated or deleted | `delta.appendOnly = true`, against a writer that does not first unset it (measured: `UPDATE` and `DELETE` fail) | `guard` and `check`: property state and history | any identity with `MODIFY` (measured) |
| the constraints and properties (`appendOnly`, the change data feed, both retention durations) stay set, and the table is the one `setup` made | nothing; no privilege short of denying `MODIFY` stops it, and the writers need `MODIFY` | `check` before and after `score`, from the table id, `DESCRIBE HISTORY` and current state; it records an incident and holds every writer | a tamper is detected, not prevented; the rows are put back by `guard repair`, which the operator runs |
| one row per `(as_of, target_date)` | insert-only `MERGE` (round 1 repro: six concurrent merges, one row) and a source asserted unique before the merge (an insert-only merge does not de-duplicate its own source, measured) | the audit view counts duplicates | nothing further claimed |

Measured in round 3 by the reviewers, as a service principal holding only `SELECT` and `MODIFY` on an
append-only table: `INSERT` ran, `UPDATE` failed, then `SET TBLPROPERTIES ('delta.appendOnly' =
'false')`, `UPDATE`, `DROP CONSTRAINT` on the owner's constraint, `ADD CONSTRAINT` and `DROP
CONSTRAINT` all ran; only `DROP TABLE` was refused (needs `MANAGE`). Free Edition, one workspace, one
table. So the property and the CHECKs stop accidents and bugs in our own writers, not an identity
that means to rewrite; nothing in Unity Catalog the writers can hold prevents that. I2's guarantee is
therefore: **every change other than an append, and every replacement of the table, is detected at the
next `check`, named with its version, user and time; writers stop until the operator repairs and
acknowledges it.** `weather-signal guard repair` puts back the rows, the property and the constraints
in one command (measured as SQL in round 5, below).

**The guard.** It runs twice an hour in `weather-signal-score`, as the `guard` task before `score` and
as the first step of `check` after it, and reads, per job-owned table (`gold.signal`, `gold.recommendations`):

1. Identity: `DESCRIBE DETAIL` `id` equals `ops.guard_state.table_id`, recorded by `setup`, and the
   latest version is at least `checked_version`. A `DROP TABLE` and `CREATE TABLE` under the same name
   gives a new id and restarts history at 0 (measured twice, rounds 4 and 5), so either test failing
   is an incident of kind `replaced`. So is `TABLE_OR_VIEW_NOT_FOUND` on the name, which a rename away
   gives (measured by round 5 review); any other read error is unknown (F12).
2. Current state: `SHOW TBLPROPERTIES` has `delta.appendOnly = true`, `delta.enableChangeDataFeed =
   true`, `delta.deletedFileRetentionDuration` and `delta.logRetentionDuration` each `interval 30 days`
   or longer, and each named `delta.constraints.*` with its expected text; and
   `information_schema.row_filters` and `column_masks` list nothing for the table (setting one needs
   ownership or `MANAGE`, and it changes what every reader sees without a commit the history may show).
   Both views answer on this workspace with no rows (measured round 6).
3. History: one `DESCRIBE HISTORY` read, rows from `checked_version + 1` up. Allowed anywhere: `WRITE`,
   `MERGE`, `OPTIMIZE`, `LIQUID TAGGING`, `VACUUM START`, `VACUUM END` (the last three measured on a
   clustered table after `OPTIMIZE` and `VACUUM`). Allowed only inside one of the guard's own acts
   (below): `CREATE TABLE`, `ADD CONSTRAINT`, `DROP CONSTRAINT`, `SET TBLPROPERTIES`, `UNSET
   TBLPROPERTIES`, `RESTORE`. `UPDATE`, `DELETE`, and `DROP CONSTRAINT`, `SET TBLPROPERTIES` or `UNSET
   TBLPROPERTIES` outside an act are incidents, whatever keys they name. An operation name on neither
   list is a warning, not an incident, only when the snapshot diff of its version against the one
   before is empty, its `operationParameters` name no key under `delta.` and no constraint, and step 2
   passes now; otherwise it is an incident. Properties are judged from `operationParameters` and the
   current state, since `SHOW TBLPROPERTIES ... VERSION AS OF` is a syntax error (measured by round 5
   review). The maintenance names come from a week of `dev` history and
   `system.storage.predictive_optimization_operations_history`, which was readable and empty on this
   workspace (measured round 6); predictive optimization's `ANALYZE` has no measured history name yet,
   and until one is seen it takes the warning path above.
4. The cursor: on a pass, `checked_version` becomes the largest `version` among the history rows that
   step 3 evaluated, never a second read of the latest version, so a commit landing between the read
   and the write is evaluated next time; and the pass writes the run's `as_of` into the row's
   `pre_verified_as_of` (the `guard` task) or `post_verified_as_of` (`check`). On an incident or an
   unknown both stay.

**The guard's own acts.** Serverless Connect refuses `spark.databricks.delta.commitInfo.userMetadata`
(`CONFIG_NOT_AVAILABLE`, measured round 5), so a commit cannot be tagged as the guard's. Instead each
act (`setup`'s reconcile, `guard repair`) writes ahead: an `ops.guard_acts` row with the table id, the
version it read before acting, the identity it runs as, and the commits it will make in order, each as
an operation name with its `operationParameters` (constraint name and expression, property keys and
values, the restored version). Then it acts, then reads history from that version + 1. Rows whose
operation step 3 allows anywhere (a `score` `MERGE` or the agent's `WRITE` landing inside a hand-run
act) are set aside and judged as in step 3. The rest must equal the planned commits exactly, in order,
by name, parameters and `userName`; only then is the act complete and the observed list stored on its
row. Anything else (an extra non-append commit, other parameters, another user) leaves the act
unmatched, and those versions are judged as in step 3, so an interleaved tamper is an incident and
never recorded as the guard's. In the fallback, where the writer is the owner, a tamper must then
repeat the act's exact parameters to pass, which is a tamper that leaves the table as the act would.
A crash between the act and the completion mark is recovered by the next `check`, which does the same
match against the pending row; a match completes it, a mismatch is an incident. `DESCRIBE HISTORY`
carries `operationParameters` (measured by round 5 review and again round 6).

**On an incident.** `check` writes `ops.guard_incidents` once per `(table_id, first_bad_version)`:
the versions, operations, `userName`, timestamps, and the rows changed, taken as the snapshot diff
`VERSION AS OF (first_bad_version - 1) EXCEPT ALL` the latest, both ways, with `table_changes` rows added
where the change data feed recorded them. A tamper that turns the feed off first leaves no change data
(`DELTA_MISSING_CHANGE_DATA`, measured round 5) and the snapshot diff still holds the preimage (measured,
same run). It sets `open_incident`, fails the run and notifies once; while the incident is open, later
runs fail without a new row or a new notification, and one reminder goes out a day. Restoring the
property and constraints is no longer done by `check`: with rows that violate a CHECK, `ADD CONSTRAINT`
fails (`DELTA_NEW_CHECK_CONSTRAINT_VIOLATION`, measured rounds 4 and 5), and a half-restored table
cannot be repaired without unsetting `appendOnly` again. `check` changes nothing but `ops.guard_state`
and `ops.guard_incidents`.

**What holds writes meanwhile.** Delta does not: with the constraint gone a valid `INSERT` still runs
(measured round 4). The hold is read from every row of `ops.guard_state`, one per guarded table, so a
tampered `gold.signal` holds the recommendations writer too. `score` writes only when no row has
`open_incident` and every row's `pre_verified_as_of` equals its `as_of`; the agent writes only when no
row has `open_incident` and every row's `post_verified_as_of` equals the `as_of` it decides. So a
`guard` or `check` that could not read (F12 unknown) leaves the field behind and holds that hour's
writer without an incident row. The agent reads this through `gold.v_guard_hold`, a view over
`ops.guard_state` (identity, below); a read that fails or returns nothing is a refusal. `check` before
`score` means a tamper landing before :30 stops that hour's write; one landing between `check` and the
agent's :40 write is caught by the `check` after `score`, so the agent at :40 refuses. One window is left:
a tamper between the post-`score` `check` and the agent's read of `ops.guard_state` at :40, whose
recommendation row is written into the tampered table and is then visible to the next `check` as an
append after the bad version, judged by `guard repair` below.

**`weather-signal guard repair --table T`.** From an open incident, as one guard act:

1. `V_good` = `first_bad_version - 1`, from the incident row. The operator may pass `--to-version` for an
   earlier one, never a later one.
2. Candidates: `SELECT * FROM T EXCEPT ALL SELECT * FROM T VERSION AS OF V_good`. A candidate is kept
   when its key is absent at `V_good` and it satisfies every expected constraint; the rest go into the
   incident row as dropped.
3. `RESTORE TABLE T TO VERSION AS OF V_good`. Measured round 5 from the round 4 locked state
   (`appendOnly` true, constraint absent, one violating row): `RESTORE` ran with `appendOnly = true` and
   brought back the constraint and properties of `V_good`, and the violating row was gone.
4. `INSERT INTO T` the kept candidates from `VERSION AS OF <latest before step 3>` (measured: the valid
   append ran with the restored constraint in place).
5. Read state as `check` does; on a pass, complete the act, set `checked_version` to the act's last
   version, clear `open_incident`, record who ran it. On a fail, leave the incident open.

**Repair's reach.** `RESTORE` to `V_good` needs the data files that later commits removed, and
predictive optimization, on by default, runs `VACUUM` at `delta.deletedFileRetentionDuration`
(docs). `setup` sets that and `delta.logRetentionDuration` to 30 days on both job-owned tables (both
accepted by serverless at `CREATE TABLE`, measured round 6), and step 2 makes shortening either an
incident, so the window cannot be narrowed without being detected. `guard repair` therefore reaches an
incident within 30 days of its first bad version (read from the docs; not measured, since serverless
refuses `VACUUM RETAIN 0 HOURS` and `retentionDurationCheck`, measured by round 5 review). The incident
is detected within the hour and notified daily, so 30 days is the operator's window, and the README
states it. When `RESTORE` fails anyway, `guard repair --rebuild` takes the second route as one act:
rename `T` to `T_tampered_<version>`, create `T` through `setup`'s DDL (a new `id`, recorded by the
act), insert `V_good`'s rows rebuilt as the current rows minus the incident's "removed since `V_good`"
side plus its "present at `V_good`" side (the incident row stores both directions of the snapshot
diff), then the kept candidates. Designed, not measured; `test_guard_repair` covers it on the fake
catalog.

For a `replaced` incident the rows are in the dropped table: repair renames the replacement to
`T_replaced_<version>` and runs `UNDROP TABLE T` (measured round 5 as the owner: same `id`, rows back),
then runs step 2's candidate test over `T_replaced_<version>` and inserts the rows that are absent from
`T` and valid, so an hour written into the replacement before detection reaches the original. Then
`check`. `UNDROP` is the owner's act (it needs `MANAGE`, not measured as the principal), and only
inside the seven days Unity Catalog keeps a dropped managed table (read, not measured).
`guard ack --table T --through V` stays for a warning or a false positive: it rejects `V` above the
latest version or below the incident's last bad version, and refuses while a constraint is missing.
For a deliberate recreate, `guard ack --table T --adopt-id` records the current `id` and version as the
new baseline, as a guard act, and refuses unless step 2 passes on the table now.

**Who can rewrite the guard's own tables.** With two principals (identity, below), `ops` is writable by
the job principal and the owner only. The agent principal, the LLM-driven writer, holds `MODIFY` on
`gold.recommendations` and `gold.agent_runs` and nothing else, so it cannot clear `open_incident`, move
a cursor or touch `gold.signal` (measured round 6, below); it can still unset `appendOnly` on
`gold.recommendations`, which the guard detects. A tamper by the job principal or the owner that also
rewrites `ops` is not caught, and the README says so. In the one-principal fallback that gap covers the
agent too, and the README says that instead.

## What was measured for this design (2026-11-17)

| When | Check | Result |
|---|---|---|
| r1 | CLI identity, metastore, catalogs, grants | `admins`; no metastore root; `workspace`, `system`, `samples`; admins hold `CREATE_CATALOG` |
| r1 | Jobs, pipelines, apps, models, scopes, endpoints | none; 11 open-weight endpoints |
| r1 | `databricks bundle schema` (v1.26.0) | `schemas`, `volumes`, `catalogs`, `registered_models`, `secret_scopes`, `pipelines`, `jobs` with `health`, `timeout_seconds`, `run_as`, `permissions` |
| r1 | Previous Runs coverage, NYC, `gfs_seamless` | day1 from 2021-03-24, day7 from 2021-03-30; gap 2023-12-30 to 2024-01-25 |
| r1 | Weighted cost | `locations x max(1, days/14 x vars/10)` on four headers; 60 s window |
| r1 | `api.open-meteo.com` | TLS handshake timeouts; `previous-runs-api` answered |
| r2 | Live Previous Runs, 50 points, day1..7 | cost 50, 644,789 bytes, 77,340 gzipped |
| r2 | `put-secret --help`, `secrets list-scopes` | stdin accepted; empty list |
| r3 | `temperature_2m_previous_day8` and `day10`, NYC, 2026-11-14 to 11-19 | **accepted, every value null**; `day7` full |
| r4, 18:49 UTC | Stooq CSV, `stooq.com/q/d/l/?s=spy.us&d1=20130101&d2=20261117&i=d` and `stooq.pl/q/d/l/?s=xlk.us&i=d`, 10 s apart | both 200 `text/html`, 796 bytes: a JavaScript proof-of-work page (SHA-256 with four leading hex zeros, then `POST /__verify`); no CSV; same as the earlier `evidence/2026-11-17/stooq.csv` |
| reviewers r3 | Lead-fill boundary at 18:07, 18:35, 18:41 | last real hour fixed at 11-17 05:00 (`v - 24N h`); offset to the fetch grows one hour per hour, 13.1 to 13.7 h for N=4..7, 16.1 to 16.7 h for N=3; the drop when the next run lands is not measured |
| reviewers r3 | Service principal on Free Edition | created, OAuth secret issued, grants and warehouse `CAN_USE` applied; needs `databricks-sql-access` and `workspace-access` entitlements; with `SELECT`+`MODIFY` it unset `appendOnly`, updated, added and dropped constraints; `DROP TABLE` refused |
| reviewers r3 | `DESCRIBE HISTORY`, clustered table after `OPTIMIZE` and `VACUUM` | `CREATE TABLE, ADD CONSTRAINT, WRITE, MERGE, OPTIMIZE, OPTIMIZE, LIQUID TAGGING, VACUUM START, VACUUM END` |
| reviewers r3 | Previous Runs immutability, 805 values at 18:07 and 18:35 | none differ (one pair of fetches) |
| reviewers r2 | Lead fill at 17:55, 18:07, 18:24 UTC, NYC and Los Angeles | `previous_dayN` holds the latest run's value from a boundary 12.4 to 16.4 h before the fetch (in `valid_time - 24N h` terms); one model-run phase |
| reviewers r2 | ERA5, `models=era5`, NYC at 18:07 and 18:24 | mean null for D+6 and later; 11-11 mean present, max and min null at D+6 d 18 h |
| reviewers r2 | Files API, 60 keys x 3 writers x 3 runs | one 204 per key, winner's content kept, 120 x 409; **97 of the 409 bodies plain text `409 Conflict`; `databricks-sdk` `files.upload` raised `TypeError` parsing some** |
| reviewers r2 | Delta | inline CHECK in `CREATE TABLE` refused ("Only PRIMARY KEY and FOREIGN KEY constraints are currently supported"); `DROP CONSTRAINT` and `appendOnly = false` succeed for the owner; CHECKs reject NULL; insert-only `MERGE` inserts both rows of a duplicated source; named-marker `MERGE` works and repeats as a no-op |
| reviewers r2 | `exchange_calendars` default XNYS | `last_session` 2027-11-17 |
| reviewers r2 | Alpha Vantage `TIME_SERIES_DAILY` CDW at 18:08 | newest bar 2026-11-16 while the market was open |
| reviewers r2 | Yahoo with a browser User-Agent | 429 again at 18:08; six blocks in a row across rounds |
| reviewers r4 | Serverless Starter Warehouse `5614ef5d495acf76` | stayed in `STARTING` 12 minutes in the review and 300 s in the reproduction; the Lead's runs today saw it stall 20 to 40 minutes in `STARTING` twice; Databricks Connect serverless ran every statement |
| reviewers r4 | `DROP TABLE` then `CREATE TABLE` under the same name, as the owner | history restarts at 0, new `DESCRIBE DETAIL` `id`, rows gone, properties and constraint re-created; the round 4 cursor rule evaluates nothing |
| reviewers r4 | Rows violating `never_flip` after an unset and a drop, then the reconcile | `ADD CONSTRAINT` fails `DELTA_NEW_CHECK_CONSTRAINT_VIOLATION`; `appendOnly` back on blocks `UPDATE` and `DELETE`; a valid `INSERT` runs with the constraint absent |
| r5, 19:29 UTC, Connect serverless, owner | `spark.databricks.delta.commitInfo.userMetadata` by `spark.conf.set` and by SQL `SET` | `CONFIG_NOT_AVAILABLE`; history `userMetadata` null on every commit |
| r5, same run | Tamper sets `delta.enableChangeDataFeed = false` with the unset, then `UPDATE` | `table_changes` at that version fails `DELTA_MISSING_CHANGE_DATA`; `VERSION AS OF 2 EXCEPT ALL` the latest returns the preimage row |
| r5, same run | `RESTORE TABLE ... TO VERSION AS OF 2` from the locked state, `appendOnly = true` | ran in 9.1 s; constraint and properties of version 2 back; violating row gone; a valid row re-inserted from the pre-restore version ran under the constraint |
| r5, same run | `DROP TABLE`, `CREATE TABLE` same name, rename the replacement, `UNDROP TABLE` | `SHOW TABLES DROPPED` lists it; after `UNDROP` the `id` is the original and both rows are back |
| r5, same run | Connect session and statements | session in 2.9 s, each statement 0.4 to 9.1 s, 70.7 s for the whole probe; schema `workspace.design_ws_r5` dropped in `finally`, `SHOW SCHEMAS` empty after |
| r6, Connect serverless UDF (`mapInPandas`), owner | One `GET` each, no API key: `www.alphavantage.co/query?function=TIME_SERIES_DAILY&symbol=CDW` and `previous-runs-api.open-meteo.com/v1/forecast` (NYC, 1 day) | DNS resolved for both; Alpha Vantage `HTTP 200`, 189 bytes, the "apikey is invalid or missing" message, 0.1 s; Previous Runs `HTTP 200`, 998 bytes, 0.4 s; UDF Python 3.12.3. `system.access.outbound_network` held no rows for the day afterwards (framing round 2 reads it as logging denials). Serverless jobs compute, which `ingest` uses, is not the same path; the first `dev` ingest run confirms it |
| r6, same session | `CREATE TABLE` with `appendOnly`, change data feed and both retention durations at `interval 30 days`; `UPDATE` and `DELETE` on it | all four properties set; `delta.enableRowTracking = true` and deletion vectors on by default; `UPDATE` and `DELETE` fail `DELTA_CANNOT_MODIFY_APPEND_ONLY` |
| r6, same session | `information_schema.row_filters`, `column_masks`; `system.access.audit`, `table_lineage`, `system.query.history`, `system.storage.predictive_optimization_operations_history` as the owner | the two views answer, no rows; audit 4,018 rows for two days; lineage 96 table rows for two days; query history 458 rows for a day, none with `statement_text` redacted; predictive optimization history readable and empty |
| r6, Connect serverless as a throwaway service principal (M2M) | the agent principal's grant set on a table, a view, a function and two writable tables | session 1.7 s; reads, view and function over ungranted tables, history with `SELECT`, inserts all ran; `INSERT` and `ALTER` on the signal table, any access to the guard-state table, `DROP TABLE` refused; on its own table it shortened the retention and unset `appendOnly`. Principal deleted after the run (`probe_b.out`); `GRANT CREATE TABLE, CREATE MATERIALIZED VIEW ON SCHEMA` accepted |
| r6 | `ledger6.py`, arithmetic over this plan's ledger text | spacing and owed counts quoted in "The ledger" and "Owed tickers" |

Read, not measured: ERA5 "daily with 5 days delay"; Free Edition's quota shuts compute "for the rest
of the day, or possibly the rest of the month"; Alpha Vantage allows 25 requests a day, its reset
time unpublished.

## Unity Catalog layout and identity

Stage 3 runs `CREATE CATALOG IF NOT EXISTS weather_signal` once, by hand. Success sets the bundle's
`catalog` variable to `weather_signal` and adds a `resources.catalogs` entry; any error, including an
unknown answer, leaves `workspace`. The outcome is recorded in
`evidence/<date>/foundation/catalog-attempt.md`. The plan writes `<cat>` for the winner.

**Two principals: try each once, fall back (owner).** Stage 3 creates `weather-signal-runner` (the job
principal) and `weather-signal-agent` (the agent principal) with `databricks service-principals
create`, gives each the `workspace-access` and `databricks-sql-access` entitlements and an OAuth
secret, and opens a Connect session as each. Each step's outcome goes into
`evidence/<date>/foundation/sp-attempt.md`. Round 6 ran the agent path end to end on this workspace as
a throwaway principal (`scratch/design6/probe_b.out`, measured): created, entitled, secret issued,
Connect serverless session as it in 1.7 s, `current_user()` the principal. With the grants below it
read a table, read a view over a table it had no grant on, ran a SQL table function over another such
table (views and functions resolve with their owner's rights, so the agent needs no grant on `ops` or
`silver`), read `DESCRIBE HISTORY` with `SELECT` alone, and inserted into its two tables. It was
refused `INSERT` and `ALTER TABLE` on the signal table (`PERMISSION_DENIED`, no `INSERT` or `MODIFY`)
and every read and write of the guard-state table (`INSUFFICIENT_PERMISSIONS`), and `DROP TABLE` on its
own table (no `MANAGE`). With `MODIFY` on its own table it could shorten the retention and `UNSET
TBLPROPERTIES ('delta.appendOnly')`, which history records as `SET TBLPROPERTIES` and `UNSET
TBLPROPERTIES` with the keys in `operationParameters`; so the guard still covers
`gold.recommendations`. The throwaway principals were deleted after each run; the plan keeps none, and
stage 3 creates both by name. The job principal's path was measured in round 3 through the warehouse
(entitlements, secret, grants); its Connect session is stage 3's.

| Piece | Two principals | Fallback: one principal (job principal, or the owner) |
|---|---|---|
| bundle variables | `runner: service_principal_name: <runner app id>`, `agent: <agent app id>` | `runner` as before; `agent` unset |
| `prod` `run_as` | `${var.runner}` | same variable |
| secret scope `weather-signal` | `READ` for the runner; owner `MANAGE`; nothing for the agent | runner `READ` or owner only |
| job principal grants | `USE CATALOG`; `USE SCHEMA`, `CREATE TABLE`, `CREATE MATERIALIZED VIEW` on `bronze`, `silver`, `gold` (the pipeline runs as it and creates its tables; the grant statement was accepted, measured round 6); `USE SCHEMA`, `CREATE TABLE`, `SELECT`, `MODIFY` on schema `ops`; `READ VOLUME`, `WRITE VOLUME` on `bronze.raw` and `bronze.ledger`; `READ VOLUME` on `bronze.seed`; `SELECT` on schemas `silver` and `gold`; `MODIFY` on `gold.signal`; `EXECUTE` on `gold.cdw_signal` and the functions. No `MODIFY` on `gold.recommendations` or `gold.agent_runs`: the guard reads their history with `SELECT` (measured) | the same, plus `MODIFY` on `gold.recommendations` and `gold.agent_runs` |
| agent principal grants | `USE CATALOG`; `USE SCHEMA`, `SELECT`, `EXECUTE` on schema `gold`; `MODIFY` on `gold.recommendations` and `gold.agent_runs`. Nothing on `bronze`, `silver`, `ops` or any volume | none; the agent uses the runner's identity |
| agent's Connect credential | profile `weather-signal-agent` in `~/.databrickscfg` (mode 600), M2M client id and secret | profile `weather-signal` (the owner's U2M) or the runner's M2M profile |
| what it buys | the LLM-driven writer cannot touch `gold.signal` or `ops`; history and lineage name which identity wrote | none; the README names the gap: the agent can rewrite the guard's own tables |
| I2 guard | detection and restore on both tables, the same in both columns | same |

The hold read by the agent is `gold.v_guard_hold`, a view owned by the job principal over
`ops.guard_state` that returns one row: any `open_incident`, and the smallest `post_verified_as_of`.
Schema-level grants on `ops` and `gold` mean a table added later gets the same rights, which per-table
grants would let it escape. `gold` holds what consumers read; `ops` holds the guard's three tables and
the pipeline's published event log `ops.pipeline_events`.

**The system of record survives the bundle.** `bronze.raw`, `bronze.ledger`, `bronze.seed` and the
`bronze`, `silver`, `gold`, `ops` schemas are bundle resources in `prod` with `lifecycle.prevent_destroy:
true` (the field is in the saved bundle schema for schemas, volumes and pipelines; measured from
`bundle-schema.json`). Whether `bundle destroy` drops a non-empty schema or managed volume is not
documented anywhere this plan found, and `UNDROP` covers tables, not volume files, so the flag is set
rather than the behaviour relied on. Pipeline-owned tables may go with the pipeline; they rebuild from
the envelopes (F20). `test_bundle_schema.py` asserts the flag on each.

Free Edition limits one active pipeline per type, so `dev`'s is triggered by hand and the integration
test skips with a reason when `prod`'s update is running.

| Target | Mode | Schemas | Schedules |
|---|---|---|---|
| `dev` | `mode: development` | `dev_bronze`, `dev_silver`, `dev_gold`, `dev_ops` | paused |
| `prod` | `mode: production`, `run_as: ${var.runner}`, `permissions` explicit | `bronze`, `silver`, `gold`, `ops` | live |

Objects: volume `bronze.raw` (gzipped envelopes, never rewritten or deleted by code); volume
`bronze.ledger` (Alpha Vantage slot files); volume `bronze.seed` (`metros.csv`, `sessions.csv`);
pipeline tables in `bronze`, `silver`, `gold`; job-owned append-only `gold.signal` and
`gold.recommendations`; the agent's append-only `gold.agent_runs` (defined in products/agent); guard-owned
`ops.guard_state`, `ops.guard_acts` and `ops.guard_incidents`; the pipeline's `ops.pipeline_events`;
registered model `gold.cdw_signal`, alias `champion`; SQL functions `gold.fn_agent_inputs`,
`gold.fn_forecast_index`, `gold.fn_prices`; views `gold.v_recommendation_audit` and
`gold.v_guard_hold`; secret scope `weather-signal`, key `alphavantage-api-key`. No partitions;
explicit liquid clustering keys on time-keyed tables.

**Lineage.** Unity Catalog records the pipeline's and jobs' lineage on its own. The analysis notebook
logs the training tables as MLflow dataset inputs when it registers `gold.cdw_signal`, so a
recommendation's `signal_model_uri` leads to its training data. The volume writes (REST `PUT`s from the
job and the Mac) carry no platform lineage; the envelope's `source`, `request` and `fetched_at` stand in
for it, and the README says so.

## Compute backends, and a slow warehouse

The SQL warehouse is in no hourly path and no test. Measured today: the Serverless Starter Warehouse
sat in `STARTING` for 12 minutes, 300 s and twice for 20 to 40 minutes, while Databricks Connect
serverless opened a session in 2.9 s and ran every statement.

| Job or caller | Backend | When it is slow or down |
|---|---|---|
| `weather-signal-ingest` (:05) | one Python task on serverless jobs compute; Files API over REST; no Spark, no SQL; both hosts reached from a serverless Connect UDF (measured round 6) | `timeout_seconds` 600; the Mac's :20 fallback lands weather; an Alpha Vantage slot not sent within 5 minutes of its claim is recorded `not_sent` (see the ledger); Alpha Vantage refused from serverless is F6a |
| `weather-signal-score` (:30) | pipeline task on serverless pipeline compute; `check`, `score`, `check` as Python tasks on serverless jobs compute through the task's Spark session | `timeout_seconds` per task; a run still going at the next :30 makes that run skip (F16); no signal, so no recommendation (gap rule) |
| `weather-signal-setup`, `guard repair`, `guard ack` | the CLI on the Mac through Databricks Connect serverless, profile `weather-signal` | 120 s to first result, then fail and say so; nothing half-done is left unrecorded, since each is a guard act |
| agent (Mac, :40) | Databricks Connect serverless | 120 s to first result, polled to :55, then no decision (F13) |
| integration tests, stage 3 probes | Databricks Connect serverless | the test skips with the timeout as its reason; the release gate needs a passing run |
| owner's ad hoc SQL, any later dashboard | the SQL warehouse | not this slice's concern; a probe that tries the warehouse waits 300 s, then runs on Connect and records which ran |

The statement API's named markers were measured through the warehouse in round 2; the agent's `MERGE`
uses Connect `args=`, which stage 3 probes on Connect before the agent is built. Serverless jobs
compute start time is not measured; the first week's `RUN_DURATION_SECONDS` sets the `health` rule.

## The fifty metros and their weights

Unchanged. The 50 largest MSAs by the Census Bureau's Vintage 2025 estimate, each at its first
principal city's internal point from the 2024 Places Gazetteer, weighted by share of 188,642,133;
rank 50 Hartford, rank 51 Buffalo out. `scratch/build_metros.py` and `scratch/metros_top50.csv` move
into the repository as `seed/`. Fixed weights for the whole history.

## Ingestion

| Feed | Endpoint | Writer | Cadence |
|---|---|---|---|
| ERA5 observed, 3 daily vars, `models=era5` | archive API | backfill: Mac; steady: job, Mac fallback | backfill 1991-01-01 on; steady daily at 03:05, last 14 days |
| Forecasts at lead, `gfs_seamless`, `temperature_2m` and `previous_day1..7` | Previous Runs API | backfill: Mac; steady: job, Mac fallback | backfill 2021-03-24 on; steady hourly, `forecast_days=8`, `past_days=1` |
| CDW daily | Alpha Vantage `TIME_SERIES_DAILY` compact | job only | 22 calls on a session day, every slot but `22` and `23`, less any slot carrying an owed SPY or XLK call (owner's 22 + 1 + 1, on summer, winter and half days alike); 24 on a day with no new session, when slots `22` and `23` find their bar landed |
| SPY, XLK daily | Alpha Vantage `TIME_SERIES_DAILY` compact | job only | one call each a session day: SPY in slot `22`, XLK in slot `23`, after the US close; owed only once its own slot has passed, then carried on the next CDW slot |
| CDW, SPY, XLK history | Yahoo `v8/finance/chart/{T}`, `interval=1d` | Mac, once per ticker, retried until it lands | 2013-06-27 on |

Normals use 1991 to 2020 (owner). The live weather feed is the Previous Runs API because the model is
fitted on forecasts at a fixed lead and live features must be the same lead from the same model.

### Forecast `known_at` follows the model run

Open-Meteo does not return the run that produced a value. The design bounds it: the value under
`previous_dayN` for valid hour `v` came from a run initialised no later than `v - 24N h`, so

    known_at = (v - 24N h) + P

`P` is the time from the latest a producing run can have started to its values being served by the
Previous Runs API, taken as the worst case over the six-hour run cycle.

**What is measured, and what is not.** In `v - 24N h` terms the last real value sits at one absolute
hour (11-17 05:00 for N = 4 to 7) across fetches at 18:07, 18:35 and 18:41, so its distance from the
fetch grows one hour per hour: 13.1 to 13.7 h for N = 4 to 7, 16.1 to 16.7 h for N = 3 (measured).
That is the rising half of a sawtooth that drops when the next run is served. The peak, just before a
new run lands, is expected near 16.7 + 6 = 22.7 h; it is not measured, because every fetch so far
sits in one phase of the cycle. Fetching at 00:40, 06:40, 12:40 and 18:40 would not find it: those
times are equal modulo 6 h and sample the same phase (round 3 had this wrong).

**Measuring `P`.** The hourly ingest already fetches at :05 every hour, six points in each six-hour
cycle, so the peak falls within an hour of one of them. `weather_signal.asof.lead_boundary(envelope)` reads one envelope and, for
each `N`, returns `fetched_at - (v_last - 24N h)`, where `v_last` is the last valid hour whose lead-`N`
value differs from the lead-0 value in the same envelope. `P` is the maximum of that over 72 hours
of hourly envelopes (72 samples, each cycle position 12 times), plus a 2-hour margin that covers the
hour between samples, with no floor, **rounded up to a whole hour**, so every `known_at` falls on
the hour and a value is landable at the `:05` fetch of its `known_at` hour and visible at that hour's
`:30`, live and in the backtest alike (unrounded, a `known_at` of `hh:05:17` lands an hour late live
while `visible` treats it as known at `hh:30`). It is fixed before the backtest is run and recorded with
its evidence query; until then the provisional value is **`P = 30 h`**, above the expected peak by
seven hours.

**Drift after `P` is fixed.** `check` computes `lead_boundary` on each hour's envelope and warns when the
largest over the last 24 hours plus 2 h exceeds `P`; it also reports, per lead, the largest
`fetched_at - known_at` of the first sightings landed in the last 24 hours and warns above 1 h. Either
warning means the backtest's `known_at` may be earlier than the live path saw; `P` is then re-measured
and the backtest rerun, which the README names as the operator's step.

**Both outcomes.**

- If the measured peak plus margin is at most 25 h, every lead-`k+2` value for a target is visible at
  every `:30` of its decision day, and the decision day is the UTC date (below).
- If it is more, say `P = 28 h`, the lead-`k+2` value for the last hour of `t + k` has `known_at =
  (t - 1) 23:00 + 28 h - 24 h = t 03:00`, so it is invisible at 00:30, 01:30 and 02:30 UTC for every
  horizon (computed by the reviewers and by `test_decision_day`). Those hours do not score
  `stale_forecast`, and they do not move to a different lead: they belong to the previous decision
  day, defined in "The fitted lead and the decision day". With `P = 30 h` the hours are 00:30 to
  04:30.

The same rule drops lead fill: a `previous_dayN` value is landed in silver only when its `known_at <=
fetched_at`. One silver check guards against a `P` set too low: within one envelope, after that
filter, a run of six or more consecutive valid hours at one lead whose values equal the envelope's
lead-0 values is the fill signature, and fails the update. The run length needs a window over the
envelope, which a row expectation cannot hold, so `silver.v_forecast_fill_runs` (a view over the landed
rows of each envelope joined to that envelope's lead 0 from bronze) computes it with
`weather_signal.transform.fill_runs`, and `silver.forecast_fill_check`, a materialized view over it,
carries the `fail` expectation on its `max_run < 6` column. Fill is wholesale (every hour past the
boundary equals the latest run), so six in a row is its shape, while a real value equal to the latest
run by chance at 0.1 °C resolution does not run six hours (expected; the reviewers' payloads are the
fixtures). At a correct `P` the check finds nothing; it fires only if `P` is mistyped or drifts below
the boundary. It reads lead 0 from the envelope's body in `bronze.raw_envelopes`, not from silver.
The round 3 `+12 h` bound is dropped: after the filter it could never fire.

### `silver.forecast_hourly` holds first sightings

Previous Runs values do not change once real (805 values compared across two fetches: none differ,
measured, one pair), so the key is `(cbsa_code, valid_time, lead_days)` without `fetched_at`, and only
the first sighting is kept: an `AUTO CDC` SCD1 flow sequenced by `-unix_timestamp(fetched_at)`, so the
earliest envelope wins deterministically within a micro-batch and across a full refresh, with no
watermark constant tied to `past_days` and `forecast_days`. That is about 350 new rows an hour (50
points x 7 leads x 1 matured hour). Lead 0 is not a model feature and does not enter this table;
`silver.forecast_latest` is a materialized view over the newest envelope only, for the UI and the
rationale.

### The price adapter

`PriceSource.fetch(ticker, start, end) -> RawResponse`, with `AlphaVantageDaily` and
`YahooChartDaily`; parsing in `weather_signal.ingest.price_bars` returns
`(ticker, trade_date, open, high, low, close, volume)`. Returns use the unadjusted `close` from both
sources, in the backtest and live alike; dividends drop the price on ex-dates for the signal and
buy-and-hold equally, and the analysis says so. A daily move past 40% fails the pipeline as a split.
A bar for session `s` is complete when `fetched_at >= close(s) + 15 min`.

**Alpha Vantage: CDW 22 hours, SPY and XLK once a day (owner).** 24 calls a day, one each hour, from
the job only. A fixed table maps slot to ticker: `22` is SPY, `23` is XLK, every other slot is CDW. The
two index slots sit after the US close (21:00 UTC in winter, 20:00 in summer, earlier on half days),
so the bar of session `t - 1` is first seen on the evening of `t - 1` and is visible at every `as_of`
of decision day `t` (round 4 placed them at `12` and `13`, which held 13 of 24 hours a day at `P <=
25 h` and 8 at `P = 30 h`; reproduced in round 4).

**Owed tickers.** A ticker's due session at a time `τ` is the latest session whose close plus 15
minutes precedes the start of the ticker's most recent own slot (`22` for SPY, `23` for XLK) at or
before `τ`; every close is at or before 21:00 UTC, so on a session day the due session from that
evening on is that day's. A ticker is owed at slot `HH` only when its own slot for the due session
has passed and no result file from that slot on holds the due session's bar. Before claiming slot
`HH` the job reads the slot table's ticker. On slot `22` or `23` it calls that ticker unless the due
session's bar has already landed (a weekend or holiday evening), in which case the slot calls CDW. On a
CDW slot it calls an owed ticker instead, SPY first when both are owed and then turns, at most three
carried calls per ticker per session, so a bar Alpha Vantage never serves cannot starve CDW for more
than six hours. Round 5's rule measured "owed" from the close, so on a summer day (close 20:00 UTC)
slot `21` carried SPY and slot `22` called it again, and a half day carried both before their slots
(reproduced in round 5). `scratch/design6/ledger6.py` gives, with no failures and a serving lag of 0
or 1 h: winter, summer, winter half and summer half days all 22 / 1 / 1 under this rule, against 22 /
1 / 1, 21 / 2 / 1, 20 / 2 / 2 and 20 / 2 / 2 under round 5's; a Saturday 24 / 0 / 0. The evidence is
the slot result file `bronze.ledger/alphavantage/{yyyy-mm-dd}/{HH}.result.json`, written by
`put_if_absent` after every claimed slot with the ticker, `sent_at` (null when the request was not
sent), the outcome (`landed`, `invalid`, `rate_note`, `timeout`, `not_sent`) and, when landed, the
newest bar date. A result file that is missing or unreadable counts as not landed, so an unknown costs
at most one extra call on a CDW slot, never a 25th. This covers a failed or skipped SPY or XLK call (a
rate note, a timeout, an unknown `PUT`, a skipped run) and a bar Alpha Vantage has not served yet; CDW
loses that hour, which the next CDW hour repairs, since every response carries the last 100 sessions.

**When Alpha Vantage first serves a bar is unmeasured.** At 18:08 on 11-17 its newest CDW bar was 11-16's
(measured once); the hour after the close is not. `scratch/design5/slots5.py` computes the hold hours
from the rules above with the serving lag `L` after the close as a parameter (arithmetic, not
observed): at `P <= 25 h`, zero hold hours for `L` up to 1 h in winter and summer; 2 in winter and 1 in
summer at `L = 2.5 h`; 5 and 4 at `L = 6 h`, because the 22:05 and 23:05 calls miss and the carried
calls land after midnight. At `P = 30 h` the decision day starts at 05:30 and every `L` up to 6 h gives
zero. The round 4 slots give 13 and 8 at every `L`. **Monday:** the previous session is Friday, whose
bar the Friday 22:05 and 23:05 calls see, so Monday holds no hour under these slots (`slots5.py`: 0 at
both `P`); under the round 4 slots Monday also held none, since Saturday's 12:05 call already saw
Friday's bar, so the reproduction's expectation of a Monday hold does not follow from the rules. A
session after a holiday behaves as Monday.

**Stage 3 confirms it.** The 22:05 SPY and 23:05 XLK envelopes of the first ten sessions each record
whether they hold that session's bar; `silver.first_seen` gives each bar's first-seen time, so the
serving lag per session and per ticker is a query, and the stage 3 exit names its largest value and the
hold hours it implies at the measured `P`. `check` reports, per decision day, the hours held for
`stale_prices` and the owed calls carried, and warns when a day holds an hour with no failed call
behind it, which is what a lag past 23:05 looks like.

**The ledger.** Per UTC day in `bronze.ledger/alphavantage/{yyyy-mm-dd}/{HH}.json`, claimed by
create-if-absent upload before the call; slot names `00` to `23` only, so a 25th claim in a UTC day
has no name and is refused before the network. The claim records its time. **Spacing is from the
previous day's recorded `sent_at`:** after claiming, the job reads the same slot's result file of the
day before and waits until its `sent_at` + 24 h, then sends. When that result file is missing or
unreadable, the anchor is the previous claim + 5 minutes, the latest that request can have left;
when it records `sent_at` null, or the slot had no claim, nothing was sent and there is no wait. The
request is never sent more than 5 minutes after its claim: a wait that would pass that is not sent,
and the slot's result file records `sent_at` null and outcome `not_sent` with reason `spacing`, so a
refused claim is on record, frees the next day from any wait, and is never confused with a call. That
makes each slot's sends at least 24 hours apart, so any 24-hour window holds at most 24 calls whatever
the reset. Round 5's rule (claim at least 24 h 5 min after the previous claim) could not run on a fixed
`:05` cron: the gap between claims is 24 h plus the difference of two start latencies, seconds, so it
refused nearly every other day (reproduced in round 5; `ledger6.py`: 183 of 365 calls a slot if a
refusal leaves no record, 1 of 365 if it does). Under this rule (`ledger6.py`, 365 days, all 24
slots): start latency 0 to 60 s, 365 of 365 calls a slot, wait mean 31 s, max 64 s; 10 to 120 s, 365
of 365, max 125 s; with 2% of runs 4 to 9 minutes late, 355 to 363 of 365, the shortfall being the day
after each late run; with 1% of result files lost, 357 to 364. The largest count in any 24-hour window
was 24 in every case. Seven days started at `:05:30 ± 30 s` give seven calls under this rule and one or
four under round 5's, which is `test_av_ledger`'s case. A late run does not ratchet the slot: the day
after it is either sent (wait under 5 minutes) or recorded not sent, and the day after that has no
anchor. There is no spare slot and no retry inside a slot: the reset time is unpublished and
unmeasured. The 25th call of
the allowance stays unused as the margin. The Mac does not call Alpha Vantage, so the key lives in the
secret scope (put from the file through stdin) and nowhere else in the running system; the `apikey`
parameter is removed from the envelope, no URL is logged, and an exception's message is rebuilt
without the URL. A 200 without `Time Series (Daily)` (a rate note) fails validation and lands nothing.

**History: one Yahoo backfill per ticker, retried until it lands (owner).** Alpha Vantage's free
key serves 100 sessions, so the 2013-06-27 onward histories of CDW, SPY and XLK come from Yahoo once,
from the Mac (the only writer measured to reach Yahoo; it has returned 429 on seven of seven recent
tries). The backfill has no attempt limit: a 429 or timeout backs off across runs through a state file
(`~/.local/state/weather-signal/history.json`), per ticker, 10 minutes doubling to 6 hours and
staying there, with jitter, until the ticker's full history lands and validates; then that ticker is
never fetched from Yahoo again. A 200 whose body fails validation (a short history, a missing session
inside the calendar) is a different outcome: it is logged once as `history_invalid` with the reason,
and that ticker is retried once a day at the :20 Mac run of 04:20 UTC, not on the throttle schedule.
Stage 4's analysis does not start until all three have landed. The Mac writes the state file's summary
to `bronze.ledger/yahoo/{yyyy-mm-dd}/{HH}.json` each run through `put_if_absent`, and `check` reads the
newest: a ticker pending 3 days warns, 14
days fails and notifies the owner with the outcome counts (throttled, invalid), which is the point where
the owner's "until it lands" is his to revisit. Stooq was dropped by the owner after both probe calls
received a proof-of-work page (measured above). The README credits Open-Meteo (CC BY 4.0), Alpha
Vantage for daily CDW, SPY and XLK prices, and Yahoo Finance for the one-time histories.

### Price `known_at`, and the minimum across sources

- Alpha Vantage bar: the first `fetched_at` of an Alpha Vantage envelope containing it.
- Steady bar (Alpha Vantage, any ticker): the first `fetched_at` of an envelope containing it.
- Yahoo history bar: `close(s) + 24 h`, conservative against
  the one sample (11-16's close was the newest at the 11-17 open and at 18:00), until stage 3
  replaces it with the largest first-seen lag over two weeks of the steady feeds.
- `silver.prices_daily` is a materialized view, one row per `(ticker, trade_date)`: `close` is the
  primary source's first-seen close (Alpha Vantage for all three tickers; a later
  envelope with a different close for the same bar is counted as a revision and warns, and never
  replaces it), and `known_at` the minimum over every source whose first-seen close agrees within
  0.5%. A disagreeing source lends no time and warns; `check` reports the number of sessions in the
  last 30 with a disagreement as a metric, and fails above five. The 100 sessions Alpha Vantage
  returns at launch keep their history times and stay visible to the backtest.

Price features do not depend on when a bar was first seen: at a decision on session `t` they use
closes through the **previous session** (the calendar's session before `t`, not the calendar day) for
every ticker, and `visible` must confirm each is known, else `stale_prices`. Every `as_of` of one
decision day therefore sees the same price features once the previous session's bars are first seen,
which with SPY and XLK called on the evening of `t - 1` is before the decision day's first hour
(arithmetic above, at a serving lag up to 1 h). The stated parity break is the remainder: when Alpha
Vantage serves late or the evening calls fail and the carried calls land after the decision day has
begun, the early live hours of `t` hold for `stale_prices` while the backtest, deciding at 21:30, sees
the bar. Conservative, counted in `check`, and cases in `test_features_parity`.

### Landing, validation and idempotency

Validated responses land as gzipped envelopes: `source`, `request` (no credentials), `slot`, `host`,
`fetched_at`, `http_status`, `ratelimit_cost`, `body_sha256` over the exact bytes, and `body_text`.

Validation (`weather_signal.ingest.validate`, pure): parseable JSON (an HTML page or any other body is a
miss). Previous Runs: 50
locations, the expected hour count, no nulls in `temperature_2m` or in any `previous_dayN` whose
`known_at <= fetched_at`. ERA5 steady: 50 locations, 14 days, and per variable a null suffix of at
most 10 days (measured: up to six days of null mean, a seventh with null max and min); a null before
the suffix lands the envelope with `flag = interior_null` and a warn, and that day is not first-seen
until a later envelope carries it, so one missing mid-window value does not stop 14 days of landing.
Prices: the ticker, `Time Series (Daily)` or `chart.result` present, at least five sessions,
newest at most two sessions behind the fetch. A failed check lands nothing and logs why.

Path: `/Volumes/<cat>/bronze/raw/{source}/{yyyy}/{mm}/{dd}/{HH}/{key}.json.gz`, where `slot` is the
`as_of` hour for hourly feeds, the day for ERA5, the span for backfill and the Yahoo histories, and `key` is
the sha256 of `{source, endpoint, params without credentials, slot}`.

**The upload is the compare-and-set (measured).** 60 keys, three writers each behind a barrier, three
runs: one 204 per key, the winner's content kept, 120 losers got 409. 97 of those 409s carried a
plain-text body, and the SDK's `files.upload` raised `TypeError` parsing some. The design does not use
`files.upload`: `weather_signal.ingest.files.put_if_absent` sends `PUT /api/2.0/fs/files{path}
?overwrite=false` itself, with the SDK's `Config.authenticate()` headers, and classifies on status
alone: 2xx created, 409 exists, anything else or no response unknown. The body is never parsed. The
same helper claims ledger slots. Unknown means refetch next attempt for an envelope and no call for a
ledger slot.

### Backfill and the Open-Meteo ledger

ERA5 1991 on, about 14,000 weighted calls; Previous Runs 2021-03-24 on, about 5,900. The driver keeps
the Mac's IP to 400 a minute, 4,000 an hour and 7,000 a UTC day, below the free 600, 5,000 and
10,000 and the 300,000 a month, reading `X-RateLimit-Remaining` for the minute and a ledger rebuilt
from envelopes plus a local file of failed and fallback calls for the hour and day. About three UTC
days, expected. Steady state: 24 Previous Runs calls (cost 50) and one ERA5 call a day.

### Retries and storage

Open-Meteo: 3 attempts, 2 s, 8 s, 30 s with jitter, `Retry-After` up to 120 s, 30 s connect and 60 s
read timeouts, on connect errors, timeouts, 429 and 5xx. Alpha Vantage: one attempt; the next hour is
the retry. Yahoo history: the cross-run backoff above, without an attempt limit. Storage: 77 KB gzipped an hour for weather, about 0.7 GB
a year; measured after a week in stage 3, retention the owner's decision; code deletes nothing.

### The session calendar

`sessions.csv` is generated with `exchange_calendars.get_calendar("XNYS", start="2013-01-01",
end="2035-12-31")`, past the library's default end of 2027-11-17. Holidays past the exchange's
published years come from the library's rules and can be wrong. `trade_date in silver.sessions` fails
the update only for dates inside the generated range; a date past it warns. `check` warns when the
calendar ends within 180 days, and the README says to regenerate it yearly.

## `as_of`

One grid: **minute 30 of each UTC hour**. Live decides at every point; the backtest decides at
**21:30 UTC on each session**, a point on the same grid that falls after the close in both DST
regimes (20:00 or 21:00 UTC) and after half-day closes. Every backtest instant is a live instant,
and every live instant maps to a decision day (next section); the parity test compares like target
dates at like leads within one decision day.

| Minute | Who | What |
|---|---|---|
| :05 | job `weather-signal-ingest` | Previous Runs, Alpha Vantage (slot's ticker), ERA5 at 03:05 |
| :20 | Mac | weather fallback if missing; Yahoo history while any ticker is pending |
| :30 | job `weather-signal-score` | pipeline `refresh`, `score` at `as_of = HH:30`, `check` |
| :40 | agent (Mac, products/agent) | reads `fn_agent_inputs(HH:30)`, writes recommendations |

## The fitted lead and the decision day

Each `as_of` belongs to one **decision day**:

    D(as_of) = UTC date of (as_of - max(0, P - 25 h))

Horizon `k` is the target `D + k`, and its feature is the lead-`k+2` forecast, at every hour. The
last hour of `D + k` at lead `k + 2` has `known_at = D + (P - 25 h)`, so by construction it is visible
at every `as_of` in decision day `D`, and every `as_of` in `D` sees the same feature values for a
target. `features.build(decision_day, target_date, tables)` takes the decision day, not the
instant, which is what makes the live hours and the backtest one computation.

- `P <= 25 h`: `D` is the UTC date of `as_of`; nothing shifts.
- `P = 28 h`: `as_of` from 00:30 to 02:30 UTC belongs to the previous UTC day; at those hours horizon
  0 is yesterday's date, and `score` writes no row for it: `weather_signal.asof.horizons(as_of, P)`
  returns the horizons whose target date is not before the UTC date of `as_of`, so the frame has six
  rows (horizons 1 to 6) for three hours a day and seven otherwise. `check`'s "signal rows exist" test
  and the agent read the same function, so six rows is not a gap; the outlook shows six dates and the
  UI says why.
- `P = 30 h` (provisional): the same for 00:30 to 04:30.

The backtest decides at 21:30 UTC on session `t`, and `D(21:30 on t) = t` for any `P` below 46.5 h.
An hour-dependent lead (the smallest lead visible at that hour) was rejected: under `P = 24 h` it
differs from `k + 2` at 23:30 (`k + 1`), so one score in 24 would use a lead the model was not
fitted on, and at a larger `P` more.

`previous_day8` is accepted by the API and returns only nulls (measured), so horizon 6 has no lead-8
input. Horizon 6 is capped at every hour: `score` writes a `hold` row with reason
`horizon_unavailable`, the outlook still shows seven dates, and the UI marks the seventh. Lead 7 for
horizon 6 has `known_at = D 23:00 + (P - 24 h)` for the target's last hour, visible within `D` only
if `P <= 22.5 h`; the expected peak is 22.7 h before margin, so the cap is permanent unless the
measured `P` says otherwise, and the owner question of round 3 is withdrawn.

## The declarative pipeline

Serverless, triggered, `pipelines/weather_signal.py` over plain PySpark in `weather_signal.transform`.
Expectation counts come from the event log, published as `ops.pipeline_events`. A failing flow does
not stop parallel flows, so "last good version" holds per table.

| Table | Kind | Key | Expectations (action) |
|---|---|---|---|
| `bronze.raw_envelopes` | streaming, Auto Loader, explicit schema, gzip | path | `sha2(body_text, 256) = body_sha256` (drop); `http_status = 200` (drop); `body = parse_json(body_text)` |
| `silver.metros` | MV | `cbsa_code` | 50 rows, weights sum to 1, continental box (fail) |
| `silver.sessions` | MV | `session_date` | from `sessions.csv`; `end_date` column |
| `silver.weather_observed_daily` | streaming, AUTO CDC SCD1 by `fetched_at` | `(cbsa_code, date)` | bounds, order (drop); `known_at` bound (warn until stage 3 measures two weeks of lags, then fail) |
| `silver.first_seen` | MV, one parameterised view | `(source, entity, date)` | first `fetched_at` at which ERA5 has all three variables non-null for all 50 points, or a price source holds the bar |
| `silver.forecast_hourly` | streaming, AUTO CDC SCD1 sequenced by `-unix_timestamp(fetched_at)` | `(cbsa_code, valid_time, lead_days)` | bounds (drop) |
| `silver.v_forecast_fill_runs` | view, per envelope | `(envelope, cbsa_code, lead_days)` | none; `max_run` of consecutive landed hours equal to the envelope's lead 0, by `transform.fill_runs` |
| `silver.forecast_fill_check` | MV over the view | `(envelope, cbsa_code, lead_days)` | `max_run < 6` (fail) |
| `silver.forecast_daily` | MV | `(cbsa_code, target_date, lead_days)` | 24 hours (drop) |
| `silver.forecast_latest` | MV, newest envelope | `(cbsa_code, valid_time)` | none |
| `silver.prices_raw` | streaming, append | `(source, ticker, trade_date, fetched_at)` | `close > 0`, high/low order (drop) |
| `silver.prices_daily` | MV | `(ticker, trade_date)` | primary source's first-seen close; revision (warn); `known_at` minimum over agreeing sources; `abs(return) < 0.4` (fail); in calendar (fail inside range, warn past it); sources disagree (warn); `known_at` bound (fail) |
| `gold.temp_index_daily` | MV | `date` | `n_metros = 50` (drop) |
| `gold.normals` | MV | `day_of_year` | 1991 to 2020; 366 rows (fail) |
| `gold.forecast_index` | MV | `(target_date, lead_days)` | `n_metros = 50` (drop) |

The `known_at` bounds, each a lower bound from the source's own timestamps:

| Table | `known_at` | Bound (fail if earlier) |
|---|---|---|
| ERA5 steady | `silver.first_seen`, all three variables | `date + 5 d` (ERA5T's documented delay), warn; replaced by the smallest of two weeks of measured 03:05 first-seen lags, then fail |
| ERA5 backfill | `date + 8 days` | `date + 5 d` |
| forecast, lead `N` | `valid_time - 24N h + P` | none by bound; the fill signature checks the same rule from the envelope's lead 0 |
| prices, any source | first-seen or `close + 24 h`; minimum across agreeing sources | `close(trade_date) + 15 min` |

ERA5T values are revised for about two months and normals overlap the 2013 to 2020 analysis window;
both are stated in the notebook. The ERA5 backfill constant moves from seven days to eight, since the
seven-day constant had six hours of margin on the measured max and min.

## The jobs

Serverless, `max_concurrent_runs: 1`, queueing off, per-task `timeout_seconds`, a `health` rule on
`RUN_DURATION_SECONDS` at twice the first week's median, notifying the owner, `performance_target:
STANDARD` (the quota has no published number, and nothing here needs a fast start; the egress probe ran
`PERFORMANCE_OPTIMIZED`, so the first week's durations are measured under the chosen target).

**How the code reaches serverless.** The bundle's `artifacts.weather_signal` builds the wheel with `uv
build --wheel`. Each job declares `environments: [{environment_key: default, spec: {environment_version:
"4", dependencies: ["../dist/*.whl"]}}]` and every task names `environment_key: default`; the pipeline
declares `environment: {dependencies: ["../dist/*.whl"]}`. Environment version 4 is Python 3.12.3 with
Databricks Connect 17.3 (docs, read 2026-11-17), the line the Mac pins (`databricks-connect==17.3.*`);
a Connect UDF on this workspace ran Python 3.12.3 (measured round 6). The first `dev` deploy confirms
the wheel installs; the fields are in the saved bundle schema. `test_bundle_schema.py` asserts all of
it.

- `weather-signal-ingest`, `0 5 * * * ?` UTC: Previous Runs; Alpha Vantage, the slot table's ticker (ledger slot `HH`);
  ERA5 at 03:05. One Python task, no Spark session.
- `weather-signal-score`, `0 30 * * * ?`, four tasks in order: `guard` (the guard of "The
  invariants" alone; an open or new incident ends the run here, and `score` does not start);
  `refresh` (pipeline task); `score` (reads `ops.guard_state` and refuses on `open_incident`;
  asserts its frame has one row per `(as_of, target_date)` and fails otherwise, then an insert-only
  `MERGE` into `gold.signal` for `asof.horizons(as_of, P)`, horizon 6 as `horizon_unavailable`);
  `check` (the guard again, setting `post_verified_as_of`, then the metrics). A failed run names its first failing task and one
  reason, `guard_incident` or `no_signal_rows`, never both: when the guard fails, `no_signal_rows`
  is not evaluated, so the notification says the incident. The metrics: price disagreements and
  revisions, the calendar's end, `stale_prices` hold hours and carried calls per decision day, the
  forecast boundary and slip, the Yahoo pending days, Alpha Vantage `unreachable` slots, and once a day
  the writers of `gold.signal`, `gold.recommendations` and `ops` from lineage and audit (Alternatives).
- `weather-signal-setup`, by hand: creates or reconciles the job-owned tables, functions and view, and
  records each table's `id` in `ops.guard_state`; a guard act.

A file arrival trigger is left out: the score runs at a fixed `as_of` after both writers' windows.

**Quota.** No published number. Light by construction: no Spark in `ingest`, about 350 new forecast
rows an hour into silver, one `as_of` scored per run, backfill off-workspace, no warehouse or endpoint
in the hourly path. Measured in stage 3's first 24 hours: task durations from `system.lakeflow` (enabled on this
metastore) or `jobs list-runs --expand-tasks`, pipeline update durations (`pipelines list-updates`), DBUs from
`system.billing.usage` if readable, `planning_information` in the event log for incremental refresh,
and the `health` notifications. On a shutdown the Mac takes over weather ingest and `score` moves to
every three hours. **Gap rule:** with compute down there is no signal and no Connect session, so no
recommendation is written and the UI shows the gap; the shutdown may last the rest of the day or of
the month. Files API access during a shutdown is unmeasured.

## No lookahead, and how the backtest enforces it

Decision at 21:30 UTC on session `t` (decision day `t`), using `features.build`: weather at lead
`k + 2`, price features through the previous session's close.

**Return window and fill.** The close of session `t` is not known at the decision (Alpha Vantage's
newest bar was the prior session's at 18:08 the next day, measured), so the position is entered at
the close of session `t + 1` and exited at the close of `t + 2`, filled at those closes, 5 bps a side.
Each horizon is backtested as its own strategy. Buy-and-hold uses the same closes.

Enforcement, each a test:

- structurally, `walk_forward_backtest` takes `features.build` and raises `LookaheadError` on any row
  with `known_at > as_of`;
- by canary, a planted next-day-return feature with its true `known_at` is filtered and leaves the
  result unchanged;
- by forgery, a price envelope in the `dev` fixture volume whose `fetched_at` precedes its session's
  close fails the price bound and the update;
- by shuffle, the result must beat the 95th percentile of 200 year-block shuffles.

Forecast backtests cover 2021-03-30 on, minus the 2023-12-30 to 2024-01-25 gap; observed-anomaly
analysis covers 2013-06-27 on.

## The analysis notebook and the signal model

`notebooks/02_thesis.py` holds narrative; `weather_signal.analysis` holds every number: returns,
rolling `residualize` against SPY and XLK on prior data, `lagged_xcorr` with block-bootstrap bands,
`granger(maxlag=5)` with Bonferroni, a heating/cooling split, and `walk_forward_backtest(...,
costs_bps=5, retrain="yearly")`. Backtest output goes to `gold.backtest_runs` and
`gold.backtest_daily`.

```python
@dataclass(frozen=True)
class SignalInput:
    as_of: datetime            # from asof.grid, minute 30
    target_date: date
    horizon_days: int          # 0..6; 6 is always hold for now
    features: Mapping[str, float]
    inputs_known_at: datetime

@dataclass(frozen=True)
class Signal:
    action: Literal["buy", "sell", "hold"]
    score: float
    confidence: float          # 0..1
    reasons: tuple[str, ...]   # stale_forecast, stale_prices, horizon_unavailable

class SignalModel(Protocol):
    model_name: str
    model_version: str
    def predict(self, x: SignalInput) -> Signal: ...
```

The base class holds: `stale_forecast` when the lead-`k+2` value for the target is not visible;
`stale_prices` when the previous session's close (from the calendar, not the calendar day) is not
visible for every ticker; `horizon_unavailable` for horizon
6. `score` resolves `@champion` once per run and writes the version on every row. If nothing survives
the analysis, `champion` is `AlwaysHold`.

`gold.signal`, append-only: `as_of`, `target_date`, `horizon_days`, `action`, `score`, `confidence`,
`reasons`, `model_name`, `model_version`, `features` (JSON), `inputs_max_known_at`, `scored_at`.

## The contract with the local agent

Unchanged in shape. The agent runs on the Claude Agent SDK on the Mac (products/agent) and reads, over
Databricks Connect as the agent principal (or the fallback identity), through `gold` only:

| Function | Returns |
|---|---|
| `gold.fn_agent_inputs(as_of TIMESTAMP)` | per `target_date`: `horizon_days`, `signal_action`, `score`, `signal_confidence`, `reasons`, `model_name`, `model_version`, `forecast_anomaly_c`, `forecast_known_at`, `last_close`, `last_close_date`, `ret_5d`, `inputs_max_known_at` |
| `gold.fn_forecast_index(as_of TIMESTAMP)` | `target_date`, `lead_days`, `index_c`, `normal_c`, `anomaly_c`, `known_at` |
| `gold.fn_prices(ticker STRING, days INT)` | daily bars |

It polls `fn_agent_inputs(HH:30)` until :55, then records no decision. Before writing it reads
`gold.v_guard_hold` and refuses unless there is no open incident and `post_verified_as_of` equals
`HH:30`. It writes only through:

```sql
MERGE INTO <cat>.gold.recommendations r
USING (
  SELECT s.as_of, s.target_date, s.horizon_days,
         s.action AS signal_action,
         CASE WHEN :downgrade THEN 'hold' ELSE s.action END AS action,
         LEAST(:confidence, s.confidence) AS confidence,
         :rationale AS rationale,
         CASE WHEN :downgrade AND s.action <> 'hold' THEN :downgrade_reason END AS downgrade_reason,
         :llm_model_id AS llm_model_id,
         concat('models:/', s.model_name, '/', s.model_version) AS signal_model_uri,
         :trace_id AS trace_id, :agent_version AS agent_version,
         current_timestamp() AS written_at
  FROM <cat>.gold.signal s
  WHERE s.as_of = :as_of AND s.target_date = :target_date
) src
ON r.as_of = src.as_of AND r.target_date = src.target_date
WHEN NOT MATCHED THEN INSERT *
```

The source is unique because `gold.signal` is, which `score`'s frame assertion and the audit view
hold. Named markers ran through the statement API (measured); the Connect `args=` path is a stage 3
probe.

**`setup`.** Inline CHECKs are refused (measured), so the reconcile loop is the only route: `CREATE
TABLE IF NOT EXISTS ... TBLPROPERTIES ('delta.appendOnly' = 'true', 'delta.enableChangeDataFeed' =
'true', 'delta.deletedFileRetentionDuration' = 'interval 30 days', 'delta.logRetentionDuration' =
'interval 30 days')` (all four accepted together on serverless, measured round 6); read `SHOW
TBLPROPERTIES`; for each expected `delta.constraints.<name>`, add it when absent,
and when present with different text (a `never_flip` replaced by `CHECK (1=1)`) drop and re-add it;
set `appendOnly`, the change data feed and the retention durations if absent or shorter; read again and fail unless all are present with
the expected text. On a table with an open incident `setup` refuses and names `guard repair`, since its
`ADD CONSTRAINT` fails on violating rows (measured). It runs as a guard act (write-ahead row, then the
history match). `score`, `check` and the agent read the same properties before writing and refuse a
table missing any.

## Failure semantics

"Unknown" is a timeout, a permission error or an unreadable answer; it never authorizes a removal or a
second write.

| # | Act | Yes | No | Unknown | Mechanism |
|---|---|---|---|---|---|
| F1 | Mac asks whether a weather slot exists (`get_metadata`) | skip | fetch, validate, `put_if_absent` | same as no | deterministic key |
| F2 | `put_if_absent` of an envelope | 2xx: done | 409: the other writer landed it; done | other status or none: nothing kept; next attempt refetches | status code only; body never parsed (plain-text 409 measured) |
| F3 | Validate before landing | land | land nothing, log | parse error is no | `ingest.validate`; ERA5 null suffix allowed |
| F4 | Open-Meteo fetch | 200: validate | non-429 4xx: log | 429, 5xx, timeout: retry by policy, then nothing | `http.fetch(policy)` |
| F5 | Claim Alpha Vantage slot `HH`, then wait for yesterday's `sent_at` + 24 h | call the slot's ticker, the owed one on a CDW slot, or CDW on a base slot whose bar has landed | 409: already claimed this hour; no call. Wait past 5 min after the claim: no call, result file `sent_at` null, `not_sent`, `spacing` | claim unknown: no call. Yesterday's result unreadable: anchor is yesterday's claim + 5 min | `put_if_absent`; slots `00`..`23` only; spacing from `sent_at` |
| F5a | Is SPY or XLK owed (own slot passed for the due session, slot result files, calendar) | carry it on this CDW slot, SPY first then turns, at most three per session | call CDW | treated as owed: one CDW hour spent on it | `{HH}.result.json`; never a 25th claim |
| F6 | Alpha Vantage fetch after a claim | land if valid, then the result file with `sent_at` | rate note or 4xx: nothing landed; result file records it; slot spent; the ticker stays owed | timeout: same, outcome `timeout` | the next CDW slot carries it; no spare |
| F6a | Alpha Vantage reachable from serverless compute | the ingest task calls it | a connect error or DNS failure on the claimed call: outcome `unreachable` in the result file; `check` fails on 3 consecutive `unreachable` slots and names it; every hour after the previous session holds `stale_prices`; the Mac does not take over (an owner decision if it should) | as no | measured reachable from a serverless Connect UDF, round 6 |
| F7 | Yahoo history fetch (Mac), per ticker | 200 and valid: land; that ticker done for good. 200 and invalid: `history_invalid` logged once, retried daily at 04:20 | 429: back off 10 min doubling to 6 h, no attempt limit | timeout: same as 429 | per-ticker state file; `check` warns at 3 days, fails at 14 |
| F8 | Backfill budget | send | sleep to the window or the ledger's next slot | header missing: formula and ledger | ledger |
| F9 | Silver `known_at` bound (fail ones) or `forecast_fill_check` | pass | that table's update fails; gold keeps its last version; `check` reports `no_signal_rows` | unevaluable: fail | expectations `fail` |
| F10 | `score` frame unique on `(as_of, target_date)` | merge | fail the run | n/a | assertion before `MERGE` |
| F11 | Freshness at scoring | score | `hold` with `stale_*` | `hold` with `stale_unknown` | base class |
| F12 | `guard` and `check`: id, state (properties, retention, constraints, no row filter or mask), history from the cursor, allowlist | pass; cursor to the largest version evaluated; `pre_verified_as_of` or `post_verified_as_of` set to this `as_of` | incident: one row per `(table_id, first_bad_version)`, rows from the snapshot diff and `table_changes`, `open_incident` set, fail, notify once, daily reminder; cursor stays; nothing restored. `TABLE_OR_VIEW_NOT_FOUND`: a `replaced` incident | fail and notify; cursor and verified fields stay, so this hour's writers hold; no incident row | `ops.guard_state`, `ops.guard_incidents` |
| F12a | Writer reads every row of `ops.guard_state` (the agent through `gold.v_guard_hold`) | no open incident and every row verified for this `as_of`: write | `open_incident` on any row, or a verified field behind: refuse; log | read fails or no row: refuse | `score` and the agent read it first |
| F12b | Operator acknowledges a warning or false positive | cursor moves through `V`; `open_incident` cleared | `V` above the latest, below the last bad version, or a constraint missing: refused | nothing changes | `weather-signal guard ack` |
| F12c | Guard act matched against history (setup, repair) | after setting aside appends and maintenance, exactly the planned commits by name, parameters and user: act complete | anything else: act unmatched; versions judged as untrusted, incident | crash before the match: the next `check` matches the pending row | `ops.guard_acts`, write-ahead |
| F12d | `guard repair` | restore to `V_good`, re-insert kept candidates, state passes: incident closed | `RESTORE` fails: `--rebuild` from the stored diff; any other step fails: stop, incident stays open, the act is unmatched until the next `check` judges it | same as no | `RESTORE` under `appendOnly` (measured); 30-day retention; `UNDROP` and the replacement's rows for `replaced` |
| F12e | Unknown operation name | snapshot diff empty, no `delta.` key or constraint in its `operationParameters`, step 2 passes: warning, cursor advances | any row changed or a guarded key named: incident | diff or parameters unreadable: incident | `check` mode in step 3 |
| F13 | Agent reads `fn_agent_inputs(HH:30)` | decide | poll to :55, then none | Connect fails: none; agent log | gap rule |
| F14 | Agent `MERGE` | inserted | key exists: no-op | re-read by key: this `trace_id`, done; another, leave and log; absent, retry once | insert-only `MERGE`, append-only |
| F15 | CHECK rejects | n/a | n/a | retry once as `downgrade`, reason `constraint_rejected`; second rejection fails | Delta CHECK |
| F16 | Job overlap | n/a | next run skipped | n/a | `max_concurrent_runs: 1` |
| F17 | Quota shutdown | n/a | jobs fail; Mac weather ingest continues if the Files API answers; no Alpha Vantage; gap | as no | gap rule |
| F18 | Job service-principal attempt | runner = principal, entitlements, grants and ACL applied | runner = owner, recorded; guard unchanged | any step unknown: treated as no for that step and every later one | `sp-attempt.md`, bundle variable |
| F18a | Agent service-principal attempt (`weather-signal-agent`) | agent = principal with its own grants; refused writes asserted by `test_agent_contract` | agent = the runner's identity; README names the gap | any step unknown: treated as no | `sp-attempt.md`, bundle variable `agent` |
| F19 | Catalog attempt | `weather_signal` | `workspace` | `workspace` | `catalog-attempt.md` |
| F20 | Reprocessing | operator full refresh rebuilds silver and gold from envelopes | n/a | n/a | nothing deletes envelopes; job-owned tables are not rebuilt |
| F21 | Compute slow to start | n/a | serverless task past `timeout_seconds`: run fails, next run proceeds; Connect past 120 s: the CLI or agent fails and says so | as no | no warehouse in any path; the warehouse's 20 to 40 minute `STARTING` (measured) touches nothing here |

Every wait has a bound: HTTP 30 s and 60 s, three Open-Meteo attempts, `Retry-After` 120 s, the
one Alpha Vantage call per slot, the Yahoo history backoff capped at 6 h a step (unbounded in count, by
the owner's decision), the agent's poll to :55, Connect 120 s to first result, a slot's spacing wait
of at most 5 minutes after its claim. Code deletes no file. The only rows removed are by `guard repair`'s
`RESTORE`, which takes the table back to `V_good` after the incident row has recorded every changed
row, and re-inserts the valid appends.

## Alternatives considered

- **No pipeline**: drops expectations, the event log and lineage; quota decides cadence, not existence.
- **Lakeflow Connect**: no connector covers these sources.
- **PySpark custom data source over a UC HTTP connection**: the governed in-platform fetch path; not
  chosen because the Mac needs the same fetch code outside Databricks.
- **File arrival trigger**: left out for the fixed `as_of`.
- **Bitemporal AUTO CDC**: weighed in round 2; not adopted, because the backtest needs the same filter
  in pandas, system time would have to be `known_at` rather than load time, forecasts are distinct
  observations per lead, and its status on Free Edition is unverified.
- **Scoring in a materialized view**: an alias change does not refresh it.
- **An hour-dependent lead**: uses the freshest legal lead each hour, at the price of features the
  model was not fitted on; rejected for parity.
- **`P` from fixed clock times (00:40, 06:40, 12:40, 18:40)**: one phase of the cycle; replaced by
  the boundary over 72 hourly envelopes.
- **`stale_forecast` or lead `k + 3` in the hours `P > 25 h` hides**: the first throws away hours of
  signal each day, the second needs lead 8 for horizon 5, which is null; the decision day keeps one
  lead and every hour.
- **Prevention of tampering by privileges**: measured not to hold; `MODIFY` is enough. Least
  privilege is adopted where it does hold: the agent principal's grants keep the LLM-driven writer off
  `gold.signal` and `ops` (measured round 6).
- **Row tracking** (`delta.enableRowTracking`, on by default on this workspace's new tables, measured
  round 6): stable `_metadata.row_id` and `row_commit_version` would make repair's candidates "row ids
  absent at `V_good`" and a changed pre-existing row "a row id whose commit version moved", without a
  full-table `EXCEPT ALL`. A simplification of repair, not of detection; turning it off is a `SET
  TBLPROPERTIES`, already an incident. Not adopted in this slice: the tables are small, the `EXCEPT ALL`
  path is measured, and the row-id path is not. A candidate for the build if repair is slow.
- **`system.access.audit` and `system.query.history`**: Databricks-written records no workspace
  identity can edit, so the only answer to a tamper that also rewrites `ops`. Both read on this
  workspace as the owner (measured round 6: 4,018 audit rows for two days, 458 query-history rows for
  one with no `statement_text` redacted). Not adopted as the hourly guard: latency is not hourly and
  Connect coverage is not documented. Adopted as a daily cross-check, below.
- **`system.access.table_lineage`**: write events per table with `created_by`, a subset of events by
  the docs' own words; readable here (96 table rows in two days, measured round 6). `check` once a day
  lists every identity that wrote `gold.signal`, `gold.recommendations` or `ops` in the last 48 hours
  from lineage and audit, and warns on any that is not the job principal, the agent principal (on
  `gold.recommendations` and `gold.agent_runs` only) or a guard act's runner. A second channel outside
  the writers' reach; a check, not a proof, and a warning, since lineage is a subset.
- **Data quality monitoring (anomaly detection)**: freshness and completeness per table; covers
  "signal rows exist" and staleness, not tampering, and `check` already reports both. Not adopted; its
  status on Free Edition is unknown.
- **Spacing claims 24 h 5 min apart**: round 5; on a fixed `:05` cron it refuses about every other day
  (reproduced round 5). Replaced by spacing from the previous `sent_at`.
- **Owed from the close**: round 5; carries before the ticker's own slot on summer and half days, then
  calls again (reproduced round 5). Replaced by owed after the own slot.
- **Stooq**: dropped by the owner after both probes got a proof-of-work page; not circumvented.
- **A spare Alpha Vantage slot**: rejected, since an unknown reset time lets two spares make 26.
- **SPY and XLK before the US open (slots `12`, `13`)**: round 4; holds 13 of 24 hours a day at
  `P <= 25 h` (reproduced). Moved after the close.
- **No carry for a failed SPY or XLK call**: round 4; one failed call held the previous session for a
  day and a half. Carrying on the next CDW slot costs a CDW hour and no call.
- **`check` restores the property and constraints**: round 4; `ADD CONSTRAINT` fails on violating rows
  and a half-restored table cannot be repaired without unsetting `appendOnly` again (measured). Replaced
  by `guard repair`, run by the operator.
- **Tagging the guard's commits with `userMetadata`**: would identify its own versions directly;
  serverless Connect refuses the configuration (measured). Replaced by the write-ahead act and the
  history match.
- **Restoring rows from `table_changes` alone**: empty when the tamper turns the feed off first
  (measured); the snapshot diff from `VERSION AS OF` is the primary source.
- **Yahoo from the job too**: rejected; the job's IP is untested against it, and it blocks this Mac
  today (measured).
- **The SDK's `files.upload`**: rejected after its parser failed on plain-text 409s.
- **Relying on `delta.appendOnly` alone**: rejected; the owner can unset it (measured).
- **Historical-forecast API, `best_match`, CBSA centroids, partitions, a Mac spool, a write lock**:
  rejected in rounds 1 and 2 for the reasons recorded there.

## What this does not do

- No agent, UI, API or MCP server; products/agent and stage 7.
- No intraday prices, no dividend-adjusted returns: all three tickers use unadjusted closes.
- No signal for horizon 6: lead 8 is null and lead 7 is not visible within the decision day.
- No prevention of a writer rewriting `gold.signal` or `gold.recommendations`; detection at the next
  `guard` or `check`, writers held, and `guard repair` run by the operator.
- No repair of a replaced table after Unity Catalog's seven-day `UNDROP` window, and no `UNDROP` as the
  service principal (not measured). No `RESTORE` past the 30-day retention; `--rebuild` from the stored
  diff is the route then (designed, not measured).
- No protection of `ops` from the job principal or the owner; with one principal, none from the agent
  either. The daily lineage and audit cross-check warns; it does not prevent.
- No guard on `gold.agent_runs`, the agent's run log: append-only, not part of I2.
- No verified behaviour of `bundle destroy` on a non-empty schema or volume; `prevent_destroy` is set
  so the question does not arise in `prod`.
- No measured Alpha Vantage serving lag yet; the hold hours it costs are arithmetic until stage 3.
- No claim that the temperature relationship exists.
- No guarantee that the Files API works during a quota shutdown.

## Tests

CI: GitHub Actions `ubuntu-latest`, Python 3.12, `uv sync --locked`, no workspace credentials;
`unit`, `contract`, `spark-local`. `integration` runs on the Mac against `dev`, recorded as "placed on
the leg, not run in CI"; `test_pipeline_dev` is the only test of AUTO CDC and expectations in a real
update. Because nothing in CI turns red if the integration layer rots, the release gate runs it: the
release checklist's first command is the integration run below, and a release without its passing
output in `evidence/<date>/foundation/` is not prepared. Fails-on-base on an empty `main` is
an ImportError and proves only that the module is new; the mutation column is the evidence, and the
control runs each mutation against the built wheel and records the test that went red.

| Test | Layer | Legs | Mechanism | Mutation that must fail it |
|---|---|---|---|---|
| `test_om_cost.py` | unit | linux | cost formula on the measured headers | drop the `max(1, …)` floor |
| `test_ledger.py` | unit | linux | Open-Meteo ledger from envelopes plus the local file | ignore the local file |
| `test_av_ledger.py` | unit | linux | fake transport and clock: hour `HH` claims slot `HH`; 409 and unknown both mean no call; a 25th claim in a UTC day raises before any request. Spacing: seven days started at `:05:30 ± 30 s` (seeded) give seven calls per slot, each sent at least 24 h after the previous `sent_at` (red under the 24 h 5 min claim rule, which gives one or four); a run 7 minutes late is followed by a day recorded `not_sent` with reason `spacing` and then a day sent with no wait; a missing result file anchors on the claim + 5 min; no 24-hour window over 30 simulated days holds 25 calls. Owed: from the generated calendar, a winter day, a summer day (close 20:00 UTC), a winter half day and a summer half day each give CDW 22, SPY 1, XLK 1 (red under the close-based rule: 21/2/1 and 20/2/2); a Saturday gives CDW 24; a failed SPY call at `22`, an unknown result file and a bar not yet served each make SPY owed and the next CDW slot calls it, SPY before XLK, three carries at most | add slot `24`; call on unknown; slots `12` and `13`; carry nothing; carry by a 25th claim; space from the claim (24 h 5 min); drop the spacing rule; owed from the close; base slot always calls its ticker; rotate tickers |
| `test_backfill_driver.py` | unit | linux | fake clock: minute, hour and day ceilings; resume from existing keys | raise the day ceiling to 10,000 |
| `test_http_retry.py` | unit | linux | Open-Meteo retries 429/5xx/timeout three times, never 404 | retry on 404 |
| `test_history_backfill.py` | unit | linux | fake clock and transport: 429s back off 10 min doubling to 6 h and keep going past any count; per ticker (a 429 on XLK does not re-fetch a landed SPY); a restart mid-backoff reads the state file and waits; a landed ticker is never fetched again; a 200 with a short history logs `history_invalid` once and is next tried at 04:20, not at the throttle step; the status file carries both counts | stop after eight attempts; ignore the state file; share one backoff; retry an invalid body on the throttle schedule |
| `test_files_put.py` | unit | linux | fake transport returning 204, 409 with JSON, 409 with plain text `409 Conflict`, 500, timeout: created, exists, exists, unknown, unknown | parse the body to classify |
| `test_landing_key.py` | unit | linux | 50 distinct requests, 50 paths; same request and slot from two writers, one path | key by hour alone |
| `test_validate_before_land.py` | unit | linux | must-land: `era5-now.json` (trailing nulls), the reviewers' Previous Runs payload; must-land with `interior_null`: a null before the suffix; must-reject: 49 locations, a suffix of 11 days, an Alpha Vantage rate note, an HTML body (the recorded Stooq page) | reject any null; accept the HTML page |
| `test_secrets_redaction.py` | unit | linux | envelope, logs and a raised error carry no `apikey` value | log the URL on error |
| `test_price_bars.py` | unit | linux | completeness from the calendar; both sources parse to one shape | use `bar_start + 1 day > fetched_at` |
| `test_sessions.py` | unit | linux | generated calendar reaches 2035-12-31; a date past the end warns, inside the range a non-session fails | generate with the library's default end |
| `test_lead_boundary.py` | unit | linux | `lead_boundary` on the 18:07, 18:35, 18:41 payloads gives 13.1 to 13.7 h (N=4..7) and 16.1 to 16.7 h (N=3); `P` = max over the samples + 2 h, no floor, rounded up to the hour; a sample set with a 22.4 h point gives 25 h | floor `P` at 20 h; take the median; no rounding |
| `test_decision_day.py` | unit | linux | `D(as_of)` at `P` = 24, 28, 30: 00:30 to 02:30 map to the previous day at 28, 00:30 to 04:30 at 30, none at 24; the lead-`k+2` last-hour value is visible at every `as_of` of its decision day for each `P`; 21:30 maps to its own date for `P` < 46.5 h; `horizons(as_of, P)` is 1..6 at 00:30 to 04:30 at `P` = 30 and 0..6 otherwise; a fractional measured max (22.6 h) gives `P` = 25 h and every `known_at` on the hour | `D` = UTC date of `as_of`; write horizon 0 for the previous decision day's date; unrounded `P` |
| `test_run_known_at.py` | unit | linux | reviewers' payloads at 17:55, 18:07, 18:24: no kept value has `v - 24N h` within 16.4 h of the fetch; every lead-fill hour (equal to lead 0) is dropped | set `P` to 6 h |
| `test_known_at.py` | unit | linux | ERA5 fixture: no null variable marked known; backfill constant 8 days; Yahoo history 24 h | ERA5 constant 7 days; price constant 15 min |
| `test_no_lookahead.py` | unit | linux | `visible` excludes `known_at > as_of`; `LookaheadError` on a forged row | `<` reversed |
| `test_as_of_grid.py` | unit | linux | live minute 30; backtest 21:30 on sessions, after every close including half days | backtest at close + 15 min |
| `test_index.py` | unit | linux | weighted mean, normals 1991 to 2020, a 49-metro day absent | normals from 2001 |
| `test_features_parity.py` | unit | linux | at 21:30 on a shared session, live and backtest give identical features; at 23:30 (`P` = 24) the lead column is `k+2` for every target, where the smallest usable is `k+1`; at 01:30 (`P` = 28) features equal those at 21:30 of the previous decision day for the same target dates at the same leads; price bars first seen from the slot table with a 1 h serving lag: at 00:30 and 12:30 on a Wednesday and on a Monday the previous session is visible for all three tickers, at `P` = 24.7 and 30, and the same at 00:30 after a summer Wednesday (close 20:00 UTC); on the day after a summer half day (close 17:00 UTC) at a 7.5 h serving lag, all three are visible from 02:30 (`ledger6.py`: SPY lands at 02:05), where the close-based owed rule spends SPY's three carries before its own slot and holds it until 22:05; with a 2.5 h lag, 00:30 and 01:30 hold for `stale_prices` live while 21:30 sees the bar; horizon 6 gives `horizon_unavailable` | smallest-usable lead per hour; decision day = calendar date; SPY and XLK at slots `12` and `13`; owed from the close |
| `test_signal_model.py` | unit | linux | `stale_*` and `horizon_unavailable` give `hold`; `AlwaysHold` never trades | remove the freshness rule |
| `test_score_frame.py` | unit | linux | a frame with two rows for one key fails before any merge | remove the uniqueness assertion |
| `test_analysis_stats.py` | unit | linux | planted relationship found; noise false positives at most 10% over 200 fixed seeds | drop Bonferroni |
| `test_backtest.py` | unit | linux | canary filtered; entry at close `t+1`, exit at close `t+2`; costs applied | fill at close `t` |
| `test_metros_seed.py` | unit | linux | 50 rows, weights sum to 1, rank 50 Hartford | drop the Nashville map |
| `test_setup_ddl.py` | unit | linux | against a fake catalog: reconcile adds a missing constraint, drops and re-adds one whose text differs (`CHECK (1=1)` for `never_flip`), leaves a matching one alone, sets `appendOnly`, the change data feed and both retention durations at 30 days, records the table `id`, writes the act row with each planned commit's parameters before the first `ALTER`; refuses with an open incident; no inline CHECK emitted | add only missing constraints; add every constraint unconditionally; act row after the `ALTER`; omit the retention properties |
| `test_table_guard.py` | unit | linux | must-pass: the reviewers' recorded history of a clustered, optimized, vacuumed table (`r33.out`); a matched act's `ADD CONSTRAINT`, `DROP CONSTRAINT`, `SET TBLPROPERTIES` and `RESTORE`; must-fail: `UPDATE`, `DELETE`, `DROP CONSTRAINT` and `SET TBLPROPERTIES` outside an act, an unset restored within the hour (`SET TBLPROPERTIES, UPDATE, SET TBLPROPERTIES`), a changed `id`, a latest version below the cursor (the round 4 `repro.out` histories), a constraint present with other text; an unknown operation with an empty diff and no `delta.` key in its parameters warns, one with a changed row fails, one naming a guarded key fails; `UNSET TBLPROPERTIES` of `delta.appendOnly` outside an act fails (the recorded parameters `{'properties': '["delta.appendOnly"]'}`); `deletedFileRetentionDuration` shortened to 1 day fails; a row filter listed for the table fails; `TABLE_OR_VIEW_NOT_FOUND` is `replaced`; any other read error writes no incident, leaves `pre_verified_as_of` and `post_verified_as_of` behind, and a writer then refuses; a `MERGE` committed inside an act's range still matches the act, and the same `ADD CONSTRAINT` with other text or another `userName` does not; with a commit landing between the history read and the cursor write, the cursor is the largest version read and the next run evaluates the new commit | allow `SET TBLPROPERTIES` at any version; leave `UNSET TBLPROPERTIES` off both lists; remove `VACUUM END` from the allowlist; advance on failure; cursor = fresh latest; ignore the `id`; compare constraint names only; pass every unknown operation; skip the retention check; match acts by name only; require the act's range to hold nothing else; set `verified_as_of` on an unknown |
| `test_guard_repair.py` | unit | linux | fake catalog with recorded snapshots: `V_good` is the version before the first bad one; candidates keep a valid row whose key is absent at `V_good` and drop a violating row and a changed pre-existing row, both listed; the act row precedes `RESTORE`; a history with an extra non-append commit inside the act leaves it unmatched; a crash after `RESTORE` is completed by the next `check`'s match; a `RESTORE` that fails as on vacuumed files leads `--rebuild` to a new table holding exactly `V_good`'s rows from the stored diff plus the kept candidates, with the new `id` recorded; a `replaced` repair moves a valid row written into the replacement to the original; `ack --adopt-id` refuses while step 2 fails | re-insert violating candidates; `V_good` = latest; mark the act complete without the match; rebuild from current rows alone; leave the replacement's rows behind |
| `test_check_report.py` | unit | linux | one incident row per `(table_id, first_bad_version)` across six runs and one notification, a reminder after 24 h; a failed `guard` reports `guard_incident` and not `no_signal_rows`; `ack` refuses `V` above the latest and below the last bad version; Yahoo pending 3 days warns, 14 fails; forecast slip over 1 h and a boundary plus 2 h above `P` warn; a decision day with `stale_prices` hours and no failed call warns; three consecutive `unreachable` Alpha Vantage slots fail and name it; a tamper on `gold.signal` with a clean `gold.recommendations` holds the agent; a recorded lineage row naming an unexpected writer of `gold.signal` warns | a new incident row per run; report both reasons; `ack` accepts any `V`; no warning on a late-serving day; read the writer's own table's row only; skip the lineage cross-check |
| `test_bundle_schema.py` | unit | linux | YAML against the committed schema; `prod` `run_as: ${var.runner}`, `permissions`, `grants`, `health`; both `runner` values validate; the job principal's grants include `CREATE TABLE` and `CREATE MATERIALIZED VIEW` on `bronze`, `silver`, `gold`, `READ VOLUME` on `bronze.seed` and `EXECUTE` on `gold.cdw_signal`, and no `MODIFY` on `gold.recommendations`; the agent principal holds `MODIFY` on `gold.recommendations` and `gold.agent_runs` only, nothing on `ops`, `bronze`, `silver` or a volume; with `agent` unset the agent grants are absent; `lifecycle.prevent_destroy: true` on every `prod` schema and volume; the wheel artifact, each job's `environments` with `environment_version: "4"` and the wheel in `dependencies`, the pipeline's `environment.dependencies` | remove `run_as` from `prod`; drop `CREATE MATERIALIZED VIEW`; drop `bronze.seed`; grant the agent `MODIFY` on `ops`; drop `prevent_destroy` on `bronze.raw`; drop the wheel from one job's environment |
| `test_open_meteo_payloads.py` | contract | linux | recorded archive, Previous Runs and `previous_day8` all-null payloads parse | treat an all-null column as data |
| `test_price_payloads.py` | contract | linux | Yahoo daily and Alpha Vantage compact fixtures for CDW and SPY parse to the same columns | read Yahoo `adjclose` |
| `test_bronze_envelope.py` | spark-local | linux | a gzipped envelope through the pipeline's reader passes the hash check and parses to VARIANT | store the parsed body |
| `test_silver_known_at_bounds.py` | spark-local | linux | each price and ERA5 bound selects a row forged 48 h early; `v_forecast_fill_runs` through `transform.fill_runs`: with `P` mistyped as 12 h the reviewers' 18:35 payload gives `max_run >= 6` and `forecast_fill_check` fails, at 24 h `max_run < 6`; a single chance match gives `max_run = 1`; runs are counted within one envelope, not across two | bound against `fetched_at` only; signature on one hour; run length across envelopes |
| `test_forecast_first_sighting.py` | spark-local | linux | three hourly envelopes repeating values, fed in one micro-batch in reverse order: one row per `(cbsa, valid_time, lead)`, the earliest `fetched_at` | put `fetched_at` in the key; sequence by `+fetched_at` |
| `test_first_seen.py` | spark-local | linux | ERA5 first seen only when all three variables are present; a price bar's first envelope wins | use the mean alone |
| `test_prices_overlap.py` | spark-local | linux | CDW in history (`close + 24 h`) and in Alpha Vantage at launch: `known_at` is the history time; a disagreeing source lends none and is counted; a later envelope with a revised close keeps the first close and counts a revision | take the primary source's time; keep the latest close |
| `test_silver_transforms.py` | spark-local | linux | forecast daily mean over 24 hours; split guard | allow a 50% move |
| `test_gold_views.py` | spark-local | linux | index and forecast index drop partial days | drop the `n_metros` filter |
| `test_bundle_validate.py` | integration | macos-local | `bundle validate -t dev` and `-t prod` | unpause `dev` |
| `test_volume_landing.py` | integration | macos-local | 60 keys x 3 writers behind a barrier, three runs, through `put_if_absent`: one created per key, the rest exists, none unknown; 24 ledger slots plus a 25th | `overwrite=true` |
| `test_pipeline_dev.py` | integration | macos-local | fixture envelopes including the forged price envelope and a fill row: event-log counts match; both fail the update; forecast first sightings de-duplicate across envelopes | bound as `drop` |
| `test_setup_rerun.py` | integration | macos-local | `setup` twice succeeds; stopped after `CREATE` leaves a table `score` refuses; a third run completes it; stopped after an `ALTER` and before its act is matched, the next `check` matches the pending act and writes no incident | `ADD CONSTRAINT` without the existence check; skip the pending-act match |
| `test_signal_table.py` | integration | macos-local | second `score` for an `as_of` is a no-op; `UPDATE` and `DELETE` fail | drop `appendOnly` |
| `test_recommendations_table.py` | integration | macos-local | `signal_action` comes from `gold.signal`; no signal, no row; flips and NULLs rejected; `UPDATE` and `DELETE` fail with `DELTA_CANNOT_MODIFY_APPEND_ONLY` (measured on this workspace, round 6); audit view empty, then lists a hand-inserted row | take `signal_action` from a parameter; drop `appendOnly` |
| `test_tamper_detection.py` | integration | macos-local | as the runner, on a `dev` copy. Case A: unset `appendOnly` and the change data feed, drop `never_flip`, `UPDATE` a row to violate it, put the properties back; `guard` fails with one incident row naming the versions and user and holding the preimage from the snapshot diff although `table_changes` has none; `score` and the agent's write refuse; with `check` made unable to read (a revoked `SELECT` on the `dev` copy) between the tamper and the agent's :40 write, the agent refuses on `post_verified_as_of`; a second `guard` before repair writes no new row and sends no second notification; `guard repair` restores to `V_good`, keeps a valid append made after the tamper, and the next `check` passes with the constraint text as expected. Case B: `DROP TABLE` and `CREATE TABLE` with the same properties and constraint; `guard` fails as `replaced`; repair renames and runs `UNDROP`; `check` passes with the original `id` and rows | advance the cursor on failure; judge by current state alone; restore in `check` by the reconcile; preimage from `table_changes` only; ignore the `id` |
| `test_guard_maintenance.py` | integration | macos-local | a clustered `dev` table after `OPTIMIZE` and `VACUUM` (history: `LIQUID TAGGING`, `VACUUM START`, `VACUUM END`): `check` passes and the cursor advances | drop `LIQUID TAGGING` from the allowlist |
| `test_agent_contract.py` | integration | macos-local | through Connect as the agent principal (profile `weather-signal-agent`; skipped with the reason under the one-principal fallback): the three functions' columns and types, `gold.v_guard_hold`, and the agent `MERGE` with `args=`; an `INSERT` into `gold.signal`, an `ALTER TABLE gold.signal`, an `UPDATE` of `ops.guard_state` and a `SELECT` on `ops.guard_state` are each refused with `PERMISSION_DENIED` | rename a column; grant the agent `MODIFY` on `gold.signal`; grant it `SELECT` on `ops` |

## Verification, as commands

    cd ~/Developer/tempstock/databricks/weather-signal
    uv sync --locked --all-groups
    uv run ruff check . && uv run ruff format --check . && uv run mypy
    uv run pytest -q tests/unit tests/contract tests/spark
    DATABRICKS_CONFIG_PROFILE=weather-signal databricks bundle validate -t dev
    DATABRICKS_CONFIG_PROFILE=weather-signal databricks bundle deploy -t dev        # owner's word first
    DATABRICKS_CONFIG_PROFILE=weather-signal uv run pytest -q tests/integration    # release gate
    uv run weather-signal backfill --plan            # prints chunks and weighted cost, sends nothing
    uv run weather-signal lead-boundary --hours 72   # stage 3: P from the hourly envelopes, before the backtest
    uv run weather-signal av-lag --sessions 10       # stage 3: serving lag per ticker and the hold hours it implies
    uv run weather-signal guard status               # per table: id, checked_version, open incident, pending acts
    uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir . --base main

Stage 3 exits with the catalog and service-principal outcomes, the 72 hourly lead-fill boundaries and
the `P` they set, two weeks of ERA5 first-seen lags and the bound they set, Alpha Vantage's serving
lag after the close for ten sessions (from the 22:05 and 23:05 envelopes and `silver.first_seen`) and
the `stale_prices` hold hours it implies at the measured `P`, the Yahoo histories landed (or the days pending), row counts, expectation counts, a second `refresh` adding no rows, 24 hours of task
durations, `planning_information`, and the volume's size. Stage 4 exits with the backtest table, the
shuffle percentile and the written finding, reproduced by a second agent.

## Design note for the product

Raw responses land once, validated, as received. Each value carries the moment it became knowable:
for a forecast, the latest its producing run could have started plus the time Open-Meteo takes to
serve it; for a price, the first time any source showed that close. One function decides what a
decision may see, every hour belongs to a decision day whose features are fixed, so live and backtest
use the same lead for the same target, and the backtest trades only prices it could have traded. The
signal is deterministic, versioned per row and append-only; the language model can only soften it to
hold, and the table takes the signal's action from the signal table. Anyone who can write those
tables can also unprotect them, or drop and recreate them, so a check before and after each hour's
score compares the table's id and reads its history, names any change that is not an append, and holds
every writer until the operator's repair takes the table back to its last good version. The language
model's own identity can write only its recommendations and its run log, so it can neither change a
signal nor clear the hold.

## What PLAN.md has that this design corrects or could not verify

1. Backfill "a few dozen" calls: about 20,000 weighted.
2. Historical forecast archive: no lead time; the Previous Runs API, from 2021-03-24, one gap.
3. Ten-day outlook: seven days by the owner, the seventh capped to `hold`.
4. Catalog and grants: tried once; grants in the bundle; two service principals tried once each, the
   agent's measured on this workspace in round 6.
5. Paid-trial costs: Free Edition, $0, quota-bound.
6. Found since: the forecast host timed out; Previous Runs fills future lead slots with the latest run
   and `previous_day8` is all null; Yahoo blocks for minutes, and Stooq serves a proof-of-work page; ERA5 lands six to seven days late by variable; the Files API answers 409 in plain
   text; `appendOnly` and CHECKs can be removed by any writer with `MODIFY`.

## What this plan could not cite

No `context.md` and no parity items exist for this slug. Databricks behaviour is from documentation,
the bundle schema, the reviewers' warehouse and Connect runs and the round 5 Connect probe
(`scratch/design5/probe.out`) and the round 6 Connect probes (`scratch/design6/probe.out`,
`probe_b.out`); the first `dev` deploy probes the rest (the wheel in environment version 4, egress from
jobs compute rather than a UDF, the job principal's Connect session, `pyspark.pipelines`, AUTO CDC
sequenced by a negated timestamp, Connect `args=`, the change data feed on an append-only table).

## Questions for the owner

1. None blocking the start of stage 3; the outlook, catalog, licence, tickers, normals,
   service-principal attempts, agent identity and price sources are decided. One is held for a
   failure that has not happened: if serverless jobs compute is refused Alpha Vantage (F6a), whether
   the Mac may call it. Measured reachable from a serverless Connect UDF. The round 3 question on horizon 6 is
   withdrawn: it stays `hold`.
2. Resolved by the owner: SPY and XLK take two of Alpha Vantage's 24 daily calls; histories from one
   Yahoo backfill retried until it lands; Stooq dropped.

## Item map

| Id | Source | Change | Test (mutation) |
|---|---|---|---|
| M1 | r1, reproduced | ERA5 backfill constant 8 days (was 7, r2); steady from `silver.first_seen` with all three variables; bound `date + 5 d` warn until measured (r3 S8) | `test_known_at.py` (7 days); `test_first_seen.py` (mean alone) |
| M2 | r1, reproduced | one `:30` grid; backtest at 21:30 on sessions | `test_as_of_grid.py` (close + 15 min) |
| M3 | r1, reproduced | per-table lower bounds by an independent computation; forgery planted in an envelope | `test_silver_known_at_bounds.py` (bound against `fetched_at` only); `test_pipeline_dev.py` (bound as `drop`) |
| M4, signal_action | r1, reproduced | agent `MERGE` from `gold.signal`; audit view | `test_recommendations_table.py` (parameter `signal_action`) |
| M4, concurrency | r1, not reproduced | no lock | none |
| M5 | r1, reproduced | request-and-slot key; validate before landing; text body | `test_landing_key.py` (hour alone); `test_validate_before_land.py` |
| M6 | r1, reproduced | reconcile loop, now the only route (inline CHECK refused, measured) | `test_setup_ddl.py`; `test_setup_rerun.py` (no existence check) |
| M7 | r1, reproduced | validate on the Mac; schema check in CI | `test_bundle_schema.py` (remove `run_as`) |
| M8 | r1, reproduced | Yahoo history backoff across runs, per ticker, no attempt limit (owner r4b) | `test_history_backfill.py` (ignore the state file; stop after eight) |
| framing 1 | r1, reproduced | `body_text`, `sha2`, `parse_json` | `test_bronze_envelope.py` (parsed body) |
| framing 2 | r1, reproduced | `appendOnly` on both job tables; the guard is detection and restore (R3-2) | `test_signal_table.py`; `test_tamper_detection.py`; `test_table_guard.py` |
| framing 3 | r1 | `forecast_hourly` streaming, `forecast_daily` MV; now first sightings only (R2-3) | `test_forecast_first_sighting.py` (`fetched_at` in key) |
| framing 4 | r1 | bitemporal AUTO CDC weighed, not adopted | none: statement |
| framing 5 | r1 | scoring in a job task, version per row | `test_signal_table.py`; `test_signal_model.py` |
| framing 6 to 10 | r1 | modes, `run_as`, `permissions`, `grants`, `health`, `timeout_seconds`, alternatives; Files API now measured | `test_bundle_schema.py`; `test_volume_landing.py` |
| SF1 to SF11 | r1 should_fix | as in round 2: spool dropped, gap rule, parity, MV scoring, calendar completeness, ledger, monthly cap, test fixes, stated limits, storage | the tests named in round 2, carried here |
| R2-1 | r2, reproduced (owner) | Alpha Vantage calls: now 22 on CDW and one each on SPY and XLK (owner r4b); first-seen `known_at`; price features through the previous session; normals 1991 to 2020; service principal tried with the fallback table, F18 | `test_av_ledger.py` (rotate tickers); `test_index.py` (normals from 2001); `test_bundle_schema.py` (both runners) |
| R2-2 | r2, reproduced | forecast `known_at = v - 24N h + P`; fill dropped by the same rule; how `P` is set superseded by R3-1; fill signature redefined (r3 S1) | `test_run_known_at.py` (`P` = 6 h); `test_silver_known_at_bounds.py` (fill signature removed) |
| R2-3 | r2, reproduced | key without `fetched_at`, first sighting (now AUTO CDC, r3 S2), about 350 rows an hour (r3 S3) | `test_forecast_first_sighting.py` (`fetched_at` in key) |
| R2-4 | r2, reproduced | ERA5 validator accepts a null suffix up to 10 days, an interior null lands flagged (r3 S8); `first_seen` needs all three variables | `test_validate_before_land.py` (reject any null); `test_first_seen.py` (mean alone) |
| R2-5 | r2, reproduced | `prices_daily` an MV with `known_at` the minimum over agreeing sources | `test_prices_overlap.py` (primary source's time) |
| R2-6 | r2, reproduced | fixed `lead(k) = k + 2` at every hour; `previous_day8` measured all null, so horizon 6 is capped to `hold`; shared instant 21:30; parity cases superseded by R3-4 | `test_features_parity.py` (smallest-usable lead per hour); `test_open_meteo_payloads.py` (all-null as data) |
| S1 | r2 should_fix | no spare slot; slots `00`..`23`; the 25th of the allowance unused against an unknown reset | `test_av_ledger.py` (add slot `24`) |
| S2 | r2 should_fix | `put_if_absent` classifies on status, never parses the body; CAS now measured | `test_files_put.py` (parse the body); `test_volume_landing.py` |
| S3 | r2 should_fix | superseded by R3-2: no privilege prevention; detection, restore and incident record | `test_tamper_detection.py`; `test_table_guard.py` |
| S4 | r2 should_fix | `score` asserts a unique frame before its `MERGE` | `test_score_frame.py` (remove the assertion) |
| S5 | r2 should_fix | calendar to 2035-12-31; fail inside the range, warn past it; `check` warns within 180 days | `test_sessions.py` (default end) |
| S6 | r2 should_fix | enter at close `t + 1`, exit at close `t + 2`, 5 bps a side | `test_backtest.py` (fill at close `t`) |
| S7 | r2 should_fix | service-principal outcome record and fallback table | `test_bundle_schema.py` (both runners) |
| S8 | r2 should_fix | superseded by R3-1: 72 hourly envelopes, not four clock times | `test_lead_boundary.py` |
| simplify r2 | r2 | spare slot dropped; Mac no longer calls Alpha Vantage; one parameterised `first_seen` view | `test_av_ledger.py`; `test_first_seen.py` |
| R3-1 | r3, reproduced | the boundary is a sawtooth; `P` = max of 72 hourly-envelope boundaries + 2 h, no floor, provisional 30 h; both outcomes stated; hours `P > 25 h` hides belong to the previous decision day (00:30 to 02:30 at `P` = 28) | `test_lead_boundary.py` (floor at 20 h); `test_decision_day.py` (calendar date); `test_features_parity.py` |
| R3-2 | r3, reproduced and widened | no prevention claim: `MODIFY` unsets `appendOnly` and adds and drops constraints (measured); hourly `check` from history and state, cursor in `ops.guard_state`, incident with `table_changes` rows, restore of property and constraints, writers refuse while open, operator `guard ack`; `test_writer_privileges` removed | `test_tamper_detection.py` (advance the cursor on failure; current state alone); `test_table_guard.py` |
| R3-3 | r3, reproduced | allowlist adds `LIQUID TAGGING`, `VACUUM START`, `VACUUM END`; cursor stated | `test_table_guard.py` (remove `VACUUM END`); `test_guard_maintenance.py` on a real clustered table (drop `LIQUID TAGGING`) |
| R3-4 | r3, reproduced | features are a function of decision day and target; parity at 23:30 (`P` = 24, mutation differs) and 01:30 (`P` = 28); like targets at like leads; lead column asserted | `test_features_parity.py` (smallest-usable lead; decision day = calendar date) |
| r3 S1 | r3 should_fix | fill signature after the filter, six consecutive hours equal to the envelope's lead 0, read from bronze; `+12 h` bound dropped | `test_silver_known_at_bounds.py` (signature on one hour) |
| r3 S2 | r3 should_fix | first sighting by AUTO CDC sequenced by negated `fetched_at`; no watermark | `test_forecast_first_sighting.py` (reverse order in one batch) |
| r3 S3 | r3 should_fix | 350 rows an hour | none: figure |
| r3 S4 | r3 should_fix | stage 3 gate on SPY and XLK history and five gap-free sessions; now Alpha Vantage for steady SPY and XLK and a Yahoo history the analysis waits on (owner r4b) | `test_history_backfill.py`; stage 4 entry |
| r3 S5 | r3 should_fix | a missed previous-session bar holds live and is visible in the backtest; stated and tested | `test_features_parity.py` |
| r3 S6 | r3 should_fix | "previous session" in the base-class text | `test_signal_model.py` |
| r3 S7 | r3 should_fix | disagreement count over 30 sessions as a `check` metric, fail above five | `test_prices_overlap.py` |
| r3 S8 | r3 should_fix | ERA5 bound `date + 5 d` warn until two weeks of 03:05 lags; interior null lands flagged | `test_validate_before_land.py`; `test_known_at.py` |
| r3 S9 | r3 should_fix | first-seen close kept; revisions counted | `test_prices_overlap.py` (keep the latest close) |
| r3 S10 | r3 should_fix | restart case; backoff per ticker | `test_history_backfill.py` (ignore the state file; share one backoff) |
| r3 S11 | r3 should_fix | integration run is the release gate, in the commands | none: process |
| simplify r3 | r3 | `lead-boundary` over hourly envelopes replaces `measure-lead-fill`; AUTO CDC for first sightings; one fill check | as R3-1, r3 S1, r3 S2 |
| owner r4 | decisions.md | Stooq daily CSV with Yahoo fallback; probed, both calls got a proof-of-work page | superseded by owner r4b |
| owner r4b | decisions.md | Stooq dropped; Alpha Vantage 22 CDW + SPY at slot `12` + XLK at slot `13`, no retry, compact refills; Yahoo history per ticker retried without limit; README credits Open-Meteo, Alpha Vantage, Yahoo; question 2 resolved | `test_av_ledger.py` (rotate tickers; slot placement and retry superseded by R4-1 and r4 S9); `test_history_backfill.py` (stop after eight) |
| owner | decisions.md | 7-day outlook; catalog once; personal non-commercial; Alpha Vantage 22 CDW + SPY + XLK daily; Yahoo histories; normals 1991 to 2020; service principal tried; agent on the Agent SDK, contract unchanged | as R2-1 |
| R4-1 | r4, reproduced (arithmetic) | SPY at slot `22`, XLK at `23`, after the close; owed tickers carried on the next CDW slot; serving lag unmeasured, hold hours stated per lag (`slots5.py`); Monday case computed (0 hours under both slot tables); stage 3 measures the lag from the 22:05 and 23:05 envelopes and `check` warns on unexplained hold hours | `test_features_parity.py` (slots `12` and `13`); `test_av_ledger.py` (slots `12` and `13`; carry nothing); `test_check_report.py` (no warning on a late-serving day) |
| R4-2 | r4, reproduced (measured) | table `id` in `ops.guard_state` from `setup`; `id` changed or latest below the cursor is a `replaced` incident; repair by rename and `UNDROP` (measured round 5) | `test_table_guard.py` (ignore the `id`); `test_tamper_detection.py` case B (ignore the `id`) |
| R4-3 | r4, reproduced (measured) | `check` no longer restores; `guard repair` restores to `V_good` and re-inserts kept appends (`RESTORE` under `appendOnly` measured round 5); writes held by `open_incident`, read by `score` and the agent, refusing on an unreadable state; `setup` refuses with an open incident | `test_guard_repair.py` (re-insert violating candidates; `V_good` = latest); `test_tamper_detection.py` case A (restore in `check` by the reconcile); `test_setup_ddl.py` |
| r4 S1 | r4 should_fix | cursor = largest version among the rows evaluated | `test_table_guard.py` (cursor = fresh latest) |
| r4 S2 | r4 should_fix | `userMetadata` tagging measured unavailable; write-ahead act in `ops.guard_acts` matched against history; an interleaved commit leaves the act unmatched; a crash is completed by the next match | `test_guard_repair.py` (complete without the match); `test_setup_ddl.py` (act row after the `ALTER`); `test_setup_rerun.py` (skip the pending-act match) |
| r4 S3 | r4 should_fix | preimage from the `VERSION AS OF` snapshot diff, `table_changes` added when present (feed-off case measured round 5) | `test_tamper_detection.py` (preimage from `table_changes` only) |
| r4 S4 | r4 should_fix | reconcile drops and re-adds a constraint with other text; the guard fails on it | `test_setup_ddl.py` (add only missing constraints); `test_table_guard.py` (compare names only) |
| r4 S5 | r4 should_fix | `guard` task before `score` and again in `check`; incidents keyed `(table_id, first_bad_version)`, one notification and a daily reminder; one failure reason per run; `ack` bounds | `test_check_report.py` (a new row per run; both reasons; any `V`); `test_tamper_detection.py` (second `guard` before repair) |
| r4 S6 | r4 should_fix | unknown operation with an empty diff and unchanged properties warns; with changes, an incident (F12e) | `test_table_guard.py` (pass every unknown operation) |
| r4 S7 | r4 should_fix | `P` rounded up to a whole hour | `test_lead_boundary.py` (no rounding); `test_decision_day.py` (unrounded `P`) |
| r4 S8 | r4 should_fix | horizon 0 omitted in the hours belonging to the previous decision day; `asof.horizons` shared by `score`, `check` and the agent | `test_decision_day.py` (write horizon 0 for the previous date) |
| r4 S9 | r4 should_fix | missed SPY or XLK carried on the next CDW slot, still one call a slot; 24 h 5 min spacing per slot (superseded by R5-1: it could not run on a fixed cron) | `test_av_ledger.py` (carry nothing; carry by a 25th claim; drop the spacing rule) |
| r4 S10 | r4 should_fix | `history_invalid` separate from throttling, retried daily; `check` warns at 3 days pending, fails at 14 and notifies the owner | `test_history_backfill.py` (invalid on the throttle schedule); `test_check_report.py` |
| r4 S11 | r4 should_fix | run length in `silver.v_forecast_fill_runs`; `fail` expectation on `forecast_fill_check.max_run` | `test_silver_known_at_bounds.py` (run length across envelopes; one hour) |
| r4 S12 | r4 should_fix | `check` warns on first-sighting slip above 1 h and on a 24-hour boundary plus 2 h above `P` | `test_check_report.py` |
| r4 weak tests | r4 | `test_features_parity` gets 00:30 and 12:30 price cases; `test_table_guard` replaced table, fresh-latest cursor, wrong text; `test_tamper_detection` violating `UPDATE`, feed off, second `guard` before repair, replaced table; `test_setup_ddl` wrong-text constraint; `test_av_ledger` delayed run across the hour and an unknown result on a SPY slot; `test_silver_known_at_bounds` the view | as each row above |
| simplify r4 | r4 | `setup_versions` list dropped for the act table; `guard repair` replaces the operator runbook | `test_guard_repair.py` |
| backends | Lead, measured today | no warehouse in any job, test or CLI path; jobs on serverless jobs and pipeline compute; CLI, agent and integration tests on Connect serverless; F21 | none: statement; `test_agent_contract.py` runs on Connect |
| R5-1 | r5, reproduced (arithmetic, `repro-round5.md`) | spacing from the previous day's recorded `sent_at` + 24 h, claim first then wait at most 5 minutes; a refused claim recorded in the slot's result file as `sent_at` null, `not_sent`, `spacing`; missing result anchors on claim + 5 min (`ledger6.py`: 365 of 365 a slot at 0 to 120 s start latency, never 25 in a window) | `test_av_ledger.py` (seven days at `:05:30 ± 30 s`: space from the claim; drop the spacing rule) |
| R5-2 | r5, reproduced (arithmetic) | a ticker owed only after its own slot passed for the due session; a base slot whose bar has landed calls CDW; 22 / 1 / 1 on winter, summer and half days, 24 CDW on a Saturday (`ledger6.py`) | `test_av_ledger.py` (summer and half days: owed from the close; base slot always calls its ticker); `test_features_parity.py` (summer half day at 7.5 h lag: owed from the close) |
| r5 S1 | r5 should_fix | act match sets aside appends and maintenance, then compares the planned commits by name, `operationParameters` and `userName` | `test_table_guard.py` (match by name only; require nothing else in the range) |
| r5 S2 | r5 should_fix | `pre_verified_as_of` and `post_verified_as_of` in `ops.guard_state`; writers refuse unless current; not-found is `replaced` | `test_table_guard.py` (set verified on an unknown); `test_tamper_detection.py` case A with `check` unreadable |
| r5 S3 | r5 should_fix | writers read every row of `ops.guard_state` | `test_check_report.py` (read the writer's own row only) |
| r5 S4 | r5 should_fix | 30-day retention set by `setup`, held by step 2; repair's reach stated; `--rebuild` from the stored diff when `RESTORE` fails | `test_setup_ddl.py` (omit retention); `test_table_guard.py` (skip the retention check); `test_guard_repair.py` (rebuild from current rows alone) |
| r5 S5 | r5 should_fix | `replaced` repair carries the replacement's valid rows to the original; `ack --adopt-id` for a deliberate recreate | `test_guard_repair.py` (leave the replacement's rows behind) |
| r5 S6 | r5 should_fix | `UNSET TBLPROPERTIES` on the act-only list; F12e judges properties from `operationParameters` and current state | `test_table_guard.py` (leave `UNSET TBLPROPERTIES` off both lists; pass every unknown operation) |
| framing r2 1 | framing-r2 | egress measured from a serverless Connect UDF to both hosts, keyless; F6a for a refusal; jobs-compute confirmation at the first `dev` ingest | none: measurement (`probe.out`); `test_check_report.py` (`unreachable`) |
| framing r2 2 | framing-r2, owner "Try a second principal, fall back to one" | `weather-signal-agent`: `gold` read and `EXECUTE`, `MODIFY` on `gold.recommendations` and `gold.agent_runs` only, measured on a throwaway principal (deleted); `ops` schema for the guard tables and event log, schema-level grants; README gap per column | `test_bundle_schema.py` (agent `MODIFY` on `ops`); `test_agent_contract.py` as the agent (grant `MODIFY` on `gold.signal`; `SELECT` on `ops`) |
| framing r2 3 | framing-r2 | job principal: `CREATE TABLE` and `CREATE MATERIALIZED VIEW` on the pipeline schemas, `READ VOLUME` on `bronze.seed`, `EXECUTE` on `gold.cdw_signal` | `test_bundle_schema.py` (drop `CREATE MATERIALIZED VIEW`; drop `bronze.seed`) |
| framing r2 4 | framing-r2 | `lifecycle.prevent_destroy` on the `prod` schemas and volumes; destroy behaviour stated unverified | `test_bundle_schema.py` (drop it on `bronze.raw`) |
| framing r2 5 | framing-r2 | retention properties set and guarded against predictive optimization's `VACUUM`; repair's reach; allowlist from a week of history and the predictive optimization table; row filters and masks in step 2 | as r5 S4; `test_table_guard.py` (row filter) |
| framing r2 6 | framing-r2 | wheel artifact, job `environments` at version 4, pipeline `environment.dependencies`, Connect 17.3 on the Mac; `performance_target: STANDARD` | `test_bundle_schema.py` (drop the wheel from one job) |
| framing r2 7 | framing-r2 | row tracking, audit and query history, table lineage, data quality monitoring weighed in "Alternatives considered"; daily lineage and audit cross-check adopted as a warning | `test_check_report.py` (an unexpected writer warns) |
| framing r2 8 | framing-r2, round-1 change 2 | `UPDATE` and `DELETE` rejected on `gold.recommendations`; agent contract run as the agent principal | `test_recommendations_table.py` (drop `appendOnly`); `test_agent_contract.py` |
| framing r2 small | framing-r2 | `system.lakeflow` for stage 3 durations; lineage from the model to its training tables; volume lineage stated as the envelope's | none: statement |
