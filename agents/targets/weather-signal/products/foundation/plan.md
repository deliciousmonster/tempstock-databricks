---
slug: foundation
target: weather-signal
task: design
track: products
round: 2
written: 2026-11-17
revised: 2026-11-17, after review-design.md, framing.md and repro-round1.md
status: design, no code
repository: ~/Developer/databricks/weather-signal (not created yet)
python: "3.12 (Databricks Connect 17.x, serverless environment)"
inputs:
  - targets/weather-signal/PLAN.md
  - targets/weather-signal/INTAKE.md
  - knowledge/workspace-weather-signal.md
  - state/decisions.md (through the Alpha Vantage and Agent SDK entries)
  - evidence/2026-11-17/alphavantage-probe.md
  - products/foundation/review-design.md, framing.md, repro-round1.md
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
  - {name: tests/unit/test_landing_key.py, ci: [linux]}
  - {name: tests/unit/test_validate_before_land.py, ci: [linux]}
  - {name: tests/unit/test_secrets_redaction.py, ci: [linux]}
  - {name: tests/unit/test_price_bars.py, ci: [linux]}
  - {name: tests/unit/test_lead_fill.py, ci: [linux]}
  - {name: tests/unit/test_known_at.py, ci: [linux]}
  - {name: tests/unit/test_no_lookahead.py, ci: [linux]}
  - {name: tests/unit/test_as_of_grid.py, ci: [linux]}
  - {name: tests/unit/test_index.py, ci: [linux]}
  - {name: tests/unit/test_features_parity.py, ci: [linux]}
  - {name: tests/unit/test_signal_model.py, ci: [linux]}
  - {name: tests/unit/test_analysis_stats.py, ci: [linux]}
  - {name: tests/unit/test_backtest.py, ci: [linux]}
  - {name: tests/unit/test_metros_seed.py, ci: [linux]}
  - {name: tests/unit/test_setup_ddl.py, ci: [linux]}
  - {name: tests/unit/test_bundle_schema.py, ci: [linux]}
  - {name: tests/contract/test_open_meteo_payloads.py, ci: [linux]}
  - {name: tests/contract/test_price_payloads.py, ci: [linux]}
  - {name: tests/spark/test_bronze_envelope.py, ci: [linux]}
  - {name: tests/spark/test_silver_known_at_bounds.py, ci: [linux]}
  - {name: tests/spark/test_price_first_seen.py, ci: [linux]}
  - {name: tests/spark/test_silver_transforms.py, ci: [linux]}
  - {name: tests/spark/test_gold_views.py, ci: [linux]}
  - {name: tests/integration/test_bundle_validate.py, ci: [macos-local]}
  - {name: tests/integration/test_volume_landing.py, ci: [macos-local]}
  - {name: tests/integration/test_pipeline_dev.py, ci: [macos-local]}
  - {name: tests/integration/test_setup_rerun.py, ci: [macos-local]}
  - {name: tests/integration/test_signal_table.py, ci: [macos-local]}
  - {name: tests/integration/test_recommendations_table.py, ci: [macos-local]}
  - {name: tests/integration/test_agent_contract.py, ci: [macos-local]}
---

# weather-signal foundation: stages 3 and 4, and the contract stage 5 builds on

This slice lands weather and prices in Unity Catalog, refines them through one declarative pipeline,
settles in a notebook whether CDW's returns move with US temperature, registers a deterministic
signal model, scores it hourly into an append-only table, and fixes the functions the local agent
reads and the one table it writes. It runs on Databricks Free Edition at $0 beyond the owner's Claude
plan, as a personal, non-commercial demo (owner, 2026-11-17).

Round 2. The Item map at the end ties each review item to its change and its test.

## The invariants

**I1. No value enters a decision at `as_of = T` unless it was knowable at `T`.** Every silver row
carries `known_at`, the earliest UTC instant at which that value existed outside Open-Meteo, Alpha
Vantage or Yahoo. `known_at` is computed in one place per source (`weather_signal.asof.known_at_*`),
checked in silver against an independent bound recomputed from the source's own timestamps, and every
read that feeds a signal, a backtest or the agent goes through `weather_signal.asof.visible(df,
as_of)`, which keeps `known_at <= as_of` and the latest row per key.

**I2. Each recommendation's `signal_action` is the scored signal's action, its `action` is that or
`hold`, and a written row is never changed.** Each part has its own mechanism, and none is claimed for
another:

| Part | Mechanism | What it does not stop |
|---|---|---|
| `signal_action` equals `gold.signal.action` | the agent's write is a `MERGE` whose source is `SELECT ... FROM gold.signal`; the agent passes no action | a hand-written `INSERT` by an admin identity; the audit view below reports one |
| `action in (signal_action, 'hold')` | Delta CHECK `never_flip` | nothing within the table; it cannot see `gold.signal` |
| a row is never updated or deleted | `delta.appendOnly = true` (repro: `UPDATE` and `DELETE` fail with `DELTA_CANNOT_MODIFY_APPEND_ONLY`; insert-only `MERGE` accepted) | a table drop by an owner |
| one row per `(as_of, target_date)` | insert-only `MERGE`; repro: six concurrent `MERGE`s gave one row and five `DELTA_CONCURRENT_APPEND` failures | not claimed beyond that run; no lock is added |
| after the fact | view `gold.v_recommendation_audit`: rows with no matching signal or a `signal_action` that differs from it | it detects, it does not prevent |

## What was measured for this design (2026-11-17)

Round 1, from this Mac, 17:00 to 17:40 UTC; outputs in `products/foundation/scratch/`.

| Check | Result |
|---|---|
| CLI identity, `databricks current-user me` | member of `admins`, `users` |
| Metastore, `metastores current` / `summary` | `metastore_aws_us_east_2`, default catalog `workspace`, no metastore storage root |
| Catalogs | `workspace` (managed, default storage), `system`, `samples` |
| `grants get-effective metastore` | workspace admins hold `CREATE_CATALOG` |
| Jobs, pipelines, apps, registered models, secret scopes | none |
| Serving endpoints | 11 open-weight, no Claude |
| `system.billing.usage` | exists; `SELECT` granted to account admins only; readability by this user unknown |
| `databricks bundle schema` (v1.26.0, local) | `schemas`, `volumes`, `catalogs`, `registered_models`, `secret_scopes`, `pipelines` (`serverless`, `event_log`, `run_as`), `jobs` (`health`, `timeout_seconds`, `run_as`, `permissions`) |
| Previous Runs API coverage, NYC, `gfs_seamless`, 2021-03 to 2026-11 | day1 from 2021-03-24T00:00, day7 from 2021-03-30T00:00; one gap 2023-12-30 to 2024-01-19 (day1) / 2024-01-25 (day7) |
| Weighted cost, `X-RateLimit-Cost` | 15.64, 36.5, 50.0 on three calls; fits `locations x max(1, days/14 x vars/10)`; the window is 60 s (`X-RateLimit-Window: 60`) |
| `api.open-meteo.com` | TLS handshake timeout three times, 17:30 to 17:33 UTC, while `previous-runs-api.open-meteo.com` answered |
| Census | Vintage 2025 CBSA estimates and 2024 Places Gazetteer; sha256 of the CSV `bf6fad83…1301852` |

Round 2, 17:55 to 18:05 UTC:

| Check | Result |
|---|---|
| Live Previous Runs call, 50 points, `temperature_2m` and `previous_day1..7`, `forecast_days=8`, `past_days=1` | 200 in 1.88 s, cost 50.0, 644,789 bytes, **77,340 gzipped (8.3x)**, 216 hours a point |
| Same call, future hours | **every `previous_dayN` column is non-null for every future hour**. Where the lead-`N` run has not happened yet, the value equals the latest run's (NYC 2026-11-24T12:00: all eight columns 5.1; 11-23T12:00: seven columns 13.5, `previous_day7` 8.9). `scratch/live-prevruns-nyc.json` |
| `databricks secrets put-secret --help` | value accepted from standard input, so a key never needs argv |
| `databricks secrets list-scopes` | answers, empty list |

From the reviewers' runs (`repro-round1.md`, `review-design.md`): ERA5 for NYC was non-null through
2026-11-11 and null from 11-12 at 17:46 UTC on 11-17, so the lag is at least six days in that sample;
Yahoo returned 429 with a browser User-Agent four times over four minutes; `bundle validate` with no
credentials fails at `default auth`; `sha2` over a re-serialized parsed body matched no row; a second
`ADD CONSTRAINT` fails with `DELTA_CONSTRAINT_ALREADY_EXISTS`. Alpha Vantage's free key returns only
`TIME_SERIES_DAILY` compact, the last 100 sessions, and refuses a second call within a second; at
18:00 UTC on 2026-11-17, market open, `GLOBAL_QUOTE` gave latest trading day 2026-11-16, so the free
data is the prior close, published some time before then (one sample;
`evidence/2026-11-17/alphavantage-probe.md`).

Read from documentation, not measured: ERA5 "daily with 5 days delay"; Free Edition's limits, where
the quota breach shuts compute "for the rest of the day, or possibly the rest of the month"; Alpha
Vantage's published 25 requests a day.

## Unity Catalog layout

Stage 3 first runs `CREATE CATALOG IF NOT EXISTS weather_signal` once, by hand, as the owner decided.
On success the bundle's `catalog` variable is `weather_signal` and a `resources.catalogs` entry is
added; on any error, including an unknown answer, the catalog is `workspace` and the error is recorded.
The rest of this plan writes `<cat>` for whichever won. Nothing else depends on the outcome.

Targets use the bundle's own modes rather than hand-rolled equivalents:

| Target | Mode | Schemas | Schedules |
|---|---|---|---|
| `dev` | `mode: development` (prefixes names, pauses schedules) | `dev_bronze`, `dev_silver`, `dev_gold` | paused |
| `prod` | `mode: production`, `run_as` and `permissions` explicit | `bronze`, `silver`, `gold` | live |

`run_as` is the owner's user today. A workspace service principal answers `service-principals list`
(empty), so one is untried, not ruled out; question 2 asks to try it. `grants` are declared on each
schema, volume and the registered model: the owner `ALL PRIVILEGES`; the agent's identity `USE
SCHEMA` and `SELECT` on `gold`, `EXECUTE` on the functions, `MODIFY` on `gold.recommendations` only.
Until a service principal exists the agent's identity is the owner's, and the grants say what it
would need; the plan does not claim least privilege today.

Objects:

- Volume `bronze.raw`: every validated raw response as one gzipped envelope; never rewritten or
  deleted by code.
- Volume `bronze.seed`: `metros.csv` and `sessions.csv` (the NYSE calendar, generated by the
  repository from `exchange_calendars`).
- Pipeline-owned tables in `bronze`, `silver`, `gold` (below).
- Job-owned tables, created by the `setup` job: `gold.signal` and `gold.recommendations`, both
  append-only.
- Registered model `gold.cdw_signal`, alias `champion`.
- SQL table functions `gold.fn_agent_inputs`, `gold.fn_forecast_index`, `gold.fn_prices`, and the
  view `gold.v_recommendation_audit`.
- Secret scope `weather-signal`, key `alphavantage-api-key`.

No table is partitioned. Tables with a time key use explicit liquid clustering keys (`CLUSTER BY
AUTO` needs predictive optimization, unknown on Free Edition).

## The fifty metros and their weights

Unchanged from round 1. The 50 largest Metropolitan Statistical Areas by the Census Bureau's Vintage
2025 estimate (`POPESTIMATE2025`, LSAD "Metropolitan Statistical Area"), each at the internal point of
its first principal city from the 2024 Places Gazetteer, weighted by share of the fifty's 188,642,133.
Rank 50 Hartford (1,171,426); rank 51 Buffalo (1,155,653) out. Built by `scratch/build_metros.py` into
`scratch/metros_top50.csv`; both move into the repository as `seed/build_metros.py` and
`seed/metros.csv`. Fixed weights for the whole history, so the index moves only with weather.

## Ingestion

All weather is UTC calendar days with pinned models. Prices are daily only; hourly prices are dropped
(owner, 2026-11-17).

| Feed | Endpoint | Parameters | Writer | Cadence |
|---|---|---|---|---|
| ERA5 observed | `archive-api…/v1/archive` | `models=era5`, `daily=temperature_2m_mean,max,min` | backfill: Mac; steady: job and Mac | backfill 1991-01-01 on; steady: last 14 days, once a day |
| Forecasts at lead | `previous-runs-api…/v1/forecast` | `models=gfs_seamless`, `hourly=temperature_2m,temperature_2m_previous_day1..7` | backfill: Mac; steady: job and Mac | backfill 2021-03-24 on; steady: `forecast_days=8`, `past_days=1`, every hour |
| Prices, history | Yahoo `v8/finance/chart/{T}` | `interval=1d`, `period1=<first trade>`, `period2=<now>` | Mac, once | CDW, SPY, XLK |
| Prices, steady | Alpha Vantage `TIME_SERIES_DAILY`, `outputsize=compact` | key from the secret scope (job) or `~/.config/alphavantage/API_KEY` (Mac) | job and Mac | one call an hour, 24 a day, below |

The live weather feed is the Previous Runs API, not the forecast API. The model is fitted on
forecasts made at least `k+1` days ahead (I1 below), so live features must be the same lead from the
same model; the forecast API's freshest run would be a different, more accurate distribution. It also
removes the host that timed out. The fresh lead-0 column is stored for the UI and rationale and is
never a model feature.

**Lead fill (measured).** For a future hour whose lead-`N` run has not happened, the API returns the
latest run's value under `previous_dayN`. The parser keeps a `previous_dayN` value only when
`valid_time - 24N h + 6 h <= fetched_at`, and drops the rest before landing them in silver. Without
that, a lead-7 value would sit in the lead-1 slot until a later fetch replaced it.

### The price adapter

`weather_signal.ingest.prices.PriceSource` keeps one method, `fetch(ticker, start, end) ->
RawResponse`, with two implementations: `AlphaVantageDaily` (steady) and `YahooChartDaily` (history,
once). Parsing lives in `weather_signal.ingest.price_bars`, which takes the decoded body as an argument
and returns `(ticker, trade_date, open, high, low, close, volume)`. Downstream reads no source field.

- Returns use the unadjusted `close` from both sources, the same definition in the backtest and live,
  because Alpha Vantage's free daily series has no adjusted close. Dividends drop the price on
  ex-dates; the effect is the same for the signal and for buy-and-hold, and the analysis says so. A
  split shows as a daily move past 40%, which fails the pipeline rather than entering a return.
- A daily bar for session `s` is complete when `fetched_at >= close(s) + 15 min`, from the NYSE
  calendar in `sessions.csv` (half days included). Bars that fail this are not parsed into silver.
- A bar's `known_at` is the first `fetched_at` of any Alpha Vantage envelope that contained it,
  computed by the materialized view `silver.price_first_seen`. Each hourly response repeats the last
  100 sessions, so a bar is picked up within the hour its ticker is next polled after Alpha Vantage
  publishes it. The Yahoo history has no first-seen time; its bars get `known_at = close(s) + 24 h`,
  conservative against the one sample (the 11-16 close was not yet the latest at the 11-17 open and
  was by 18:00), until stage 3 replaces the constant with the largest first-seen lag measured over
  the first two weeks of the hourly feed.
- Overlap: the Yahoo history ends at the backfill date and Alpha Vantage's 100 sessions overlap it;
  silver keeps one row per `(ticker, trade_date)`, Alpha Vantage preferred, and an expectation warns
  when the two closes differ by more than 0.5%.

**Alpha Vantage key.** In the job, `dbutils.secrets.get("weather-signal", "alphavantage-api-key")`;
on the Mac, read from the file at the point of use. The operator creates the secret with
`databricks secrets put-secret weather-signal alphavantage-api-key < ~/.config/alphavantage/API_KEY`
(stdin, per the CLI's help); the value is stripped of the trailing newline when read. The `apikey`
parameter is removed from the envelope's `request`, the HTTP client logs no URL, and an exception's
message is rebuilt without the URL before it is logged.

**Alpha Vantage budget: one call an hour, a ledger per UTC day.** The owner set the cadence: 24
calls a day, one each hour, and the 25th left for one retry. One call carries one ticker, so the
hour picks it: `hour mod 3` gives CDW, SPY, XLK in turn, each polled eight times a day (question 4).
The job and the Mac share the key and cannot share memory, so the ledger lives in the volume and is
claimed with the same create-if-absent upload as the envelopes:

    /Volumes/<cat>/bronze/ledger/alphavantage/{yyyy-mm-dd}/{slot}.json     slot in 01..25

- Before calling, a writer uploads its slot file with `overwrite=False`. The hourly slot is
  `hour + 1` (01 to 24), so the job and the Mac's fallback for the same hour claim the same slot and
  only one of them calls. Slot 25 is the spare, claimed by the first writer that needs a retry that
  day.
- Claimed: call. AlreadyExists: do not call. Unknown (timeout, 5xx, permission): do not call, since
  an unconfirmed claim would let a 26th call through.
- No slot 26 exists, so `weather_signal.ingest.ledger.claim` refuses a 26th call by construction,
  and the ledger refuses any slot outside 01 to 25 before it touches the network.
- Slot files hold `claimed_by`, `claimed_at` and the ticker; code never deletes them.

A 200 whose body lacks `Time Series (Daily)` (Alpha Vantage's rate-limit notes come back as 200)
fails validation and lands nothing; the hour's slot is spent, and only the spare can retry it.

**Yahoo, once.** Three requests from the Mac. A 429 backs off across runs through a state file:
10 minutes, then 20, 40, up to 2 hours, at most eight attempts; then the backfill stops and reports.
The 429s measured on 2026-11-17 lasted at least four minutes, so in-call retries are not used for
Yahoo.

### Landing, validation and idempotency

Each response is validated before it lands, then written as one gzipped envelope: `source`,
`request` (no credentials), `slot`, `host`, `fetched_at`, `http_status`, `ratelimit_cost`,
`body_sha256` over the exact response bytes, and `body_text`, the response as received, decoded as
UTF-8. The body is kept as text so the hash can be checked in bronze; parsing happens there.

Validation, per source, in `weather_signal.ingest.validate` (pure, takes the body): parseable JSON;
for Open-Meteo, 50 locations, the expected hour or day count, no nulls outside the known gap and the
lead fill; for prices, the expected ticker and `Time Series (Daily)` with at least 90 sessions, the newest no older than two sessions before the fetch. A failed check
lands nothing and records the reason in the run log, so the next attempt can still fill the slot.

The path:

    /Volumes/<cat>/bronze/raw/{source}/{yyyy}/{mm}/{dd}/{HH}/{key}.json.gz

`slot` is the `as_of` hour for hourly feeds (Alpha Vantage included), the day for ERA5, and
the span for a backfill chunk; `{yyyy}/{mm}/{dd}/{HH}` come from it. `key` is the sha256 of the
canonical JSON of `{source, endpoint, params without credentials, slot}`. Two different requests
never share a path, and the job and the Mac, asking the same thing for the same slot, always do.

Uploads use the Files API with `overwrite=False`. The docs say an existing path returns an error and
nothing about concurrent writers, so the claim that the upload is the compare-and-set is expected
until `test_volume_landing.py` runs. Because validation precedes landing, the first writer of a key
carries a valid body. There is no spool: an upload that fails is retried on the next attempt, which
fetches again.

### Backfill sizes, pacing and the ledger

From the measured formula:

| Backfill | Span | Weighted calls |
|---|---|---|
| ERA5 daily, 3 vars, 1991-01-01 on | ~13,100 days | ~14,000 |
| Previous Runs, 8 hourly vars, 2021-03-24 on | ~2,065 days | ~5,900 |

About 20,000 against the free tier's 600 a minute, 5,000 an hour, 10,000 a day and 300,000 a month.
The driver holds the Mac's IP to 400 a minute, 4,000 an hour and 7,000 a UTC day, leaving about
3,000 for the Mac's own fallback calls on the same IP. `X-RateLimit-Remaining` covers only the
60-second window, so the hour and day ceilings come from a ledger, `weather_signal.ingest.ledger`,
rebuilt at start from the envelopes' `fetched_at` and `ratelimit_cost` and from a local file that
also records failed and fallback calls. Expected wall time: three UTC days, not measured. Normals
from 2001 instead of 1991 would cut about 4,000 calls; question 3.

Steady state per day: 24 Previous Runs calls (cost 50 each), one ERA5 call (cost about 50), at most
24 Alpha Vantage calls plus the one spare.

### Retries

`weather_signal.ingest.http.fetch(request, policy)`: Open-Meteo gets 3 attempts with 2 s, 8 s and
30 s backoff and jitter, `Retry-After` honoured up to 120 s, 30 s connect and 60 s read timeouts, on
connect errors, timeouts, 429 and 5xx, never on another 4xx. Prices get one attempt per run; their
retries are the next hour's poll and the ledger's spare (Alpha Vantage) or the cross-run backoff (Yahoo).

### Storage

An hourly envelope is 77 KB gzipped (measured), about 0.7 GB a year; raw it would be 5.6 GB. Free
Edition does not publish a storage limit. Stage 3 measures the volume's size after a week and the
owner decides retention then; code deletes nothing.

## `as_of`

`as_of` is a fixed decision instant: **minute 30 of each UTC hour** for live, and **the session close
plus 15 minutes** for the backtest. `weather_signal.asof.grid` generates both and is the only source of
`as_of` values.

| Minute | Who | What |
|---|---|---|
| :05 | job `weather-signal-ingest` | fetch and land the hour's slot |
| :20 | Mac fallback | land the slot if it is missing |
| :30 | job `weather-signal-score` | pipeline `refresh`, then `score` at `as_of = HH:30`, then `check` |
| :40 | agent (Mac, products/agent) | reads `fn_agent_inputs(HH:30)`, writes recommendations |

Anything landed by :30 is visible to that hour's decision; anything landed after carries `known_at >
as_of` and waits for the next. The slot directory `{HH}` is the hour the fetch belongs to, which is
the `as_of` hour.

## The declarative pipeline

One serverless, triggered pipeline, `pipelines/weather_signal.py`, thin decorators over plain PySpark
functions in `weather_signal.transform`. The decorator API (`from pyspark import pipelines as dp`,
`@dp.table`, `@dp.expect*`, `dp.create_auto_cdc_flow`) matches the reference the framing review read;
it has not run here. Expectation counts come from the event log, published as
`gold.pipeline_events`. In a triggered update a failing flow does not stop parallel flows, so "keeps
the last good version" holds per table, not per update.

| Table | Kind | Key | Expectations (action) |
|---|---|---|---|
| `bronze.raw_envelopes` | streaming, Auto Loader, explicit schema (`body_text STRING`), gzip | path | `sha2(body_text, 256) = body_sha256` (drop); `http_status = 200` (drop); adds `body = parse_json(body_text)` as VARIANT |
| `silver.metros` | materialized view | `cbsa_code` | 50 rows, weights sum to 1 within 1e-5, points inside the continental box (fail) |
| `silver.sessions` | materialized view | `session_date` | from `sessions.csv` |
| `silver.weather_observed_daily` | streaming, AUTO CDC SCD1 by `fetched_at` | `(cbsa_code, date)` | bounds -60 to 60 C, `t_min <= t_mean <= t_max` (drop); `known_at` bound (fail) |
| `silver.era5_first_seen` | materialized view | `date` | first `fetched_at` with all 50 points non-null, from steady ERA5 envelopes |
| `silver.price_first_seen` | materialized view | `(ticker, trade_date)` | first `fetched_at` of an Alpha Vantage envelope holding the bar |
| `silver.forecast_hourly` | streaming, append | `(cbsa_code, valid_time, lead_days, fetched_at)` | bounds (drop); `known_at` bound (fail); lead-fill rows absent (fail) |
| `silver.forecast_daily` | materialized view | `(cbsa_code, target_date, lead_days)` | latest per key by `fetched_at`; 24 hours present (drop) |
| `silver.prices_daily` | streaming, AUTO CDC SCD1, sequence by source rank then `fetched_at` | `(ticker, trade_date)` | `close > 0`, high/low order (drop); `abs(return) < 0.4` (fail); `trade_date` in `silver.sessions` (fail); `known_at` bound (fail); AV vs Yahoo within 0.5% (warn) |
| `gold.temp_index_daily` | materialized view | `date` | `n_metros = 50` (drop) |
| `gold.normals` | materialized view | `day_of_year` | 366 rows (fail) |
| `gold.forecast_index` | materialized view | `(target_date, lead_days)` | `n_metros = 50` (drop) |

The `known_at` bound is the check I1 needs against a forged early value. Each silver table recomputes
a lower bound in SQL from the source's own timestamps, independently of the Python that set
`known_at`, and fails the update when `known_at` is earlier:

| Table | `known_at` set to | Bound (fail if `known_at` earlier) |
|---|---|---|
| ERA5, steady | `silver.era5_first_seen` for that day | `date + 6 days` (the measured minimum) |
| ERA5, backfill | `date + 7 days` | `date + 6 days` |
| forecast, lead `N >= 1` | `valid_time - 24N h + 6 h` | `valid_time - 24N h` |
| forecast, lead 0 | `fetched_at` | `fetched_at >= first valid hour of the body + 24 h` (with `past_days=1`), so a `fetched_at` moved back a day fails |
| prices, Alpha Vantage | `silver.price_first_seen` | `close(trade_date) + 15 min` from `silver.sessions` |
| prices, Yahoo history | `close + 24 h`, then the measured largest first-seen lag | `close(trade_date) + 15 min` |

ERA5's lag was six days in the one sample; the backfill constant is seven, a day's margin, and the
steady feed replaces the constant with the first time each day was seen. ERA5T values are revised for
about two months, so a backfilled (final) value is labelled with an earlier time than the final value
existed; that is small and stated, not fixed. The observed-anomaly analysis from 2013 uses normals
from 1991 to 2020, which overlap the window; benign for a correlation study and stated in the
notebook.

`forecast_hourly` is the streaming table and `forecast_daily` a materialized view, because the daily
mean is an aggregate. The `as_of` dimension is not in the pipeline at all: features and signals are
built for one `as_of` at a time by job code, so no materialized view spans an `as_of` grid and none
recomputes history each hour. Stage 3 reads `planning_information` in the event log to confirm the
gold views refresh incrementally.

## The jobs

`resources/jobs.yml`, serverless, `max_concurrent_runs: 1`, queueing off, `timeout_seconds` per task,
and a `health` rule on `RUN_DURATION_SECONDS` that notifies the owner when a run exceeds twice its
first week's median. Three tasks run at a time at most, inside Free Edition's five.

- **`weather-signal-ingest`**, Quartz `0 5 * * * ?` UTC: one Python task, no Spark session. Previous
  Runs and one Alpha Vantage call (ledger slot `hour + 1`) every hour; ERA5 at 03:05.
- **`weather-signal-score`**, `0 30 * * * ?`: `refresh` (pipeline task), `score` (Python task, writes
  `gold.signal` for `as_of = HH:30`, one row per target date for horizons 0 to 6), `check` (fails the
  run when `gold.signal` has no rows for the `as_of`).
- **`weather-signal-setup`**, run by hand: creates or reconciles `gold.signal`,
  `gold.recommendations`, the functions and the audit view (below).

A file arrival trigger on `bronze.raw` would start `refresh` whenever either writer lands, which is the
platform's answer to the job-versus-Mac timing. It is left out because the score must run at a fixed
`as_of` after both writers' windows, and its support on Free Edition is not stated.

### Staying inside the quota, and how it is measured

The quota has no published number. The jobs are light by construction: no Spark in `ingest`,
incremental pipeline updates over a few thousand new rows, one `as_of` scored per run, backfill off
the workspace, no warehouse and no serving endpoint in the hourly path. Measured in stage 3's first
24 hours of `prod`:

- task `execution_duration` from `databricks jobs list-runs --expand-tasks` and update durations from
  `pipelines list-updates`, both control-plane reads;
- DBUs per job and pipeline from `system.billing.usage` if this user can read it; the first query is
  the probe, and a permission error leaves durations as the measure;
- the `health` notification above.

If compute is shut down, the order is: the Mac takes over `ingest` (pause the job), then `score`
moves to every three hours. A shutdown can last the rest of the day or, per the limits page, the rest
of the month; the design holds either way, since it only lengthens the gap below.

**The gap rule.** When compute is down, the score job does not run, `gold.signal` has no row for that
`as_of`, and the agent cannot reach UC through Connect (it needs the same serverless compute). No
recommendation is written, and the UI shows the hour as a gap. The Mac's ingest keeps landing files
only if the Files API works during a shutdown, which the docs do not say; that is expected, and stage
3 records the first shutdown's behaviour. The agent's own log on the Mac is its record of a run that
could not write (products/agent).

## No lookahead, and how the backtest enforces it

`known_at` per source is the table above. `asof.usable_lead(as_of, target_date)` returns the smallest
`N` with `target_date 23:00 - 24N h + 6 h <= as_of`; at a daily close (20:15 or 21:15 UTC) that is
`N = k + 1` for target `t + k`. With the owner's 7-day outlook, horizons 0 to 6 are all backtestable.

Live and backtest share one function, `weather_signal.features.build(as_of, target_date, tables)`,
which reads only through `visible` and takes the forecast at `usable_lead`. Live calls it with
`as_of = HH:30`; the backtest calls it on the daily-close grid. A test asserts the two paths give the
same features for a shared `as_of`.

The backtest enforces I1 four ways, each a test:

- structurally: `walk_forward_backtest` takes `features.build`, never a frame, and raises
  `LookaheadError` when any row it is handed has `known_at > as_of`;
- by canary: a planted feature equal to the next day's return, with its true `known_at`, is filtered
  out and leaves the result unchanged;
- by forgery: a price envelope in the `dev` fixture volume whose `fetched_at` precedes its last
  session's close fails the `prices_daily` `known_at` bound and the update;
- by shuffle: the result must beat the 95th percentile of 200 year-block shuffles of the temperature
  series to be reported as a finding.

Forecast-based backtests cover 2021-03-30 onward minus the 2023-12-30 to 2024-01-25 gap, excluded
and counted. Observed-anomaly analysis covers 2013-06-27 onward.

## The analysis notebook and the signal model

`notebooks/02_thesis.py` holds narrative and plots; `weather_signal.analysis` holds every number:
`log_returns`, `residualize(cdw, controls=[spy, xlk], window=252)` on prior data only,
`lagged_xcorr` with block-bootstrap bands, `granger(maxlag=5)` with Bonferroni, a heating/cooling
regime split, and `walk_forward_backtest(..., costs_bps=5, retrain="yearly")` against buy-and-hold on
price returns. Backtest outputs go to notebook-owned tables `gold.backtest_runs` and
`gold.backtest_daily`, separate from live signals.

```python
@dataclass(frozen=True)
class SignalInput:
    as_of: datetime            # from asof.grid
    target_date: date
    horizon_days: int          # 0..6
    features: Mapping[str, float]
    inputs_known_at: datetime  # max known_at of every input

@dataclass(frozen=True)
class Signal:
    action: Literal["buy", "sell", "hold"]
    score: float
    confidence: float          # 0..1
    reasons: tuple[str, ...]   # e.g. ("stale_forecast",)

class SignalModel(Protocol):
    model_name: str
    model_version: str
    def predict(self, x: SignalInput) -> Signal: ...
```

The base class gives `hold` with `stale_forecast` (newest forecast older than 7 h, one GFS cycle plus
the margin) or `stale_prices` (newest landed bar more than two sessions old; one session behind is the free feed's normal state). The
model is an MLflow pyfunc `<cat>.gold.cdw_signal`; the `score` task resolves `@champion` once per run
and writes the version it used on every row, so a promotion changes rows from that hour on and never
rewrites earlier ones. If nothing survives the analysis, `champion` is `AlwaysHold`.

`gold.signal`, append-only, written by `score` with an insert-only `MERGE` on `(as_of, target_date)`:
`as_of`, `target_date`, `horizon_days`, `action`, `score`, `confidence`, `reasons ARRAY<STRING>`,
`model_name`, `model_version`, `features STRING` (JSON), `inputs_max_known_at`, `scored_at`, with
CHECKs on `action` and `confidence`.

## The contract with the local agent

The agent runs on the Mac on the Claude Agent SDK (products/agent) and reaches UC through Databricks
Connect on serverless (15.1 s to a session, 0.9 s a query after, measured). It reads only:

| Function | Returns | For |
|---|---|---|
| `gold.fn_agent_inputs(as_of TIMESTAMP)` | per `target_date`: `horizon_days`, `signal_action`, `score`, `signal_confidence`, `reasons`, `model_name`, `model_version`, `forecast_anomaly_c`, `forecast_known_at`, `last_close`, `last_close_date`, `ret_5d`, `inputs_max_known_at` | the decision |
| `gold.fn_forecast_index(as_of TIMESTAMP)` | `target_date`, `lead_days`, `index_c`, `normal_c`, `anomaly_c`, `known_at` | the rationale |
| `gold.fn_prices(ticker STRING, days INT)` | daily bars | the rationale |

Rows for `as_of = HH:30` exist once the score job commits, usually a few minutes after :30; the agent
polls until :55 and otherwise records no decision for the hour. It passes no action. It writes:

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

Named parameter markers through `spark.sql(query, args=...)`. With no signal row the source is empty
and nothing is written, so a recommendation cannot exist without its signal.

`setup` creates the table idempotently and resumably. It runs `CREATE TABLE IF NOT EXISTS` with
`TBLPROPERTIES ('delta.appendOnly' = 'true')` and the columns of round 1 (minus `input_versions`,
replaced by the signal's own `features` and `model_version`), then reads `SHOW TBLPROPERTIES` and adds
only the CHECKs whose `delta.constraints.<name>` is missing (`action_valid`, `never_flip`,
`confidence_range`, `downgrade_named`), then reads them again and fails unless all four are present.
A rerun after a stop between statements completes the set. Inline CHECKs in the `CREATE TABLE` would
make it one statement; whether this workspace accepts them is untested, so the reconcile loop is the
design and the inline form is a stage 3 probe. The `score` task and the agent each read the four
constraint properties and `delta.appendOnly` at start and refuse to write if any is missing.

`gold.agent_runs` from round 1 is dropped; the agent design keeps its own run log.

## Failure semantics

"Unknown" is a timeout, a permission error or an answer that cannot be read; it never authorizes a
removal or a second write.

| # | Act | Yes | No | Unknown | Mechanism |
|---|---|---|---|---|---|
| F1 | Mac asks whether the slot's envelope exists (`files.get_metadata`) | skip | fetch, validate, upload with `overwrite=False` | same as no; AlreadyExists counts as done | deterministic key; the upload refuses an existing path (docs; measured on a scratch volume in repro) |
| F2 | Upload | done | AlreadyExists: the other writer landed the same request; done, nothing local to keep | nothing kept; the next attempt fetches again | no spool, no local state to reconcile |
| F3 | Validate before landing | land | land nothing, log the reason; the slot stays open for the next attempt | parse error counts as no | `ingest.validate`, pure |
| F4 | Open-Meteo fetch | 200: validate | non-429 4xx: no retry, log | 429, 5xx, timeout: retry by policy, then land nothing | `http.fetch` with a policy argument |
| F5a | Claim an Alpha Vantage ledger slot (upload `{slot}.json`, `overwrite=False`) | call | AlreadyExists: do not call | do not call | create-if-absent in the volume; slots 01 to 25 only, so a 26th call has nothing to claim |
| F5b | Alpha Vantage fetch, after a claim | 200 with `Time Series (Daily)`: land | 200 without it (rate note) or 4xx: land nothing; slot spent | timeout: land nothing; slot spent; only slot 25 may retry | ledger, F5a |
| F6 | Yahoo history fetch | land | 429: back off 10 min doubling to 2 h across runs, at most 8 attempts, then stop and report | same as 429 | state file on the Mac |
| F7 | Backfill budget (`Remaining` for the minute, ledger for hour and day) | send | sleep to the window's reset or the ledger's next free slot | header missing: formula cost and ledger | ledger rebuilt from envelopes plus a local file |
| F8 | Silver `known_at` bound | pass | update fails for that table; gold keeps its last version; `check` sees no signal | bound unevaluable (null source time): fail | expectation `fail` |
| F9 | Freshness at scoring | score | `hold` with `stale_*` | `hold` with `stale_unknown` | `SignalModel` base class |
| F10 | `score` and agent read the table's constraints and `appendOnly` at start | write | refuse, fail the run | refuse | `SHOW TBLPROPERTIES` |
| F11 | Agent reads `fn_agent_inputs(HH:30)` | decide | poll to :55, then no decision | Connect fails: no decision; agent log only | gap rule |
| F12 | Agent's `MERGE` | inserted | key exists: no-op, history unchanged | re-read by key: present with this `trace_id`, done; another `trace_id`, leave it and log; absent, retry once | insert-only `MERGE`; append-only table |
| F13 | CHECK rejects a row | n/a | n/a | the agent retries once with `downgrade = true`, reason `constraint_rejected`; a second rejection fails the run | Delta CHECK |
| F14 | Job overlap | n/a | next run skipped | n/a | `max_concurrent_runs: 1`, queue off |
| F15 | Quota shutdown, the rest of the day or of the month | n/a | jobs fail; Mac ingest continues if the Files API answers (expected, unmeasured); no signal, no recommendation; gap | as no | gap rule |
| F16 | Reprocessing | operator full refresh rebuilds silver and gold from envelopes | n/a | n/a | envelopes never deleted by code; `gold.signal` and `recommendations` are not pipeline tables and are not rebuilt |

Every wait is bounded: HTTP 30 s connect and 60 s read, three Open-Meteo attempts, `Retry-After`
capped at 120 s, Yahoo eight attempts, the agent's poll to :55, the Connect session 120 s to first
result. Nothing in the design deletes a file or a row.

## Alternatives considered

- **Do less: no pipeline.** Smaller and cheaper in quota, and it drops expectations, the event log and
  lineage, which are what the demo shows. The quota measurement decides cadence, not existence.
- **Lakeflow Connect.** No managed connector covers these sources.
- **PySpark custom data source over a UC HTTP connection.** The docs' governed path for calling a
  weather API from Spark. Not chosen because the Mac fallback and backfill need the same fetch code
  outside Databricks, and the connection's secret handling would duplicate the scope. Worth a stage 7
  note in the README.
- **File arrival trigger on the volume.** Discussed under the jobs; left out for the fixed `as_of`.
- **Bitemporal AUTO CDC instead of `known_at` and `visible`.** The CDC guide's business time and
  system time map to `target_date` and `known_at`, with `__START_AT`/`__END_AT` giving the gold views
  an as-of query (`__START_AT <= T AND (__END_AT > T OR __END_AT IS NULL)`) for free. Clause by
  clause: business time fits; system time would have to be `known_at`, not load time, because the
  backfill lands five years in one day; out-of-order arrival is supported by AUTO CDC but its cost on
  a 6.7 million row history is unmeasured; the backtest runs in pandas in the notebook and in unit
  tests, where no AUTO CDC exists, so `visible` would still be needed and the two would have to agree;
  the forecast table is append-only distinct observations per lead, not versions of one entity; and
  one search result marked bitemporal as Beta, unverified for Free Edition. Not adopted; revisit if
  the platform version is GA and the agent needs as-of reads in SQL beyond the three functions.
- **Scoring inside a materialized view.** Rejected: an alias change does not refresh a view, and a
  Python model UDF forces full recompute (framing F-e).
- **A new catalog.** Tried once in stage 3, per the owner.
- **Historical-forecast API.** Rejected: no lead time.
- **`best_match` models.** Rejected: the series changes model under the analysis.
- **CBSA centroids.** Rejected: large CBSAs' centroids fall where few people live.
- **Partitions.** Rejected for small files.
- **A spool on the Mac.** Dropped in round 2: deterministic keys make a refetch the retry.
- **A lock on the agent's writes.** Not added; the repro showed Delta rejecting concurrent duplicate
  inserts, and the append-only table and audit view cover what remains.

## What this does not do

- No agent, UI, API or MCP server; stage 5's agent is products/agent. This plan fixes what it reads
  and writes.
- No intraday prices.
- No dividend-adjusted returns.
- No least-privilege identity until question 2 is answered.
- No claim that the temperature relationship exists.
- No guarantee the Files API works during a quota shutdown.
- No defense against an admin writing to `gold.recommendations` by hand beyond the CHECKs, append-only
  and the audit view.

## Tests

GitHub Actions on `ubuntu-latest`, Python 3.12, `uv sync --locked`, with no workspace credentials:
`unit`, `contract`, `spark-local` run there. `integration` runs on the Mac against `dev` and is
recorded as "placed on the leg, not run in CI". `bundle validate` needs credentials (measured), so it
is `macos-local`; CI instead checks the bundle YAML against the committed output of `databricks
bundle schema`. Fails-on-base on an empty `main` is an ImportError and proves only that the module is
new; the mutation column is the evidence, and the control runs every mutation against the built
wheel and records which test went red.

| Test | Layer | Legs | Mechanism | Mutation that must fail it |
|---|---|---|---|---|
| `test_om_cost.py` | unit | linux | cost formula against the measured headers (15.64, 36.5, 50.0, 1.0) | drop the `max(1, …)` floor |
| `test_ledger.py` | unit | linux | Open-Meteo ledger rebuilt from envelopes and the local file, failed and fallback calls counted | ignore the local file |
| `test_av_ledger.py` | unit | linux | fake Files client: hour `h` claims slot `h+1`; AlreadyExists and unknown both mean no call; slot 25 once for a retry; a 26th claim raises before any network call; `hour mod 3` picks the ticker | allow slot 26; call on an unknown claim |
| `test_backfill_driver.py` | unit | linux | fake clock: driver sleeps at the minute, hour and day ceilings and resumes from existing keys | raise the day ceiling to 10,000; skip the ledger check |
| `test_http_retry.py` | unit | linux | fake transport: Open-Meteo retries 429/5xx/timeout three times, never 404, caps `Retry-After` | retry on 404 |
| `test_landing_key.py` | unit | linux | 50 distinct requests give 50 distinct paths; the same request and slot from two writers give one; three tickers in one hour give three | key by `h{HH}` alone (the round 1 key) |
| `test_validate_before_land.py` | unit | linux | a 200 with 49 locations, an Alpha Vantage rate note, and a body missing the session each land nothing | land on HTTP 200 without validation |
| `test_secrets_redaction.py` | unit | linux | envelope `request`, captured logs and a raised error contain no `apikey` value | log the full URL on error |
| `test_price_bars.py` | unit | linux | session-calendar completeness (half day included); both sources parse to the same row; `close` not adjusted | use `bar_start + 1 day > fetched_at` |
| `test_lead_fill.py` | unit | linux | recorded 2026-11-17 live payload: lead-fill values (equal to the latest run, lead not reached) are dropped | keep every non-null `previous_dayN` |
| `test_known_at.py` | unit | linux | ERA5 fixture from the measured sample (11-11 non-null, 11-12 null at 11-17 17:46): no rule marks a null day known; Alpha Vantage fixture (11-16 the latest bar at 11-17 18:00): no rule marks 11-17's close known that day; Yahoo constant 24 h | set the ERA5 constant to 5 days; set the Yahoo constant to 15 min |
| `test_price_first_seen.py` | spark-local | linux | three hourly envelopes, the bar first present in the second: `known_at` is the second's `fetched_at` | take the latest `fetched_at` |
| `test_no_lookahead.py` | unit | linux | `visible` excludes `known_at > as_of`; `usable_lead` is `k+1` at a close; `LookaheadError` on a forged row | `<` reversed; return `k` |
| `test_as_of_grid.py` | unit | linux | live grid is minute 30; backtest grid is close + 15 min from `sessions.csv`; a slot's `{HH}` equals its `as_of` hour | use the top of the hour |
| `test_index.py` | unit | linux | weighted mean, normals window, a 49-metro day absent | allow `n_metros < 50` |
| `test_features_parity.py` | unit | linux | live and backtest paths give identical features for a shared `as_of` | live path reads lead 0 |
| `test_signal_model.py` | unit | linux | stale inputs give `hold`; `AlwaysHold` never trades | remove the freshness rule |
| `test_analysis_stats.py` | unit | linux | planted relationship found; noise false positives at most 10% over 200 fixed seeds | drop Bonferroni |
| `test_backtest.py` | unit | linux | next-day-return canary filtered; shuffle percentile reported; costs applied | pass a frame instead of `features.build` |
| `test_metros_seed.py` | unit | linux | 50 rows, weights sum to 1, every city resolved, rank 50 Hartford | drop the Nashville map |
| `test_setup_ddl.py` | unit | linux | the reconcile plan adds only missing constraints and always sets `appendOnly` | add every constraint unconditionally |
| `test_bundle_schema.py` | unit | linux | bundle YAML validates against the committed schema; `prod` has `mode: production`, `run_as`, `permissions`, `grants`; `dev` has `mode: development` | remove `run_as` from `prod` |
| `test_open_meteo_payloads.py` | contract | linux | recorded archive, Previous Runs history and live payloads parse; a missing `hourly` key fails | accept a missing key |
| `test_price_payloads.py` | contract | linux | recorded Yahoo daily and an Alpha Vantage compact fixture (key-free, shape from the probe) parse to the same columns | read Yahoo `adjclose` |
| `test_bronze_envelope.py` | spark-local | linux | a recorded gzipped envelope read with the pipeline's reader options passes `sha2(body_text, 256) = body_sha256` and parses to VARIANT | store `body` as parsed JSON (the round 1 envelope) |
| `test_silver_known_at_bounds.py` | spark-local | linux | each bound selects a row whose `known_at` is forged 48 h early and passes the true one | compare `known_at <= fetched_at` only |
| `test_silver_transforms.py` | spark-local | linux | forecast daily mean over 24 hours; prices keep Alpha Vantage over Yahoo; split guard | prefer Yahoo |
| `test_gold_views.py` | spark-local | linux | index and forecast index drop partial days | drop the `n_metros` filter |
| `test_bundle_validate.py` | integration | macos-local | `bundle validate -t dev` and `-t prod` with the profile | unpause `dev` |
| `test_volume_landing.py` | integration | macos-local | 50 keys, two writers per key behind a barrier, run three times: one success per key, content unchanged; the same race on 25 ledger slots plus a 26th claim | `overwrite=True` |
| `test_pipeline_dev.py` | integration | macos-local | `dev` pipeline over fixture envelopes, including the forged price envelope: event-log counts match the planted bad rows and the forged envelope fails the update; AUTO CDC keeps one row per key | expectation `drop` for `fail` on the bound |
| `test_setup_rerun.py` | integration | macos-local | `setup` twice succeeds; `setup` stopped after `CREATE` leaves a table the `score` task refuses; a third run completes it | `ADD CONSTRAINT` without the existence check |
| `test_signal_table.py` | integration | macos-local | second `score` for an `as_of` is a no-op; `UPDATE` and `DELETE` fail; `model_version` set | drop `appendOnly` |
| `test_recommendations_table.py` | integration | macos-local | the agent `MERGE` copies `signal_action` from `gold.signal` (a disagreeing parameter is impossible: the statement takes none); no signal, no row; `UPDATE` and `DELETE` fail; a flip is rejected; the audit view is empty after the run and lists a hand-inserted disagreeing row | source `signal_action` from a parameter |
| `test_agent_contract.py` | integration | macos-local | through Connect, the three functions return the documented columns and types for a fixture `as_of` | rename a column |

`test_pipeline_dev.py` exercises AUTO CDC and the expectations, which no local test can; it runs
before every release on the Mac, and a release with it not run says so.

## Verification, as commands

    cd ~/Developer/databricks/weather-signal
    uv sync --locked --all-groups
    uv run ruff check . && uv run ruff format --check . && uv run mypy
    uv run pytest -q tests/unit tests/contract tests/spark
    DATABRICKS_CONFIG_PROFILE=weather-signal databricks bundle validate -t dev
    DATABRICKS_CONFIG_PROFILE=weather-signal databricks bundle deploy -t dev        # owner's word first
    DATABRICKS_CONFIG_PROFILE=weather-signal uv run pytest -q tests/integration
    uv run weather-signal backfill --plan            # prints chunks and weighted cost, sends nothing
    uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir . --base main

Stage 3 exits with the catalog attempt's outcome, row counts per table, expectation counts from
`gold.pipeline_events`, a second `refresh` adding zero rows, 24 hours of task durations, the
`planning_information` reading, and the volume's size. Stage 4 exits with the backtest table, the
shuffle percentile and the written finding, reproduced by a second agent.

## Design note for the product

Raw responses land once, validated, as received, and everything after is rebuilt from them. Each
value carries the moment it became knowable, checked against a bound computed from the source's own
timestamps, and one function decides what a decision may see. The forecasts the model uses, in the
backtest and live alike, are ones Open-Meteo published at least a day ahead of the target's last hour.
The signal is deterministic, versioned per row and append-only; the language model can only soften it
to hold, and the recommendation it writes takes the signal's action from the signal table, not from
the model.

## What PLAN.md has that this design corrects or could not verify

1. Backfill "a few dozen" calls: about 20,000 weighted, three days at the free tier.
2. Historical forecast archive for the backtest: no lead time; the Previous Runs API instead, from
   2021-03-24, with one gap.
3. A ten-day outlook: now seven days, all backtestable.
4. Catalog with grants: tried once; grants restored in the bundle.
5. The paid-trial cost table: Free Edition, $0, quota-bound.
6. Found since: the forecast host timed out; the Previous Runs API back-fills future lead slots with
   the latest run; Yahoo blocks for minutes with or without a browser User-Agent; ERA5 lands six or
   more days late.

## What this plan could not cite

No `context.md` and no parity items exist for this slug. Databricks APIs (Files API `overwrite`,
`pyspark.pipelines`, AUTO CDC, `parse_json`, Delta CHECK and `appendOnly`, UC SQL table functions,
named parameters through Connect, `event_log`, bundle modes) are from documentation, the bundle schema
and the reviewers' warehouse runs; the first `dev` deploy is their probe.

## Questions for the owner

1. None blocking stage 3 from round 1 remain; the 7-day outlook, the catalog attempt and the licence
   are decided.
2. May stage 3 try creating one workspace service principal for `prod`'s `run_as` and the agent's
   identity (Recommended), or stay on the owner's user?
3. Normals from 1991 to 2020 (Recommended, the WMO standard) or 2001 to 2020, which saves about 4,000
   calls and a day of backfill?
4. One Alpha Vantage call an hour covers one ticker. Rotate CDW, SPY and XLK by hour, eight polls each
   a day (Recommended, keeps the market and sector controls live), or poll CDW every hour and take
   SPY and XLK from the spare and a weekly Yahoo pull?

## Item map

| Id | Source | Change | Test (mutation) |
|---|---|---|---|
| M1 | review, reproduced | ERA5 backfill `known_at = D + 7 days`; steady feed uses `silver.era5_first_seen`; silver bound `>= D + 6 days` | `test_known_at.py` (constant set to 5 days); `test_silver_known_at_bounds.py` (bound removed) |
| M2 | review, reproduced | `as_of` defined: minute 30 live, close + 15 min backtest, from `asof.grid`; ingest :05, Mac :20, score :30, agent :40; no `as_of` grid inside the pipeline | `test_as_of_grid.py` (top of the hour); `test_features_parity.py` (live reads lead 0) |
| M3 | review, reproduced | per-table `known_at` lower bounds recomputed in SQL from source timestamps, action fail; forgery planted in an envelope | `test_silver_known_at_bounds.py` (compare to `fetched_at` only); `test_pipeline_dev.py` (bound as `drop`) |
| M4, signal_action leg | review, reproduced | agent `MERGE` sources `signal_action` and `action` from `gold.signal`, takes no action parameter; audit view | `test_recommendations_table.py` (source `signal_action` from a parameter) |
| M4, concurrency leg | review, not reproduced | no change, no lock; I2 cites the repro | none |
| M5 | review, reproduced | key = sha256 of request and slot for every feed, hour in the directory; validate before landing; body kept as text | `test_landing_key.py` (key by `h{HH}`); `test_validate_before_land.py` (land on 200); `test_volume_landing.py` (`overwrite=True`) |
| M6 | review, reproduced | `setup` reconciles: `CREATE ... IF NOT EXISTS` with `appendOnly`, adds only missing CHECKs, verifies all; writers refuse a table missing any | `test_setup_ddl.py` (add unconditionally); `test_setup_rerun.py` (no existence check) |
| M7 | review, reproduced | `bundle validate` is `macos-local`; CI validates YAML against the committed bundle schema | `test_bundle_schema.py` (remove `run_as`); `test_bundle_validate.py` (unpause `dev`) |
| M8 | review, reproduced | Yahoo used once for history, backed off across runs (10 min doubling to 2 h, 8 attempts); steady prices from Alpha Vantage hourly under the ledger; F5a, F5b, F6 | `test_http_retry.py` (Open-Meteo policy); `test_price_payloads.py` (Yahoo parse); backoff state covered in `test_backfill_driver.py` (fake clock, ignore state file) |
| framing 1 | framing, reproduced | `body_text` as received, `sha2(body_text, 256)`, `parse_json` to VARIANT, explicit schema | `test_bronze_envelope.py` (parsed `body`) |
| framing 2 | framing, reproduced | `delta.appendOnly` on `gold.recommendations` and `gold.signal`; I2 table states each mechanism | `test_recommendations_table.py`, `test_signal_table.py` (drop `appendOnly`) |
| framing 3 | framing change | `silver.forecast_hourly` streaming, `silver.forecast_daily` materialized view | `test_silver_transforms.py` (daily mean over fewer than 24 hours) |
| framing 4 | framing change | bitemporal AUTO CDC weighed clause by clause; not adopted, reasons given | none: a design statement |
| framing 5 | framing change | scoring moved to the `score` job task into append-only `gold.signal` with `model_version`; `planning_information` read in stage 3 | `test_signal_table.py` (drop `appendOnly`); `test_signal_model.py` |
| framing 6 | framing change, taken | `mode: development` / `production`, explicit `run_as`, `permissions`, `grants`; service-principal sentence corrected; question 2 | `test_bundle_schema.py` (remove `run_as`) |
| framing 7 | framing change, taken | same as M7 | as M7 |
| framing 8 | framing change, taken | job `health` duration rule and per-task `timeout_seconds` | `test_bundle_schema.py` (remove `health`) |
| framing 9 | framing change, taken | Files API compare-and-set and quota-time access marked expected; "or the rest of the month" in F15 | `test_volume_landing.py` measures the first |
| framing 10 | framing change, taken | file arrival trigger and PySpark custom data source in the alternatives | none: a design statement |
| SF1 | review should_fix | spool dropped; F2 terminal on AlreadyExists | `test_landing_key.py` (same request, two writers, one path) |
| SF2 | review should_fix | the gap rule; the agent writes nothing without Connect; its log is its record | `test_recommendations_table.py` (no signal, no row) |
| SF3 | review should_fix | Files API during a shutdown marked expected, recorded at the first shutdown | none until a shutdown occurs; stated |
| SF4 | review should_fix | live features from the Previous Runs API at `usable_lead`, same as the backtest; the feed refreshes hourly, so new out-of-sample days accrue; lead-fill values dropped (measured) | `test_features_parity.py` (live reads lead 0); `test_lead_fill.py` (keep every non-null) |
| SF5 | review should_fix | as framing 5 | as framing 5 |
| SF6 | review should_fix | daily completeness from the NYSE session calendar; hourly bars gone | `test_price_bars.py` (`bar_start + 1 day`) |
| SF7 | review should_fix | ledger for hour and day ceilings, counting failed and fallback calls; day ceiling lowered to 7,000 | `test_ledger.py` (ignore the local file); `test_backfill_driver.py` |
| SF8 | review should_fix | 300,000 a month added; commercial use settled by the owner | `test_om_cost.py` |
| SF9 | review should_fix | `test_known_at` uses the measured sample; analysis seeds fixed and bar at 10%; landing race with a barrier, 50 keys, three runs; driver fake-clock test; `test_pipeline_dev` named as the only AUTO CDC test; ImportError stated as no evidence | the tests named |
| SF10 | review should_fix | normals overlap and ERA5T revision stated | none: stated in the notebook |
| SF11 | review should_fix | measured 77 KB gzipped an hour, ~0.7 GB a year; retention decided after a week | none: measured in stage 3 |
| simplify | review | hourly prices dropped (owner); spool dropped; normals start is question 3; three functions kept because the agent's contract names them; `agent_runs` folded into the agent's log | as above |
| owner, AV hourly | Lead correction, probe | one Alpha Vantage call an hour (24 a day), per-UTC-day ledger in the volume with slots 01 to 25, slot 25 the spare, no slot 26; ticker by `hour mod 3`; `known_at` = first fetch that saw the bar; Yahoo history at close + 24 h until measured; `stale_prices` at two sessions | `test_av_ledger.py` (allow slot 26; call on unknown); `test_price_first_seen.py` (latest `fetched_at`); `test_known_at.py` (Yahoo 15 min) |
| owner | decisions.md | 7-day outlook; catalog tried once; personal non-commercial; Alpha Vantage steady with secret scope, Yahoo history once; agent on the Agent SDK, contract unchanged | `test_secrets_redaction.py` (log the URL); `test_price_payloads.py` |
