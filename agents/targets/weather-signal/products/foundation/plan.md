---
slug: foundation
target: weather-signal
task: design
track: products
round: 4
written: 2026-11-17
revised: 2026-11-17 round 2 (review-design.md, framing.md, repro-round1.md); round 3 (review-design-r2.md, repro-round2.md); round 4 (review-design-r3.md, repro-round3.md)
status: design, no code
repository: ~/Developer/databricks/weather-signal (not created yet)
python: "3.12 (Databricks Connect 17.x, serverless environment)"
inputs:
  - targets/weather-signal/PLAN.md
  - targets/weather-signal/INTAKE.md
  - knowledge/workspace-weather-signal.md
  - state/decisions.md (through "SPY/XLK: Stooq daily CSV, Yahoo fallback", 2026-11-17)
  - evidence/2026-11-17/alphavantage-probe.md, stooq.csv
  - products/foundation/review-design.md, framing.md, repro-round1.md
  - products/foundation/review-design-r2.md, repro-round2.md
  - products/foundation/review-design-r3.md, repro-round3.md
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
  - {name: tests/unit/test_index_prices_feed.py, ci: [linux]}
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

Round 4. The Item map at the end ties every review item, rounds 1 to 3, to its change and its test.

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
| `action in (signal_action, 'hold')`, non-null `action` and `confidence` | Delta CHECKs, against a writer that does not first drop them (measured: they reject a flip and reject NULL) | hourly `check`: constraint state and history | any identity with `MODIFY` (measured) |
| no row updated or deleted | `delta.appendOnly = true`, against a writer that does not first unset it (measured: `UPDATE` and `DELETE` fail) | hourly `check`: property state and history | any identity with `MODIFY` (measured) |
| the constraints and property stay set | nothing; no privilege short of denying `MODIFY` stops it, and the writers need `MODIFY` | hourly `check` from `DESCRIBE HISTORY` and current state; it restores the property and constraints and records an incident | a tamper inside one hour is detected, not prevented; restoring row contents is an operator act |
| one row per `(as_of, target_date)` | insert-only `MERGE` (round 1 repro: six concurrent merges, one row) and a source asserted unique before the merge (an insert-only merge does not de-duplicate its own source, measured) | the audit view counts duplicates | nothing further claimed |

Measured in round 3 by the reviewers, as a service principal holding only `SELECT` and `MODIFY` on an
append-only table: `INSERT` ran, `UPDATE` failed, then `SET TBLPROPERTIES ('delta.appendOnly' =
'false')`, `UPDATE`, `DROP CONSTRAINT` on the owner's constraint, `ADD CONSTRAINT` and `DROP
CONSTRAINT` all ran; only `DROP TABLE` was refused (needs `MANAGE`). Free Edition, one workspace, one
table. So the property and the CHECKs stop accidents and bugs in our own writers, not an identity
that means to rewrite; nothing in Unity Catalog the writers can hold prevents that. I2's guarantee is
therefore: **every change other than an append is detected within the hour, named with its version,
user and time, and the property and constraints are put back.** The rows a tamper rewrote are found
from the change data feed and restored by the operator.

**The guard.** `check` runs hourly in `weather-signal-score` and reads, per job-owned table:

1. Current state: `SHOW TBLPROPERTIES` has `delta.appendOnly = true`, `delta.enableChangeDataFeed =
   true` and each named `delta.constraints.*` with its expected text.
2. History: `DESCRIBE HISTORY` from the cursor's version + 1 to the latest. Allowed anywhere: `WRITE`,
   `MERGE`, `OPTIMIZE`, `LIQUID TAGGING`, `VACUUM START`, `VACUUM END` (the last three measured on a
   clustered table after `OPTIMIZE` and `VACUUM`). Allowed only at versions `setup` recorded:
   `CREATE TABLE`, `ADD CONSTRAINT`, `SET TBLPROPERTIES`. Anything else, including `UPDATE`,
   `DELETE`, `DROP CONSTRAINT`, `RESTORE` and any operation name not seen before, is an incident.
3. The cursor: `gold.guard_state`, one row per table (`table_name`, `checked_version`,
   `setup_versions`, `open_incident`), written only by `check` and `setup`. It advances only after a
   pass. An incident leaves it where it was, so `check` fails every hour until the operator runs
   `weather-signal guard ack --table T --through V`, which records who acknowledged and moves it.
4. On an incident or a missing property or constraint, `check` writes `gold.guard_incidents`
   (versions, operations, `userName`, timestamps, and the `update_preimage` and `delete` rows from
   `table_changes(T, v)`), re-applies the property and constraints through `setup`'s reconcile,
   fails the run and notifies; the versions its own restore creates are added to `setup_versions`, so
   the restore is not the next hour's incident. Score and the agent refuse to write while
   `open_incident` is set.

`gold.guard_state` and `gold.guard_incidents` are themselves `MODIFY`-able by the same identity; a
tamper that also rewrites them is not caught by this design, and the README says so. With the
service principal, the owner's user is the only identity besides the writer; with the fallback, the
writer is the owner. The guarantee above is the same in both.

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

Read, not measured: ERA5 "daily with 5 days delay"; Free Edition's quota shuts compute "for the rest
of the day, or possibly the rest of the month"; Alpha Vantage allows 25 requests a day, its reset
time unpublished.

## Unity Catalog layout and identity

Stage 3 runs `CREATE CATALOG IF NOT EXISTS weather_signal` once, by hand. Success sets the bundle's
`catalog` variable to `weather_signal` and adds a `resources.catalogs` entry; any error, including an
unknown answer, leaves `workspace`. The outcome is recorded in
`evidence/<date>/foundation/catalog-attempt.md`. The plan writes `<cat>` for the winner.

**Service principal: try once, fall back (owner).** Stage 3 runs `databricks service-principals
create --display-name weather-signal-runner` once, then tries to give it an OAuth secret. Free Edition
has no account-level APIs, and workspace-level OAuth secrets for a service principal are unproven
here, so each step's outcome (created, secret issued, Connect session opened as it) goes into
`evidence/<date>/foundation/sp-attempt.md`. The reviewers' round 3 run did each step but the Connect
session on this workspace (measured), and needed the `databricks-sql-access` and `workspace-access`
entitlements, so the attempt adds them. The bundle carries both outcomes as one variable:

| Piece | Service principal works | Fallback: owner's user |
|---|---|---|
| bundle variable `runner` | `service_principal_name: <application id>` | `user_name: <owner>` |
| `prod` `run_as` | `${var.runner}` | same variable |
| secret scope ACL on `weather-signal` | `READ` for the principal; owner `MANAGE` | owner `MANAGE` only |
| grants | principal: `USE CATALOG`, `USE SCHEMA` on all three; `READ VOLUME`, `WRITE VOLUME` on `bronze.raw`; `SELECT` on silver and gold; `MODIFY` on `gold.signal`, `gold.recommendations`, `gold.guard_state` and `gold.guard_incidents`; `EXECUTE` on the functions. Owner: ownership | owner: ownership; no separate grants |
| agent's Connect credential | profile `weather-signal-agent` in `~/.databrickscfg` (mode 600), M2M client id and secret | profile `weather-signal`, the owner's U2M OAuth |
| what the principal buys | jobs and agent no longer act as the owner; history names who changed what | none; history names the owner for every act |
| I2 guard | detection and restore, the same in both columns: `MODIFY` is enough to unset `appendOnly` and drop constraints (measured) | same |

Free Edition limits one active pipeline per type, so `dev`'s is triggered by hand and the integration
test skips with a reason when `prod`'s update is running.

| Target | Mode | Schemas | Schedules |
|---|---|---|---|
| `dev` | `mode: development` | `dev_bronze`, `dev_silver`, `dev_gold` | paused |
| `prod` | `mode: production`, `run_as: ${var.runner}`, `permissions` explicit | `bronze`, `silver`, `gold` | live |

Objects: volume `bronze.raw` (gzipped envelopes, never rewritten or deleted by code); volume
`bronze.ledger` (Alpha Vantage slot files); volume `bronze.seed` (`metros.csv`, `sessions.csv`);
pipeline tables in `bronze`, `silver`, `gold`; job-owned append-only `gold.signal` and
`gold.recommendations`; `check`-owned `gold.guard_state` and `gold.guard_incidents`; registered model `gold.cdw_signal`, alias `champion`; SQL functions
`gold.fn_agent_inputs`, `gold.fn_forecast_index`, `gold.fn_prices`; view
`gold.v_recommendation_audit`; secret scope `weather-signal`, key `alphavantage-api-key`. No
partitions; explicit liquid clustering keys on time-keyed tables.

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
| CDW daily | Alpha Vantage `TIME_SERIES_DAILY` compact | job only | every hour, all 24 calls on CDW (owner) |
| SPY, XLK daily | Stooq CSV `q/d/l/?s={t}.us&i=d` (owner), Yahoo `v8/finance/chart/{T}` as fallback | Mac only | daily from 22:20 UTC, last 10 sessions |
| SPY, XLK, CDW history | Stooq CSV, Yahoo fallback, or a file the owner saves from a browser | Mac, once | 2013-06-27 on |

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
hour between samples, with no floor. It is fixed before the
backtest is run and recorded with its evidence query; until then the provisional value is
**`P = 30 h`**, above the expected peak by seven hours.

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
lead-0 values is the fill signature, and fails the update. Fill is wholesale (every hour past the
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

`PriceSource.fetch(ticker, start, end) -> RawResponse`, with `AlphaVantageDaily`, `StooqDailyCsv`,
`YahooChartDaily` and `BrowserSavedCsv` (a file in `bronze.seed`); parsing in `weather_signal.ingest.price_bars` returns
`(ticker, trade_date, open, high, low, close, volume)`. Returns use the unadjusted `close` from both
sources, in the backtest and live alike; dividends drop the price on ex-dates for the signal and
buy-and-hold equally, and the analysis says so. A daily move past 40% fails the pipeline as a split.
A bar for session `s` is complete when `fetched_at >= close(s) + 15 min`.

**Alpha Vantage: CDW every hour.** 24 calls a day, one each hour, from the job only. The ledger is
per UTC day in `bronze.ledger/alphavantage/{yyyy-mm-dd}/{HH}.json`, claimed by create-if-absent upload
before the call; slot names `00` to `23` only, so a 25th claim in a UTC day has no name and is refused
before the network. There is no spare slot and no retry: Alpha Vantage's reset time is unpublished and
unmeasured, and with one spare per UTC day two spares either side of a reset could make 26 calls in
the provider's 24 hours. Without a spare, any 24-hour window holds at most 24 calls whatever the reset.
A missed or failed hour costs nothing the next hour does not repair, since every response carries the
last 100 sessions. The 25th call of the allowance stays unused as the margin. The Mac does not call
Alpha Vantage, so the key lives in the secret scope (put from the file through stdin) and nowhere
else in the running system; the `apikey` parameter is removed from the envelope, no URL is logged, and
an exception's message is rebuilt without the URL. A 200 without `Time Series (Daily)` (a rate note)
fails validation and lands nothing.

**SPY and XLK: Stooq first, Yahoo second, from the Mac (owner).** Neither works headless today
(measured): Stooq answered both probe calls, on `.com` and `.pl`, with a JavaScript proof-of-work page
and no CSV, as it did earlier the same day; Yahoo has returned 429 on seven of seven tries across the
rounds. The adapter does not solve Stooq's challenge, since that is a bot check the site chose to put
there. Stooq's coverage back to 2013, its columns, whether its closes are adjusted and what it returns
for a missing day are therefore **unmeasured**; the design assumes, from Stooq's documented CSV and to
be confirmed, `Date,Open,High,Low,Close,Volume` with split- and dividend-adjusted closes, and a body of
`No data` for a range with no sessions.

What the feed does with that:

- Cadence: from 22:20 UTC each session the Mac's launchd job asks Stooq for the last 10 sessions of
  each ticker; a non-CSV body (the challenge page, `No data`, HTML of any kind) is a miss, and the same
  run asks Yahoo `range=5d`. A ticker stops for the day once its session bar has landed from either.
- Backoff, per ticker and per source, across runs through a state file
  (`~/.local/state/weather-signal/prices.json`): 10 minutes doubling to 2 hours, until 13:00 UTC the
  next day; then the session is a counted gap, and the next session's 10-session call fills it. A 429
  or challenge from one ticker does not stop the other ticker's call to the other source.
- Adjusted closes: if Stooq's closes are adjusted, a dividend rewrites every earlier close. The MV
  keeps the first-seen close per `(ticker, trade_date, source)` (S9), and features use returns, which
  adjustment changes by at most the dividend yield on the ex-date; stage 3 records which it is by
  comparing two fetches across an SPY ex-date, and if adjusted the history and the steady feed must
  come from the same source.
- History: the one-time CDW, SPY and XLK histories try Stooq, then Yahoo, eight attempts each with
  the same backoff. If neither lands in stage 3's first week, the history comes from a CSV the owner
  saves from Stooq in a browser into `bronze.seed/prices/{ticker}.csv`, recorded with the save time;
  that is question 3.
- Stage 3 gate: the analysis does not start until SPY and XLK history has landed from some source,
  and the steady feed has landed five consecutive sessions without a gap. If the steady feed never
  lands, SPY and XLK controls are dropped from live features (the model refits without them) or the
  owner gives two of Alpha Vantage's 24 daily calls to them; that is question 3 too.
- The README credits Stooq (stooq.com) as the source of SPY and XLK daily prices, beside Open-Meteo
  and Alpha Vantage.

### Price `known_at`, and the minimum across sources

- Alpha Vantage bar: the first `fetched_at` of an Alpha Vantage envelope containing it.
- Steady Stooq or Yahoo bar: the first `fetched_at` of an envelope from that source containing it.
- History bar (any source, including a browser-saved file): `close(s) + 24 h`, conservative against
  the one sample (11-16's close was the newest at the 11-17 open and at 18:00), until stage 3
  replaces it with the largest first-seen lag over two weeks of the steady feeds.
- `silver.prices_daily` is a materialized view, one row per `(ticker, trade_date)`: `close` is the
  primary source's first-seen close (Alpha Vantage for CDW, Stooq then Yahoo for SPY and XLK; a later
  envelope with a different close for the same bar is counted as a revision and warns, and never
  replaces it), and `known_at` the minimum over every source whose first-seen close agrees within
  0.5%. A disagreeing source lends no time and warns; `check` reports the number of sessions in the
  last 30 with a disagreement as a metric, and fails above five. The 100 sessions Alpha Vantage
  returns at launch keep their history times and stay visible to the backtest.

Price features do not depend on when a bar was first seen: at a decision on session `t` they use
closes through the **previous session** (the calendar's session before `t`, not the calendar day) for
every ticker, and `visible` must confirm each is known, else `stale_prices`. A steady bar seen an hour
after the close cannot make live controls fresher than the fitted ones. The reverse is a stated parity
break: when the steady feed missed session `t - 1`, it is filled at 22:20 on `t`, after the 21:30
decision, so every live hour of `t` holds for `stale_prices` while the backtest sees that bar at
`close + 24 h`. Conservative, counted in `check`, and a case in `test_features_parity`.

### Landing, validation and idempotency

Validated responses land as gzipped envelopes: `source`, `request` (no credentials), `slot`, `host`,
`fetched_at`, `http_status`, `ratelimit_cost`, `body_sha256` over the exact bytes, and `body_text`.

Validation (`weather_signal.ingest.validate`, pure): parseable JSON, or for Stooq a CSV whose first
line is the expected header (anything else, the challenge page included, is a miss). Previous Runs: 50
locations, the expected hour count, no nulls in `temperature_2m` or in any `previous_dayN` whose
`known_at <= fetched_at`. ERA5 steady: 50 locations, 14 days, and per variable a null suffix of at
most 10 days (measured: up to six days of null mean, a seventh with null max and min); a null before
the suffix lands the envelope with `flag = interior_null` and a warn, and that day is not first-seen
until a later envelope carries it, so one missing mid-window value does not stop 14 days of landing.
Prices: the ticker, `Time Series (Daily)`, `chart.result` or CSV rows present, at least five sessions,
newest at most two sessions behind the fetch. A failed check lands nothing and logs why.

Path: `/Volumes/<cat>/bronze/raw/{source}/{yyyy}/{mm}/{dd}/{HH}/{key}.json.gz`, where `slot` is the
`as_of` hour for hourly feeds, the day for ERA5 and daily Yahoo, the span for backfill, and `key` is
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
the retry. Yahoo: the cross-run backoff above. Storage: 77 KB gzipped an hour for weather, about 0.7 GB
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
| :05 | job `weather-signal-ingest` | Previous Runs, Alpha Vantage CDW, ERA5 at 03:05 |
| :20 | Mac | weather fallback if missing; SPY and XLK (Stooq, then Yahoo) from 22:20 |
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
  0 is yesterday's date, which is not scored, so the outlook shows six dates for three hours a day,
  and the UI says why.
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
Expectation counts come from the event log, published as `gold.pipeline_events`. A failing flow does
not stop parallel flows, so "last good version" holds per table.

| Table | Kind | Key | Expectations (action) |
|---|---|---|---|
| `bronze.raw_envelopes` | streaming, Auto Loader, explicit schema, gzip | path | `sha2(body_text, 256) = body_sha256` (drop); `http_status = 200` (drop); `body = parse_json(body_text)` |
| `silver.metros` | MV | `cbsa_code` | 50 rows, weights sum to 1, continental box (fail) |
| `silver.sessions` | MV | `session_date` | from `sessions.csv`; `end_date` column |
| `silver.weather_observed_daily` | streaming, AUTO CDC SCD1 by `fetched_at` | `(cbsa_code, date)` | bounds, order (drop); `known_at` bound (warn until stage 3 measures two weeks of lags, then fail) |
| `silver.first_seen` | MV, one parameterised view | `(source, entity, date)` | first `fetched_at` at which ERA5 has all three variables non-null for all 50 points, or a price source holds the bar |
| `silver.forecast_hourly` | streaming, AUTO CDC SCD1 sequenced by `-unix_timestamp(fetched_at)` | `(cbsa_code, valid_time, lead_days)` | bounds (drop); fill signature, six hours equal to the envelope's lead 0 (fail) |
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
`RUN_DURATION_SECONDS` at twice the first week's median, notifying the owner.

- `weather-signal-ingest`, `0 5 * * * ?` UTC: Previous Runs; Alpha Vantage CDW (ledger slot `HH`);
  ERA5 at 03:05. One Python task, no Spark session.
- `weather-signal-score`, `0 30 * * * ?`: `refresh` (pipeline task); `score` (asserts its frame has
  one row per `(as_of, target_date)` and fails otherwise, then an insert-only `MERGE` into
  `gold.signal`, horizons 0 to 6, horizon 6 as `horizon_unavailable`); `check` (fails when no signal
  rows exist for the `as_of`; then the guard in "The invariants": state, history from the cursor
  against the allowlist, incident record, restore, notify; plus the price-disagreement and revision
  counts and the calendar's end date as metrics).
- `weather-signal-setup`, by hand: creates or reconciles the job-owned tables, functions and view.

A file arrival trigger is left out: the score runs at a fixed `as_of` after both writers' windows.

**Quota.** No published number. Light by construction: no Spark in `ingest`, about 350 new forecast
rows an hour into silver, one `as_of` scored per run, backfill off-workspace, no warehouse or endpoint
in the hourly path. Measured in stage 3's first 24 hours: task `execution_duration` (`jobs list-runs
--expand-tasks`), pipeline update durations (`pipelines list-updates`), DBUs from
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
Databricks Connect:

| Function | Returns |
|---|---|
| `gold.fn_agent_inputs(as_of TIMESTAMP)` | per `target_date`: `horizon_days`, `signal_action`, `score`, `signal_confidence`, `reasons`, `model_name`, `model_version`, `forecast_anomaly_c`, `forecast_known_at`, `last_close`, `last_close_date`, `ret_5d`, `inputs_max_known_at` |
| `gold.fn_forecast_index(as_of TIMESTAMP)` | `target_date`, `lead_days`, `index_c`, `normal_c`, `anomaly_c`, `known_at` |
| `gold.fn_prices(ticker STRING, days INT)` | daily bars |

It polls `fn_agent_inputs(HH:30)` until :55, then records no decision. It writes only through:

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
'true')`; read `SHOW TBLPROPERTIES`; add
each missing `delta.constraints.<name>`; set `appendOnly` if absent; read again and fail unless all
are present. `score`, `check` and the agent read the same properties before writing and refuse a table
missing any.

## Failure semantics

"Unknown" is a timeout, a permission error or an unreadable answer; it never authorizes a removal or a
second write.

| # | Act | Yes | No | Unknown | Mechanism |
|---|---|---|---|---|---|
| F1 | Mac asks whether a weather slot exists (`get_metadata`) | skip | fetch, validate, `put_if_absent` | same as no | deterministic key |
| F2 | `put_if_absent` of an envelope | 2xx: done | 409: the other writer landed it; done | other status or none: nothing kept; next attempt refetches | status code only; body never parsed (plain-text 409 measured) |
| F3 | Validate before landing | land | land nothing, log | parse error is no | `ingest.validate`; ERA5 null suffix allowed |
| F4 | Open-Meteo fetch | 200: validate | non-429 4xx: log | 429, 5xx, timeout: retry by policy, then nothing | `http.fetch(policy)` |
| F5 | Claim Alpha Vantage slot `HH` | call | 409: already called this hour; no call | no call | `put_if_absent`; slots `00`..`23` only |
| F6 | Alpha Vantage fetch after a claim | land if valid | rate note or 4xx: nothing; slot spent | timeout: nothing; slot spent | the next hour repairs; no spare |
| F7 | SPY or XLK daily fetch (Mac): Stooq, then Yahoo | CSV or JSON valid: land; that ticker stops for the day | challenge page, `No data`, 429: that source backs off for that ticker, 10 min doubling to 2 h until 13:00 next day, then a counted gap | same as no | per-ticker, per-source state file; the 10-session call refills |
| F8 | Backfill budget | send | sleep to the window or the ledger's next slot | header missing: formula and ledger | ledger |
| F9 | Silver `known_at` bound (fail ones) or fill signature | pass | that table's update fails; gold keeps its last version; `check` sees no signal | unevaluable: fail | expectations `fail` |
| F10 | `score` frame unique on `(as_of, target_date)` | merge | fail the run | n/a | assertion before `MERGE` |
| F11 | Freshness at scoring | score | `hold` with `stale_*` | `hold` with `stale_unknown` | base class |
| F12 | `check`: state, history from the cursor, allowlist | pass; cursor advances | incident: record with `table_changes` rows, restore property and constraints, fail, notify; cursor stays | fail and notify; cursor stays; restore not attempted | `gold.guard_state`, `gold.guard_incidents` |
| F12a | Writer finds `open_incident` set | n/a | refuse to write; log | refuse | `score` and the agent read `gold.guard_state` first |
| F12b | Operator acknowledges | cursor moves through the named version; `open_incident` cleared | n/a | nothing changes | `weather-signal guard ack` |
| F13 | Agent reads `fn_agent_inputs(HH:30)` | decide | poll to :55, then none | Connect fails: none; agent log | gap rule |
| F14 | Agent `MERGE` | inserted | key exists: no-op | re-read by key: this `trace_id`, done; another, leave and log; absent, retry once | insert-only `MERGE`, append-only |
| F15 | CHECK rejects | n/a | n/a | retry once as `downgrade`, reason `constraint_rejected`; second rejection fails | Delta CHECK |
| F16 | Job overlap | n/a | next run skipped | n/a | `max_concurrent_runs: 1` |
| F17 | Quota shutdown | n/a | jobs fail; Mac weather ingest continues if the Files API answers; no Alpha Vantage; gap | as no | gap rule |
| F18 | Service-principal attempt | runner = principal, entitlements, grants and ACL applied | runner = owner, recorded; guard unchanged | any step unknown: treated as no for that step and every later one | `sp-attempt.md`, bundle variable |
| F19 | Catalog attempt | `weather_signal` | `workspace` | `workspace` | `catalog-attempt.md` |
| F20 | Reprocessing | operator full refresh rebuilds silver and gold from envelopes | n/a | n/a | nothing deletes envelopes; job-owned tables are not rebuilt |

Every wait has a bound: HTTP 30 s and 60 s, three Open-Meteo attempts, `Retry-After` 120 s, the
Stooq and Yahoo backoff to 13:00 the next day, the agent's poll to :55, Connect 120 s to first result. Nothing in the
design deletes a file or a row.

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
- **Prevention of tampering by privileges**: measured not to hold; `MODIFY` is enough.
- **Solving Stooq's proof-of-work**: a bot check the site chose; not circumvented.
- **A spare Alpha Vantage slot**: rejected, since an unknown reset time lets two spares make 26.
- **Yahoo or Stooq from the job too**: rejected; the job's IP is untested against either, and both
  block headless clients today (measured).
- **The SDK's `files.upload`**: rejected after its parser failed on plain-text 409s.
- **Relying on `delta.appendOnly` alone**: rejected; the owner can unset it (measured).
- **Historical-forecast API, `best_match`, CBSA centroids, partitions, a Mac spool, a write lock**:
  rejected in rounds 1 and 2 for the reasons recorded there.

## What this does not do

- No agent, UI, API or MCP server; products/agent and stage 7.
- No intraday prices. CDW returns are unadjusted (Alpha Vantage); SPY and XLK may be adjusted
  (Stooq, unmeasured); controls only, and the notebook says which.
- No signal for horizon 6: lead 8 is null and lead 7 is not visible within the decision day.
- No prevention of a writer rewriting `gold.signal` or `gold.recommendations`; detection within the
  hour and restore of the property and constraints, with rows restored by the operator.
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
| `test_av_ledger.py` | unit | linux | fake transport: hour `HH` claims slot `HH`; 409 and unknown both mean no call; a 25th claim in a UTC day raises before any request; every call is CDW | add slot `24`; call on unknown; rotate tickers |
| `test_backfill_driver.py` | unit | linux | fake clock: minute, hour and day ceilings; resume from existing keys | raise the day ceiling to 10,000 |
| `test_http_retry.py` | unit | linux | Open-Meteo retries 429/5xx/timeout three times, never 404 | retry on 404 |
| `test_index_prices_feed.py` | unit | linux | fake clock and transport: the challenge page and `No data` are misses that fall to Yahoo in the same run; backoff 10 min doubling to 2 h, to 13:00 next day, then a counted gap; per ticker and per source (a 429 on XLK does not re-call SPY once it landed); a restart mid-backoff reads the state file and waits | treat HTML as CSV; ignore the state file; share one backoff across tickers |
| `test_files_put.py` | unit | linux | fake transport returning 204, 409 with JSON, 409 with plain text `409 Conflict`, 500, timeout: created, exists, exists, unknown, unknown | parse the body to classify |
| `test_landing_key.py` | unit | linux | 50 distinct requests, 50 paths; same request and slot from two writers, one path | key by hour alone |
| `test_validate_before_land.py` | unit | linux | must-land: `era5-now.json` (trailing nulls), the reviewers' Previous Runs payload; must-land with `interior_null`: a null before the suffix; must-reject: 49 locations, a suffix of 11 days, an Alpha Vantage rate note, the Stooq challenge page (`scratch/stooq/spy.csv`) | reject any null; accept the HTML page |
| `test_secrets_redaction.py` | unit | linux | envelope, logs and a raised error carry no `apikey` value | log the URL on error |
| `test_price_bars.py` | unit | linux | completeness from the calendar; both sources parse to one shape | use `bar_start + 1 day > fetched_at` |
| `test_sessions.py` | unit | linux | generated calendar reaches 2035-12-31; a date past the end warns, inside the range a non-session fails | generate with the library's default end |
| `test_lead_boundary.py` | unit | linux | `lead_boundary` on the 18:07, 18:35, 18:41 payloads gives 13.1 to 13.7 h (N=4..7) and 16.1 to 16.7 h (N=3); `P` = max over the samples + 2 h, no floor; a sample set with a 22.4 h point gives 24.4 h | floor `P` at 20 h; take the median |
| `test_decision_day.py` | unit | linux | `D(as_of)` at `P` = 24, 28, 30: 00:30 to 02:30 map to the previous day at 28, 00:30 to 04:30 at 30, none at 24; the lead-`k+2` last-hour value is visible at every `as_of` of its decision day for each `P`; 21:30 maps to its own date for `P` < 46.5 h | `D` = UTC date of `as_of` |
| `test_run_known_at.py` | unit | linux | reviewers' payloads at 17:55, 18:07, 18:24: no kept value has `v - 24N h` within 16.4 h of the fetch; every lead-fill hour (equal to lead 0) is dropped | set `P` to 6 h |
| `test_known_at.py` | unit | linux | ERA5 fixture: no null variable marked known; backfill constant 8 days; price history 24 h, browser-saved file included | ERA5 constant 7 days; price constant 15 min |
| `test_no_lookahead.py` | unit | linux | `visible` excludes `known_at > as_of`; `LookaheadError` on a forged row | `<` reversed |
| `test_as_of_grid.py` | unit | linux | live minute 30; backtest 21:30 on sessions, after every close including half days | backtest at close + 15 min |
| `test_index.py` | unit | linux | weighted mean, normals 1991 to 2020, a 49-metro day absent | normals from 2001 |
| `test_features_parity.py` | unit | linux | at 21:30 on a shared session, live and backtest give identical features; at 23:30 (`P` = 24) the lead column is `k+2` for every target, where the smallest usable is `k+1`; at 01:30 (`P` = 28) features equal those at 21:30 of the previous decision day for the same target dates at the same leads; a missed previous-session bar gives `stale_prices` live and a visible bar in the backtest; horizon 6 gives `horizon_unavailable` | smallest-usable lead per hour; decision day = calendar date |
| `test_signal_model.py` | unit | linux | `stale_*` and `horizon_unavailable` give `hold`; `AlwaysHold` never trades | remove the freshness rule |
| `test_score_frame.py` | unit | linux | a frame with two rows for one key fails before any merge | remove the uniqueness assertion |
| `test_analysis_stats.py` | unit | linux | planted relationship found; noise false positives at most 10% over 200 fixed seeds | drop Bonferroni |
| `test_backtest.py` | unit | linux | canary filtered; entry at close `t+1`, exit at close `t+2`; costs applied | fill at close `t` |
| `test_metros_seed.py` | unit | linux | 50 rows, weights sum to 1, rank 50 Hartford | drop the Nashville map |
| `test_setup_ddl.py` | unit | linux | reconcile adds only missing constraints and sets `appendOnly` and the change data feed, and records its versions in `gold.guard_state`; no inline CHECK emitted | add every constraint unconditionally |
| `test_table_guard.py` | unit | linux | must-pass: the reviewers' recorded history of a clustered, optimized, vacuumed table (`r33.out`); must-fail: `UPDATE`, `DELETE`, `DROP CONSTRAINT`, `RESTORE`, an unknown operation, `SET TBLPROPERTIES` after setup, and an unset restored within the hour (`SET TBLPROPERTIES, UPDATE, SET TBLPROPERTIES`); the cursor moves only on a pass | allow `SET TBLPROPERTIES` at any version; remove `VACUUM END` from the allowlist; advance on failure |
| `test_bundle_schema.py` | unit | linux | YAML against the committed schema; `prod` `run_as: ${var.runner}`, `permissions`, `grants`, `health`; both `runner` values validate | remove `run_as` from `prod` |
| `test_open_meteo_payloads.py` | contract | linux | recorded archive, Previous Runs and `previous_day8` all-null payloads parse | treat an all-null column as data |
| `test_price_payloads.py` | contract | linux | Yahoo daily, an Alpha Vantage compact fixture and a Stooq CSV fixture (hand-written from the documented header until stage 3 records a real one) parse to the same columns | read Yahoo `adjclose` |
| `test_bronze_envelope.py` | spark-local | linux | a gzipped envelope through the pipeline's reader passes the hash check and parses to VARIANT | store the parsed body |
| `test_silver_known_at_bounds.py` | spark-local | linux | each price and ERA5 bound selects a row forged 48 h early; with `P` mistyped as 12 h the fill signature fires on the reviewers' 18:35 payload, at 24 h it finds nothing; one chance match of a single hour does not fire | bound against `fetched_at` only; signature on one hour |
| `test_forecast_first_sighting.py` | spark-local | linux | three hourly envelopes repeating values, fed in one micro-batch in reverse order: one row per `(cbsa, valid_time, lead)`, the earliest `fetched_at` | put `fetched_at` in the key; sequence by `+fetched_at` |
| `test_first_seen.py` | spark-local | linux | ERA5 first seen only when all three variables are present; a price bar's first envelope wins | use the mean alone |
| `test_prices_overlap.py` | spark-local | linux | CDW in history (`close + 24 h`) and in Alpha Vantage at launch: `known_at` is the history time; a disagreeing source lends none and is counted; a later envelope with a revised close keeps the first close and counts a revision | take the primary source's time; keep the latest close |
| `test_silver_transforms.py` | spark-local | linux | forecast daily mean over 24 hours; split guard | allow a 50% move |
| `test_gold_views.py` | spark-local | linux | index and forecast index drop partial days | drop the `n_metros` filter |
| `test_bundle_validate.py` | integration | macos-local | `bundle validate -t dev` and `-t prod` | unpause `dev` |
| `test_volume_landing.py` | integration | macos-local | 60 keys x 3 writers behind a barrier, three runs, through `put_if_absent`: one created per key, the rest exists, none unknown; 24 ledger slots plus a 25th | `overwrite=true` |
| `test_pipeline_dev.py` | integration | macos-local | fixture envelopes including the forged price envelope and a fill row: event-log counts match; both fail the update; forecast first sightings de-duplicate across envelopes | bound as `drop` |
| `test_setup_rerun.py` | integration | macos-local | `setup` twice succeeds; stopped after `CREATE` leaves a table `score` refuses; a third run completes it | `ADD CONSTRAINT` without the existence check |
| `test_signal_table.py` | integration | macos-local | second `score` for an `as_of` is a no-op; `UPDATE` and `DELETE` fail | drop `appendOnly` |
| `test_recommendations_table.py` | integration | macos-local | `signal_action` comes from `gold.signal`; no signal, no row; flips and NULLs rejected; audit view empty, then lists a hand-inserted row | take `signal_action` from a parameter |
| `test_tamper_detection.py` | integration | macos-local | as the runner, on a `dev` copy: unset `appendOnly`, `UPDATE` a row, drop a constraint, restore all three within the hour; `check` then fails, records an incident with the version, user and the `update_preimage` row, restores property and constraints, leaves the cursor; `score` refuses to write; after `guard ack` the next `check` passes | advance the cursor on failure; judge by current state alone |
| `test_guard_maintenance.py` | integration | macos-local | a clustered `dev` table after `OPTIMIZE` and `VACUUM` (history: `LIQUID TAGGING`, `VACUUM START`, `VACUUM END`): `check` passes and the cursor advances | drop `LIQUID TAGGING` from the allowlist |
| `test_agent_contract.py` | integration | macos-local | through Connect, the three functions' columns and types, and the agent `MERGE` with `args=` | rename a column |

## Verification, as commands

    cd ~/Developer/databricks/weather-signal
    uv sync --locked --all-groups
    uv run ruff check . && uv run ruff format --check . && uv run mypy
    uv run pytest -q tests/unit tests/contract tests/spark
    DATABRICKS_CONFIG_PROFILE=weather-signal databricks bundle validate -t dev
    DATABRICKS_CONFIG_PROFILE=weather-signal databricks bundle deploy -t dev        # owner's word first
    DATABRICKS_CONFIG_PROFILE=weather-signal uv run pytest -q tests/integration    # release gate
    uv run weather-signal backfill --plan            # prints chunks and weighted cost, sends nothing
    uv run weather-signal lead-boundary --hours 72   # stage 3: P from the hourly envelopes, before the backtest
    uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir . --base main

Stage 3 exits with the catalog and service-principal outcomes, the 72 hourly lead-fill boundaries and
the `P` they set, two weeks of ERA5 first-seen lags and the bound they set, SPY and XLK history landed
(or question 2 answered) and five gap-free sessions of the steady feed, whether Stooq's closes are
adjusted, row counts, expectation counts, a second `refresh` adding no rows, 24 hours of task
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
tables can also unprotect them, so an hourly check reads their history, names any change that is not
an append, and puts the protections back.

## What PLAN.md has that this design corrects or could not verify

1. Backfill "a few dozen" calls: about 20,000 weighted.
2. Historical forecast archive: no lead time; the Previous Runs API, from 2021-03-24, one gap.
3. Ten-day outlook: seven days by the owner, the seventh capped to `hold`.
4. Catalog and grants: tried once; grants in the bundle; a service principal tried once.
5. Paid-trial costs: Free Edition, $0, quota-bound.
6. Found since: the forecast host timed out; Previous Runs fills future lead slots with the latest run
   and `previous_day8` is all null; Yahoo blocks for minutes and Stooq serves a proof-of-work page to
   headless clients; ERA5 lands six to seven days late by variable; the Files API answers 409 in plain
   text; `appendOnly` and CHECKs can be removed by any writer with `MODIFY`.

## What this plan could not cite

No `context.md` and no parity items exist for this slug. Databricks behaviour is from documentation,
the bundle schema and the reviewers' warehouse runs; the first `dev` deploy probes the rest
(`pyspark.pipelines`, AUTO CDC sequenced by a negated timestamp, Connect `args=`, the change data feed
on an append-only table, and Stooq's CSV once it answers).

## Questions for the owner

1. None blocking the start of stage 3; the outlook, catalog, licence, tickers, normals,
   service-principal attempt and SPY/XLK source are decided. The round 3 question on horizon 6 is
   withdrawn: it stays `hold`.
2. Stooq and Yahoo both refuse headless calls today (measured). If neither lands SPY and XLK in
   stage 3's first week: you save the three histories from Stooq in a browser once into
   `bronze.seed/prices/`, and for the steady feed give two of Alpha Vantage's 24 daily calls to SPY and
   XLK (Recommended); or drop SPY and XLK from live features and refit without them; or wait on
   Stooq and Yahoo, holding for `stale_prices` meanwhile.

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
| M8 | r1, reproduced | backoff across runs, per ticker and per source, Stooq then Yahoo, until 13:00 next day | `test_index_prices_feed.py` (ignore the state file) |
| framing 1 | r1, reproduced | `body_text`, `sha2`, `parse_json` | `test_bronze_envelope.py` (parsed body) |
| framing 2 | r1, reproduced | `appendOnly` on both job tables; the guard is detection and restore (R3-2) | `test_signal_table.py`; `test_tamper_detection.py`; `test_table_guard.py` |
| framing 3 | r1 | `forecast_hourly` streaming, `forecast_daily` MV; now first sightings only (R2-3) | `test_forecast_first_sighting.py` (`fetched_at` in key) |
| framing 4 | r1 | bitemporal AUTO CDC weighed, not adopted | none: statement |
| framing 5 | r1 | scoring in a job task, version per row | `test_signal_table.py`; `test_signal_model.py` |
| framing 6 to 10 | r1 | modes, `run_as`, `permissions`, `grants`, `health`, `timeout_seconds`, alternatives; Files API now measured | `test_bundle_schema.py`; `test_volume_landing.py` |
| SF1 to SF11 | r1 should_fix | as in round 2: spool dropped, gap rule, parity, MV scoring, calendar completeness, ledger, monthly cap, test fixes, stated limits, storage | the tests named in round 2, carried here |
| R2-1 | r2, reproduced (owner) | all 24 Alpha Vantage calls on CDW; SPY and XLK daily on the Mac with cadence, backoff and first-seen `known_at` (source now Stooq then Yahoo, owner r4); price features through the previous session; normals 1991 to 2020; service principal tried with the fallback table, F18 | `test_av_ledger.py` (rotate tickers); `test_index_prices_feed.py`; `test_index.py` (normals from 2001); `test_bundle_schema.py` (both runners) |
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
| R3-2 | r3, reproduced and widened | no prevention claim: `MODIFY` unsets `appendOnly` and adds and drops constraints (measured); hourly `check` from history and state, cursor in `gold.guard_state`, incident with `table_changes` rows, restore of property and constraints, writers refuse while open, operator `guard ack`; `test_writer_privileges` removed | `test_tamper_detection.py` (advance the cursor on failure; current state alone); `test_table_guard.py` |
| R3-3 | r3, reproduced | allowlist adds `LIQUID TAGGING`, `VACUUM START`, `VACUUM END`; cursor stated | `test_table_guard.py` (remove `VACUUM END`); `test_guard_maintenance.py` on a real clustered table (drop `LIQUID TAGGING`) |
| R3-4 | r3, reproduced | features are a function of decision day and target; parity at 23:30 (`P` = 24, mutation differs) and 01:30 (`P` = 28); like targets at like leads; lead column asserted | `test_features_parity.py` (smallest-usable lead; decision day = calendar date) |
| r3 S1 | r3 should_fix | fill signature after the filter, six consecutive hours equal to the envelope's lead 0, read from bronze; `+12 h` bound dropped | `test_silver_known_at_bounds.py` (signature on one hour) |
| r3 S2 | r3 should_fix | first sighting by AUTO CDC sequenced by negated `fetched_at`; no watermark | `test_forecast_first_sighting.py` (reverse order in one batch) |
| r3 S3 | r3 should_fix | 350 rows an hour | none: figure |
| r3 S4 | r3 should_fix | stage 3 gate on SPY and XLK history and five gap-free sessions; second source Stooq (owner), browser-saved history and Alpha Vantage share as question 2 | `test_index_prices_feed.py`; stage 3 exit |
| r3 S5 | r3 should_fix | a missed previous-session bar holds live and is visible in the backtest; stated and tested | `test_features_parity.py` |
| r3 S6 | r3 should_fix | "previous session" in the base-class text | `test_signal_model.py` |
| r3 S7 | r3 should_fix | disagreement count over 30 sessions as a `check` metric, fail above five | `test_prices_overlap.py` |
| r3 S8 | r3 should_fix | ERA5 bound `date + 5 d` warn until two weeks of 03:05 lags; interior null lands flagged | `test_validate_before_land.py`; `test_known_at.py` |
| r3 S9 | r3 should_fix | first-seen close kept; revisions counted | `test_prices_overlap.py` (keep the latest close) |
| r3 S10 | r3 should_fix | restart case; backoff per ticker and per source | `test_index_prices_feed.py` (ignore the state file; share one backoff) |
| r3 S11 | r3 should_fix | integration run is the release gate, in the commands | none: process |
| simplify r3 | r3 | `lead-boundary` over hourly envelopes replaces `measure-lead-fill`; AUTO CDC for first sightings; one fill check | as R3-1, r3 S1, r3 S2 |
| owner r4 | decisions.md | SPY and XLK from Stooq's daily CSV, Yahoo fallback; probed: both calls got a proof-of-work page, so coverage, columns, adjustment and missing-day behaviour are unmeasured and stated as assumptions; README credits Stooq | `test_validate_before_land.py` (accept the HTML page); `test_price_payloads.py` |
| owner | decisions.md | 7-day outlook; catalog once; personal non-commercial; Alpha Vantage CDW hourly; SPY and XLK daily (Stooq, Yahoo); normals 1991 to 2020; service principal tried; agent on the Agent SDK, contract unchanged | as R2-1 |
