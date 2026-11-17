---
slug: foundation
target: weather-signal
task: design
track: products
written: 2026-11-17
status: design, no code
repository: ~/Developer/databricks/weather-signal (not created yet)
python: "3.12 (Databricks Connect 17.x, serverless environment)"
inputs:
  - targets/weather-signal/PLAN.md
  - targets/weather-signal/INTAKE.md
  - knowledge/workspace-weather-signal.md
  - state/decisions.md
  - Lead update 2026-11-17: workspace moved to Databricks Free Edition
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
  - {name: tests/unit/test_backfill_plan.py, ci: [linux]}
  - {name: tests/unit/test_http_retry.py, ci: [linux]}
  - {name: tests/unit/test_raw_envelope.py, ci: [linux]}
  - {name: tests/unit/test_landing.py, ci: [linux]}
  - {name: tests/unit/test_yahoo_bars.py, ci: [linux]}
  - {name: tests/unit/test_known_at.py, ci: [linux]}
  - {name: tests/unit/test_no_lookahead.py, ci: [linux]}
  - {name: tests/unit/test_index.py, ci: [linux]}
  - {name: tests/unit/test_signal_model.py, ci: [linux]}
  - {name: tests/unit/test_recommendation.py, ci: [linux]}
  - {name: tests/unit/test_analysis_stats.py, ci: [linux]}
  - {name: tests/unit/test_backtest.py, ci: [linux]}
  - {name: tests/unit/test_metros_seed.py, ci: [linux]}
  - {name: tests/contract/test_open_meteo_payloads.py, ci: [linux]}
  - {name: tests/contract/test_yahoo_payloads.py, ci: [linux]}
  - {name: tests/spark/test_silver_transforms.py, ci: [linux]}
  - {name: tests/spark/test_gold_transforms.py, ci: [linux]}
  - {name: tests/integration/test_bundle_validate.py, ci: [linux, macos-local]}
  - {name: tests/integration/test_volume_landing.py, ci: [macos-local]}
  - {name: tests/integration/test_pipeline_dev.py, ci: [macos-local]}
  - {name: tests/integration/test_recommendations_table.py, ci: [macos-local]}
  - {name: tests/integration/test_agent_contract.py, ci: [macos-local]}
---

# weather-signal foundation: stages 3 and 4, and the contract stage 5 builds on

This slice lands weather and prices in Unity Catalog, refines them through one declarative pipeline,
settles in a notebook whether CDW's returns move with US temperature, registers a deterministic
signal model, and fixes the tables and functions the local agent reads and the one table it writes.
It runs on Databricks Free Edition at $0 beyond the owner's Claude plan.

## The invariant

**No value enters a decision at `as_of = T` unless it was knowable at `T`.** Every silver and gold
row carries `known_at`, the earliest UTC instant at which that value existed outside Open-Meteo or
Yahoo, and every read that feeds a signal, a backtest or the agent filters `known_at <= as_of`
through one function, `weather_signal.asof.visible(df, as_of)`. The code breaks it in four places if
nothing stops it, and each gets its own mechanism below: Open-Meteo's lead-time forecasts, its
reanalysis publication lag, Yahoo's partial bars and live tick, and Yahoo's adjusted close.

A second invariant rides on the first: **the recommendation table is append-once per
`(as_of, target_date)`, and its action is either the signal model's action or `hold`.** Delta
enforces both, so a bad agent run can't write around them.

## What was measured for this design (2026-11-17)

All run from this Mac between 17:00 and 17:40 UTC; outputs in `products/foundation/scratch/`.

| Check | Command or call | Result |
|---|---|---|
| Who the CLI acts as | `databricks current-user me` (profile `weather-signal`) | member of `admins`, `users` |
| Metastore | `databricks metastores current`, `metastores summary` | `metastore_aws_us_east_2`, default catalog `workspace`, **no metastore storage root** |
| Catalogs | `databricks catalogs list` | `workspace` (managed, owner `_workspace_admins_…`, default storage `s3://dbstorage-prod-…`), `system`, `samples` |
| Create a catalog | `databricks grants get-effective metastore <id>` | workspace admins hold `CREATE_CATALOG`. Free Edition lists "custom workspace storage locations" as unsupported and the metastore has no root, so whether `CREATE CATALOG` succeeds on default storage is **unknown; not tried**, since creating was out of scope |
| Schemas in `workspace` | `databricks schemas list workspace` | `default`, `information_schema` |
| Existing jobs, pipelines, apps, registered models | `jobs list`, `pipelines list-pipelines`, `apps list`, `registered-models list` | none |
| Serving endpoints | `serving-endpoints list` | 11 open-weight (GPT-OSS 120b/20b, Qwen, Llama, Gemma, embeddings), no Claude |
| System tables | `schemas list system`, `tables list system billing`, `grants get-effective schema system.billing` | `system.billing.usage` exists; `SELECT` granted to "DB - RESERVED - account admins" only. Whether this user can read it is **unknown**; a query needs compute, so not run |
| Bundle resource types | `databricks bundle schema` (CLI v1.26.0, local, no workspace call) | `schemas`, `volumes`, `catalogs`, `registered_models`, `mcp_services`, `pipelines` (with `serverless`, `environment`, `event_log`, `catalog`, `schema`), `jobs` all present |
| Open-Meteo historical forecast | `historical-forecast-api…/v1/forecast`, NYC, 2021-01-01 and 2022-01-01 | 200, 48 hours each, no nulls. Docs: "each run's first few hours are stitched", so it carries **no lead time** |
| Open-Meteo previous runs | `previous-runs-api…/v1/forecast`, NYC, `temperature_2m_previous_day1,7`, 2021-03-01 to 2026-11-15, `models=gfs_seamless` and `best_match` | day1 from **2021-03-24T00:00**, day7 from **2021-03-30T00:00**; one gap, **2023-12-30 to 2024-01-19 (day1) / 2024-01-25 (day7)**; every other month 100% |
| Weighted cost | `X-RateLimit-Cost` header on three calls | 2 locations x 1 year x 3 daily vars (archive): **15.64**. 2 locations x 1 year x 7 hourly vars (previous runs): **36.5**. 50 locations x 18 days x 1 var (forecast): **50.0**. All fit `cost = locations x max(1, days/14 x vars/10)` |
| Forecast host | `api.open-meteo.com/v1/forecast`, 3 tries at 17:30 to 17:33 UTC | **TLS handshake timeout every time**, while `previous-runs-api.open-meteo.com` served the same 50-location, 16-day `gfs_seamless` forecast in 1.80 s, 432 rows a location, no nulls |
| Yahoo hourly | `v8/finance/chart/CDW?interval=1h&range=5d` | 200 with a browser User-Agent; **429 without one**. The last two rows are the in-progress bar (17:30) and a live tick (17:32:28, volume 0) |
| Census population | `cbsa-est2025-alldata.csv`, 2024 Places Gazetteer | downloaded; top 50 MSAs built (below), sha256 of the CSV `bf6fad83…1301852` |

Read from documentation, not measured: the archive's ERA5 publishes "daily with 5 days delay" and its
`best_match` "combines IFS HRES, ERA5 and ERA5-Land" (IFS from 2017); Free Edition's limits as the
Lead quoted them, re-read at `docs.databricks.com/aws/en/getting-started/free-edition-limitations`.

## Unity Catalog layout

The design uses **schemas under the existing `workspace` catalog**, not a new catalog. A new catalog
needs managed storage; this metastore has no root, Free Edition refuses custom storage locations, and
whether `CREATE CATALOG` falls back to default storage was not tried. Schemas under `workspace` are
known to work (the egress probe and Connect probe ran there). The catalog is a bundle variable, so a
later move to `weather_signal` is one variable and a `resources.catalogs` entry, if the owner wants it
and a probe shows it works.

| Bundle target | Catalog | Schemas | Schedule |
|---|---|---|---|
| `dev` (default) | `workspace` | `dev_bronze`, `dev_silver`, `dev_gold` | paused |
| `prod` | `workspace` | `bronze`, `silver`, `gold` | hourly |

Free Edition allows one active pipeline per type, so `dev`'s pipeline is triggered by hand only and
never runs while `prod`'s update is running; the integration test checks `prod`'s latest update state
first and skips with a reason if one is active.

Objects, all declared in the bundle (`resources.schemas`, `resources.volumes`,
`resources.registered_models`) except the two tables the pipeline does not own, which a `setup` job
task creates with `CREATE TABLE IF NOT EXISTS`:

- Volume `bronze.raw` (managed): every raw response, never rewritten, never deleted by code.
- Volume `bronze.seed`: `metros.csv`, the population seed, versioned in the repository.
- Pipeline-owned tables in `bronze`, `silver`, `gold` (below).
- `gold.recommendations` and `gold.agent_runs`: plain Delta tables, written by the agent only.
- Registered model `gold.cdw_signal`, alias `champion`.
- SQL table functions `gold.fn_agent_inputs`, `gold.fn_forecast_index`, `gold.fn_prices`.

No table is partitioned. The largest, `silver.forecast_daily`, reaches about 6.7 million rows (50
metros x ~2,060 days x 8 leads + 850 rows an hour live), far below the size where Hive-style
partitions pay; small partitions would cost file listings on every hourly update. Tables with a time
key use liquid clustering on it (`CLUSTER BY`), which the pipeline's `cluster_by` sets.

## The fifty metros and their weights

The 50 largest Metropolitan Statistical Areas by the Census Bureau's Vintage 2025 estimate
(`POPESTIMATE2025` in `cbsa-est2025-alldata.csv`, LSAD "Metropolitan Statistical Area"), each placed
at the internal point of its first principal city from the 2024 Places Gazetteer. The weight is the
MSA's share of the fifty's combined 188,642,133. Rank 50 is Hartford (1,171,426); rank 51, Buffalo
(1,155,653), is out. A principal city's point rather than the CBSA's centroid, because the centroid of
a large CBSA such as Riverside-San Bernardino falls in desert nobody lives in.

The seed is `scratch/metros_top50.csv` today, built by `scratch/build_metros.py`; it moves into the
repository as `seed/metros.csv` with the build script beside it, so a reviewer can regenerate it.
Two names needed an explicit map (Nashville-Davidson, Louisville/Jefferson County); the script's test
asserts all fifty resolve. The weights are fixed at Vintage 2025 for the whole history, which is a
choice: a time-varying weight would move the index for reasons unrelated to weather.

Top five: New York 0.1066, Los Angeles 0.0681, Chicago 0.0500, Dallas 0.0449, Houston 0.0419.

## Ingestion

### Sources and calls

All weather calls use `timezone=GMT` and UTC calendar days throughout, so a daily mean is one UTC
day. Every weather model is pinned, since an unpinned `best_match` changes model under the series.

| Feed | Endpoint | Parameters | Use |
|---|---|---|---|
| Observed daily | `archive-api.open-meteo.com/v1/archive` | `models=era5`, `daily=temperature_2m_mean,temperature_2m_max,temperature_2m_min`, 1991-01-01 onward | normals (1991 to 2020) and the observed index; ERA5 alone keeps the series homogeneous |
| Lead-time forecasts | `previous-runs-api.open-meteo.com/v1/forecast` | `models=gfs_seamless`, `hourly=temperature_2m,temperature_2m_previous_day1..7`, 2021-03-24 onward | the forecasts a backtest may use |
| Live forecast | `api.open-meteo.com/v1/forecast`, failover `previous-runs-api.open-meteo.com/v1/forecast` | `models=gfs_seamless`, `hourly=temperature_2m`, `forecast_days=16`, `past_days=2`, all 50 points in one call | the hourly snapshot; same model as the backtest, so live features come from the distribution the model was fitted on |
| Prices daily | `query1.finance.yahoo.com/v8/finance/chart/{T}` | `interval=1d`, `period1=<first trade>`, `period2=<now>`, `events=div,split` | CDW, SPY (market control), XLK (sector control) |
| Prices hourly | same | `interval=1h`, `range=5d`, `includePrePost=false` | intraday context for the agent only; not in the analysis |

The historical-forecast API is not used. It stitches each run's first hours into one series, which
is close to an analysis and carries no lead time; a backtest fed from it would use what was known at
valid time, not days before.

### The Yahoo adapter

`weather_signal.ingest.prices.PriceSource` is a protocol with one method,
`fetch(ticker, interval, start, end) -> RawResponse`; `YahooChart` is its only implementation and the
only module that knows Yahoo's shape. Parsing to bars lives in `weather_signal.ingest.yahoo_bars` and
takes the decoded JSON as an argument. It:

- drops the row whose timestamp is not on the interval grid (the live tick), and any bar whose
  `bar_start + interval > fetched_at` (the in-progress bar);
- keeps `close` and `adjclose` side by side; `adjclose` is used only for returns, never as a level,
  since it is rewritten after every later dividend;
- sends a browser User-Agent, because the measured call without one returned 429. That sits against
  Yahoo's terms, which the owner accepted with decision 2; the README says so.

A licensed feed replaces Yahoo by adding a second `PriceSource`; nothing downstream reads Yahoo
fields.

### Landing, idempotency and the Mac fallback

Each call becomes one **envelope** JSON file in `bronze.raw`: `source`, `request` (URL without any
credential, parameters), `host`, `fetched_at`, `http_status`, `ratelimit_cost`, `body_sha256` and the
decoded `body`. The path is a pure function of what was asked, never of when it ran:

    /Volumes/workspace/bronze/raw/{source}/{yyyy}/{mm}/{dd}/{key}.json

`key` is `h{HH}` for the hourly live feeds (the `as_of` hour, UTC) and a hash of the request for
backfill chunks. Uploads go through the Files API with `overwrite=False`, so **the upload is the
compare-and-set**: the first writer for a key wins, a second gets AlreadyExists and stops. That makes
every rerun idempotent and lets two writers race safely.

Two writers exist:

- **The hourly job** (primary), task `ingest`, a serverless Python task.
- **The Mac fallback** (`weather-signal ingest --if-missing`, launchd at minute 25), which uses the
  Files API from the laptop and needs no Databricks compute. It runs the same code with the same keys,
  so if the job already landed the hour it does nothing. Free Edition says outbound access is limited
  to trusted domains; the probe on 2026-11-17 reached all three hosts twice, but a later tightening
  would fail the job's `ingest` while the Mac still lands the files. The same path covers a day the
  quota has shut compute.

The Mac keeps a spool, `~/.local/state/weather-signal/spool/`, for an envelope it fetched but could
not confirm uploaded. A spooled file is deleted only after `files.get_metadata` returns the remote
path with a content length equal to the local one and a download's sha256 equal to `body_sha256`.

**Backfill runs only on the Mac.** It costs no Databricks quota, and it is paced against Open-Meteo's
limits, which the job would only waste.

### Backfill sizes and pacing

From the measured cost formula, `locations x max(1, days/14 x vars/10)`:

| Backfill | Span | Per location | 50 locations |
|---|---|---|---|
| ERA5 daily, 3 vars | 1991-01-01 to present minus 5 days, ~13,100 days | ~281 | **~14,000** |
| Previous runs, 8 hourly vars | 2021-03-24 to present, ~2,065 days | ~118 | **~5,900** |
| Yahoo daily, 3 tickers | each from its first trade | 1 request | 3 requests |

About 20,000 weighted calls, against 600 a minute, 5,000 an hour and 10,000 a day. The planner
(`weather_signal.ingest.backfill_plan`, pure, takes the span, metros and limits as arguments) chunks
by one location and one calendar year, and the driver holds itself to 400 a minute, 4,000 an hour and
8,000 a UTC day, reading `X-RateLimit-Remaining` after each call and sleeping to `X-RateLimit-Reset`
when the next chunk's computed cost would exceed it. Expected wall time: three UTC days, not measured.
The driver resumes from whatever envelopes already exist, so stopping it costs nothing.

Steady state: one live forecast an hour (cost 50, measured), one ERA5 day a day (50), three Yahoo
calls an hour in market hours. About 1,300 Open-Meteo calls a day, 13% of the free daily limit.

### Retries and rate limits

One HTTP helper, `weather_signal.ingest.http.fetch`, takes a policy as an argument: 3 attempts,
backoff 2 s, 8 s, 30 s with full jitter, `Retry-After` honoured up to 120 s, a 30 s connect and 60 s
read timeout. It retries connect errors, timeouts (the measured TLS handshake timeout among them), 429
and 5xx; it never retries any other 4xx. The live forecast tries `api.open-meteo.com` and then
`previous-runs-api.open-meteo.com` with identical parameters; the envelope records which host
answered. When every attempt fails, nothing is landed for that hour and the run records the failure;
no row is invented, and the hour shows up downstream as staleness.

## The declarative pipeline

One Lakeflow declarative pipeline, serverless, triggered (not continuous), declared in
`resources/pipeline.yml` with `catalog: workspace`, `schema: ${var.gold_schema}` and per-table schema
qualification. Its source is `pipelines/weather_signal.py`, a thin layer of decorators over plain
PySpark functions in `weather_signal.transform` that take and return DataFrames, so the logic runs
under local Spark in tests. The decorator module and expectation API are written to the docs' current
form (`from pyspark import pipelines as dp`, `@dp.table`, `@dp.expect*`, `dp.create_auto_cdc_flow`);
that is expected from documentation and confirmed by the first `dev` deploy, not yet run.

| Table | Kind | Key | Built from | Expectations (action) |
|---|---|---|---|---|
| `bronze.raw_envelopes` | streaming, Auto Loader over `bronze.raw` | file path | envelopes | `http_status = 200` (drop); `sha2(body) = body_sha256` (drop) |
| `silver.metros` | materialized view | `cbsa_code` | `bronze.seed/metros.csv` | 50 rows (fail); weights sum to 1 within 1e-5 (fail); lat and lon inside the continental box (fail) |
| `silver.weather_observed_daily` | streaming + auto CDC, SCD1 by `fetched_at` | `(cbsa_code, date)` | ERA5 envelopes | -60 <= t <= 60 C (drop); `t_min <= t_mean <= t_max` (drop); `known_at = date + 5 days` |
| `silver.forecast_daily` | streaming + auto CDC | `(cbsa_code, target_date, known_at, source)` | previous-runs and live envelopes, hourly values averaged per UTC day | 24 hours present (drop, counted); bounds (drop); `known_at <= fetched_at` (fail) |
| `silver.prices_daily` | streaming + auto CDC | `(ticker, trade_date)` | Yahoo daily | `close > 0` (drop); `low <= min(open,close)`, `high >= max(open,close)` (drop); `trade_date` present in SPY's dates (warn) |
| `silver.prices_hourly` | streaming + auto CDC | `(ticker, bar_start)` | Yahoo hourly | complete bars only (fail if a partial reaches silver) |
| `gold.temp_index_daily` | materialized view | `date` | observed x metros | `n_metros = 50` (drop, so a partial day is absent rather than biased) |
| `gold.normals` | materialized view | `day_of_year` | index 1991 to 2020, +-7 day window | 366 rows (fail) |
| `gold.forecast_index` | materialized view | `(known_at, target_date, source)` | forecast x metros, anomaly vs normals | `n_metros = 50` (drop) |
| `gold.features_daily` | materialized view | `(as_of, target_date)` | the above through `asof.visible` | `max_input_known_at <= as_of` (fail) |
| `gold.signal` | materialized view | `(as_of, target_date)` | features scored by `cdw_signal@champion` | `action in (buy, sell, hold)` (fail); `0 <= confidence <= 1` (fail) |

Expectation results are read from the pipeline's event log (`event_log` set in the bundle, so it is
a queryable table, `gold.pipeline_events`), which is what stage 3's exit counts.

## The hourly job

`resources/jobs.yml`, job `weather-signal-hourly`, serverless, Quartz `0 5 * * * ?` UTC in `prod`,
paused in `dev`, `max_concurrent_runs: 1`, queueing off so an overrun skips the next hour rather than
stacking. Three tasks in sequence, inside Free Edition's five concurrent tasks:

1. `ingest`: Python wheel task, no Spark session; live forecast, Yahoo hourly in market hours, Yahoo
   daily and ERA5 once a day after 22:00 UTC. Writes envelopes only.
2. `refresh`: `pipeline_task`, a triggered incremental update.
3. `score_check`: reads `gold.signal` for this `as_of` and fails the run if it is missing, so a quiet
   gap becomes a failed run with a notification.

A separate `setup` job, run once per target by the operator, creates `gold.recommendations`,
`gold.agent_runs` and the SQL functions. The agent is not in the job: it runs on the Mac at minute 40
(PLAN.md, "Where the agent runs").

### Staying inside the quota, and how it is measured

Free Edition publishes no number for its quota, only that exceeding it shuts compute for the rest of
the day. The job is kept light by construction: no Spark in `ingest`, incremental pipeline updates
over a few thousand new rows, backfill off-workspace, no warehouse in the hourly path, no serving
endpoint. Measurement, in stage 3's first 24 hours of `prod`:

- per task, `execution_duration` from `databricks jobs list-runs --job-id <id> --expand-tasks`, and
  per pipeline update, duration from `pipelines list-updates`; both are control-plane reads that need
  no compute;
- DBUs per `usage_metadata.job_id` and `pipeline_id` from `system.billing.usage`, if this user can
  read it, which is unknown today (`SELECT` is granted to account admins, and Free Edition has no
  account console). The first query is the probe; a permission error means durations are the
  measure;
- a quota shutdown shows as task failures with a compute-unavailable error; `score_check` and the
  Mac's ingest log both record them, and the agent writes `hold` with `stale` for those hours.

If a shutdown happens, the response is in order: move `ingest` to the Mac by pausing the job's
`ingest` task, then run `refresh` every three hours instead of every hour. Both are configuration.

## No lookahead, and how the backtest enforces it

`known_at` per source, each set in silver and never recomputed downstream:

| Value | `known_at` | Why |
|---|---|---|
| ERA5 observed day `D` | `D + 5 days, 00:00 UTC` | the archive's documented delay |
| Previous-runs value for hour `h` at `previous_dayN` | `h - 24N hours + 6 hours` | "predicted 24 hours before valid time" per Open-Meteo; GFS reaches the public a few hours after its nominal run, so 6 h is a margin, expected, not measured |
| Daily forecast mean for day `D` at lead `N` | latest hour's: `D 23:00 - 24N h + 6 h` | a day is known when its last hour is |
| Live forecast | `fetched_at` | it was in hand then |
| Daily close on `t` | session close (20:00 or 21:00 UTC by DST) + 15 min | after the close prints |
| Hourly bar | `bar_end` | complete bars only reach silver |

`asof.visible(df, as_of)` filters `known_at <= as_of` and keeps the latest per key; every feature
builder calls it. From the table, a backtest deciding at the close of day `t` for target `t + k` can
use `previous_day(k+1)` and no shorter lead, so **backtestable horizons are k = 0 to 6**. The live job
forecasts ten days; horizons 7 to 10 get a signal of `hold` with reason `horizon_not_backtested` until
the owner says otherwise (question 2).

The backtest enforces it three ways, each a test:

- **structurally**: `walk_forward_backtest` receives an as-of feature function, not a frame, and
  asserts `max(known_at) <= as_of` on every row it is handed, raising `LookaheadError`;
- **by canary**: a planted feature equal to the next day's return, with its true `known_at`, must be
  filtered out and leave the backtest's result unchanged, and the same feature with a forged early
  `known_at` must make the expectation in `gold.features_daily` fail the update;
- **by shuffle**: rerun on the temperature series shuffled by year; the real result must not beat the
  95th percentile of 200 shuffles to be reported as a finding.

Forecast-based backtests cover 2021-03-30 onward minus the 2023-12-30 to 2024-01-25 gap (about 1,370
trading days, expected); those days are excluded and counted, not filled. Observed-anomaly analysis
covers 2013-06-27 onward through the same filter.

## The analysis notebook and the signal model

`notebooks/02_thesis.py` is a Databricks notebook in source form whose cells call
`weather_signal.analysis`; the notebook holds narrative and plots, the module holds every number.

- `log_returns(prices)`; `residualize(cdw, controls=[spy, xlk], window=252)` by rolling OLS fitted on
  data before each day only;
- `lagged_xcorr(resid, anomaly, lags=range(-5, 6))` with block-bootstrap bands;
- `granger(resid, anomaly, maxlag=5)` (statsmodels), reported with its p-values and the number of
  tests run, Bonferroni-adjusted;
- a regime split, heating season (Nov to Mar) against cooling (Jun to Sep);
- `walk_forward_backtest(signal_fn, features_fn, costs_bps=5, start, end, retrain="yearly")` against
  buy and hold, reporting return, volatility, Sharpe, max drawdown, hit rate and turnover.

The model's interface, in `weather_signal.model`:

```python
@dataclass(frozen=True)
class SignalInput:
    as_of: datetime            # UTC, top of hour
    target_date: date
    horizon_days: int          # 0..10
    features: Mapping[str, float]
    inputs_known_at: datetime  # max known_at of every input

@dataclass(frozen=True)
class Signal:
    action: Literal["buy", "sell", "hold"]
    score: float               # signed, model units
    confidence: float          # 0..1
    reasons: tuple[str, ...]   # e.g. ("stale_forecast",), ("horizon_not_backtested",)

class SignalModel(Protocol):
    model_uri: str
    def predict(self, x: SignalInput) -> Signal: ...
```

Rules in the base class, not left to each model: inputs older than their freshness bound (forecast
3 h, prices one session) give `hold` with `stale_*`; an unbacktested horizon gives `hold`. It is
registered as an MLflow pyfunc `workspace.gold.cdw_signal`, alias `champion`. If nothing survives the
analysis, `champion` is `AlwaysHold`, whose test is the analysis' own null result, and the demo says
so.

## The contract with the local agent

The agent runs on the Mac, reaches Unity Catalog through Databricks Connect on serverless (15.1 s to a
session, 0.9 s a query after, measured 2026-11-17), and reads only these, through `spark.sql`:

| Object | Shape | For |
|---|---|---|
| `gold.fn_agent_inputs(as_of TIMESTAMP)` | one row per `target_date` for that hour: `horizon_days`, `signal_action`, `score`, `confidence`, `signal_reasons ARRAY<STRING>`, `model_uri`, `forecast_anomaly_c`, `forecast_known_at`, `last_close`, `last_close_date`, `ret_5d`, `inputs_max_known_at` | the decision |
| `gold.fn_forecast_index(as_of TIMESTAMP)` | `target_date`, `index_c`, `normal_c`, `anomaly_c`, `known_at` | the rationale |
| `gold.fn_prices(ticker STRING, days INT)` | daily bars | the rationale |

The same three functions are what a later managed MCP server exposes (`mcp_services` exists in the
bundle schema; whether Free Edition serves it is stage 7's probe). If `fn_agent_inputs` returns no
rows for the hour, the agent uses the latest `as_of` within two hours and says so in the rationale;
past that it writes `hold`, `confidence 0`, reason `signal_missing`.

It writes one table, by `MERGE ... WHEN NOT MATCHED THEN INSERT` on `(as_of, target_date)`:

```sql
CREATE TABLE IF NOT EXISTS workspace.gold.recommendations (
  as_of            TIMESTAMP NOT NULL,   -- UTC, top of hour
  target_date      DATE      NOT NULL,
  horizon_days     INT       NOT NULL,
  action           STRING    NOT NULL,
  signal_action    STRING    NOT NULL,
  confidence       DOUBLE    NOT NULL,
  rationale        STRING    NOT NULL,
  downgrade_reason STRING,               -- null unless action <> signal_action
  llm_model_id     STRING    NOT NULL,   -- e.g. databricks-gpt-oss-120b, later claude-haiku-5-5
  signal_model_uri STRING    NOT NULL,   -- models:/workspace.gold.cdw_signal/<version>
  trace_id         STRING    NOT NULL,   -- MLflow trace id
  input_versions   STRING    NOT NULL,   -- JSON: Delta version of each gold table read
  agent_version    STRING    NOT NULL,   -- git sha
  written_at       TIMESTAMP NOT NULL,
  CONSTRAINT pk PRIMARY KEY (as_of, target_date) RELY
) CLUSTER BY (as_of);
ALTER TABLE workspace.gold.recommendations ADD CONSTRAINT action_valid CHECK (action IN ('buy','sell','hold'));
ALTER TABLE workspace.gold.recommendations ADD CONSTRAINT never_flip CHECK (action = signal_action OR action = 'hold');
ALTER TABLE workspace.gold.recommendations ADD CONSTRAINT confidence_range CHECK (confidence BETWEEN 0 AND 1);
ALTER TABLE workspace.gold.recommendations ADD CONSTRAINT downgrade_named CHECK ((action = signal_action) = (downgrade_reason IS NULL));
```

The primary key is informational in Delta; the `MERGE` is what makes the key unique, and the CHECKs
are enforced on every write. `gold.agent_runs` holds one row per run (`run_id`, `as_of`, `started_at`,
`finished_at`, `outcome`, `error`), so a run that wrote nothing still leaves a mark. The UI and API
label every row "not investment advice"; the table does not repeat it on each row.

## Failure semantics

Each probe, read and destructive act, by outcome. "Unknown" is a timeout, a permission error or any
answer that cannot be read; it never authorizes a removal or a second write.

| # | Act | Yes | No | Unknown | Mechanism |
|---|---|---|---|---|---|
| F1 | Mac fallback asks whether the hour's envelope exists (`files.get_metadata`) | skip | fetch and upload with `overwrite=False` | fetch and upload with `overwrite=False`; AlreadyExists counts as done | the upload is the compare-and-set, so a wrong answer can't double-write |
| F2 | Upload of an envelope | done; spool entry eligible for F3 | AlreadyExists: the other writer won; drop the local copy only after F3 | keep in spool; retry next hour | Files API single PUT; first writer wins |
| F3 | Delete a spooled envelope (destructive) | remote length and sha256 equal the local file: delete | differ: keep both, log `spool_conflict` | keep | identity is the content hash, compared exactly; a missing remote is re-probed, never taken as absent on one answer |
| F4 | Source fetch (Open-Meteo, Yahoo) | 200: land the envelope | non-429 4xx: land nothing, record the status in the run log, no retry | 429, 5xx, timeout: retry per policy, then land nothing | one `fetch` helper with a policy argument; nothing is invented |
| F5 | Live forecast primary host | use it | fail over to `previous-runs-api` with identical parameters | same as no | host list in config; envelope records `host` |
| F6 | Backfill budget check (`X-RateLimit-Remaining` >= next cost) | send | sleep to `X-RateLimit-Reset` | header missing: assume the formula's cost and the self-imposed ceilings | pure planner plus header reader |
| F7 | Pipeline expectation with action fail | update succeeds | update fails, gold keeps the last good version | update state unreadable: `score_check` sees no signal for the hour and fails the run | Delta keeps prior versions; MVs publish atomically |
| F8 | Freshness of inputs at scoring | score | `hold` with `stale_forecast` or `stale_prices` | `hold` with `stale_unknown` | `SignalModel` base class |
| F9 | Agent reads `fn_agent_inputs` | decide | latest within 2 h, else `hold` / `signal_missing` | Connect session fails: write no row to UC, write a spool record and an `agent_runs` attempt when Connect returns | no recommendation without its signal |
| F10 | Agent's `MERGE` into `recommendations` | inserted | key exists: no-op, history unchanged | re-read by key: present with this `trace_id`, done; present with another, log `duplicate_attempt`, leave it; absent, retry once, then spool | append-once by `MERGE` insert-only; Delta commit is atomic |
| F11 | CHECK constraint rejects a row | n/a | n/a | rejected write: the agent retries once with `action = 'hold'` and `downgrade_reason = 'constraint_rejected'`; a second rejection fails the run | Delta CHECK constraints |
| F12 | Job overlap (an hour overruns) | n/a | next run skipped | n/a | `max_concurrent_runs: 1`, queueing off |
| F13 | Quota shutdown | n/a | job tasks fail; the Mac lands envelopes; the agent writes nothing to UC and spools; hours show as gaps | as no | Files API is control plane; no compute in the Mac's ingest |
| F14 | Reprocessing | full refresh of the pipeline, an operator command, rebuilds silver and gold from envelopes | n/a | n/a | envelopes are never deleted by code; no code path drops a table |

Cleanup removes only what it owns: the Mac deletes only spool files it wrote, by F3; nothing deletes
from the volume. Every wait is bounded: HTTP 30 s connect and 60 s read, three attempts, `Retry-After`
capped at 120 s, the agent's Connect session capped at 120 s to first result.

## Alternatives considered

- **Do less: no pipeline, plain Python tasks writing Delta.** Smaller, and it spends less quota. It
  drops expectations, the event log and the lineage graph, which are what the demo shows a client.
  Kept the pipeline; the measurement above decides whether it runs hourly or every three hours.
- **Reuse Databricks' own ingestion (Lakeflow Connect, an HTTP connector).** No managed connector
  covers Open-Meteo or Yahoo, and the Mac fallback needs the same code outside Databricks anyway.
- **A new catalog `weather_signal`.** Matches PLAN.md, unproven on this metastore (no root storage,
  Free Edition refuses custom locations). Deferred to a probe the owner can allow.
- **Historical-forecast API for the backtest.** Rejected: no lead time, so it would leak.
- **`best_match` instead of pinned models.** Rejected: it switches between IFS (from 2017) and ERA5
  inside the archive, and between regional models in previous runs, so the series changes under the
  analysis.
- **CBSA centroids from the CBSA Gazetteer.** Rejected for the reason under the metros.
- **Partitioning by date.** Rejected for small files; liquid clustering instead.
- **Ingest only from the Mac.** Cheapest in quota, and it would leave the hourly job with nothing to
  show. Kept as the fallback and the backfill path.

## What this does not do

- No agent, no UI, no API, no MCP server: stages 5 and 7. This plan fixes only what stage 5 reads and
  writes.
- No alerting beyond the job's failure notification to the owner's address.
- No signal for horizons 7 to 10 days beyond `hold` until question 2 is answered.
- No claim that the temperature relationship exists; stage 4 reports what the test shows.
- It does not make Yahoo's endpoint permitted by Yahoo's terms, or the use commercial-safe on Free
  Edition or Open-Meteo's free tier (question 1).
- Hourly prices do not enter the analysis or the model.

## Tests

Tests live in the product repository. CI is GitHub Actions on `ubuntu-latest`, Python 3.12, `uv sync
--locked`; it has no workspace credentials (Free Edition allows no account-level service principals),
so the integration layer runs on the Mac against the `dev` target, and the folder records it as
"placed on the leg, not run in CI". `bundle validate` needs no credentials beyond a host and runs in
both. Every test below fails on an empty `main` because its module does not exist; each also names
the mutation that must turn it red.

| Test | Layer | Legs | Mechanism | Mutation that must fail it |
|---|---|---|---|---|
| `test_om_cost.py` | unit | linux | cost formula against the three measured headers (15.64, 36.5, 50.0) | drop the `max(1, …)` floor |
| `test_backfill_plan.py` | unit | linux | chunks stay under 400/min, 4,000/h, 8,000/day; resume skips existing keys | raise a ceiling; ignore existing keys |
| `test_http_retry.py` | unit | linux | fake transport: retries 429/5xx/timeout three times, never 404, honours `Retry-After` cap, fails over host | retry on 404; drop failover |
| `test_raw_envelope.py` | unit | linux | path is a function of the request only; sha256 matches body; no credential in `request` | include `fetched_at` in the path |
| `test_landing.py` | unit | linux | fake Files client: AlreadyExists is success; unknown metadata still uploads with `overwrite=False`; spool deleted only on hash match (negative: mismatch keeps it) | set `overwrite=True`; delete spool on length match only |
| `test_yahoo_bars.py` | unit | linux | recorded 2026-11-17 hourly payload: live tick and in-progress bar dropped | keep bars with `bar_end > fetched_at` |
| `test_known_at.py` | unit | linux | each row of the known_at table, including DST close times | set ERA5 lag to 0; drop the 6 h margin |
| `test_no_lookahead.py` | unit | linux | `visible` excludes `known_at > as_of`; `usable_lead(t, t+k) == k+1`; `LookaheadError` on a forged row | `<` for `<=` in reverse; return `k` |
| `test_index.py` | unit | linux | weighted mean, normals window, a day with 49 metros is absent | allow `n_metros < 50` |
| `test_signal_model.py` | unit | linux | stale inputs give `hold`; horizon 7+ gives `hold`; `AlwaysHold` never trades | remove the freshness rule |
| `test_recommendation.py` | unit | linux | validator mirrors the CHECKs; a sell flipped to buy is rejected | allow `action != signal_action` |
| `test_analysis_stats.py` | unit | linux | planted relationship found; pure noise false-positive rate <= 7% over 200 seeds | drop Bonferroni |
| `test_backtest.py` | unit | linux | next-day-return canary filtered; shuffle test reported; costs applied | pass the frame instead of the as-of function |
| `test_metros_seed.py` | unit | linux | 50 rows, weights sum to 1, every principal city resolved, rank 50 Hartford | drop the Nashville map |
| `test_open_meteo_payloads.py` | contract | linux | recorded archive, previous-runs, 50-location forecast payloads parse; schema drift fails loudly | accept a missing `hourly` key |
| `test_yahoo_payloads.py` | contract | linux | recorded daily and hourly payloads; `adjclose` present; nulls handled | read `adjclose` as a level |
| `test_silver_transforms.py` | spark-local | linux | local PySpark: dedupe by key keeping latest `fetched_at`; expectation predicates select the bad rows | keep first instead of latest |
| `test_gold_transforms.py` | spark-local | linux | features never carry `max_input_known_at > as_of` | join without `visible` |
| `test_bundle_validate.py` | integration | linux, macos-local | `databricks bundle validate -t dev` and `-t prod`; prod schedule unpaused, dev paused | unpause dev |
| `test_volume_landing.py` | integration | macos-local | two concurrent uploads of one key to `dev_bronze.raw`: exactly one succeeds, content unchanged | `overwrite=True` |
| `test_pipeline_dev.py` | integration | macos-local | `dev` pipeline over fixture envelopes: event-log expectation counts match the planted bad rows; forged `known_at` fails the update | expectation action `drop` for `fail` |
| `test_recommendations_table.py` | integration | macos-local | real Delta: second `MERGE` for a key is a no-op; flip sell to buy rejected; confidence 1.5 rejected | drop `never_flip` |
| `test_agent_contract.py` | integration | macos-local | through Databricks Connect, the three functions return the documented columns and types for a fixture hour | rename a column |

The control: build the wheel, run the suite against the installed wheel rather than the source tree,
then remove each guarded rule from the wheel in turn (the mutation column) and record which test went
red, under `evidence/<date>/foundation/`.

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

Stage 3 exits with row counts per table, expectation counts from `gold.pipeline_events`, a second
`refresh` showing zero new rows (idempotency), and 24 hours of task durations. Stage 4 exits with the
backtest table, the shuffle percentile and the written finding, reproduced by a second agent.

## Design note for the product

Raw responses land once and stay; everything after them is rebuilt from them. Each value carries the
moment it became knowable, and one function decides what a decision at a given hour may see. The
forecasts a backtest uses are the ones Open-Meteo published days ahead (from March 2021), not
reanalysis dressed as forecast. The signal is deterministic and registered; the language model
explains it and may only soften it to hold, which the recommendation table enforces on every write.

## What PLAN.md has that this design corrects or could not verify

1. "The backfill from 1990 is a few dozen" calls. Open-Meteo weights by days and variables per
   location; measured costs give about 14,000 weighted calls for ERA5 from 1991 and 5,900 for
   previous runs, about three days at the free tier.
2. "Historical forecast archive (expected to start around 2022)". That API holds each run's first
   hours and has no lead time. Lead-time forecasts come from the Previous Runs API, days 1 to 7, from
   2021-03-24 (GFS), with a gap from 2023-12-30 to 2024-01-25, measured.
3. A ten-day outlook against at most a 6-day backtestable horizon (question 2).
4. Catalog `weather_signal` with grants: not provable here; schemas under `workspace` instead.
5. The cost table, the serving endpoint and the SQL warehouse line assume a paid trial; Free Edition
   makes them $0 and quota-bound, and nothing in this slice uses a warehouse or an endpoint.
6. Not in PLAN.md and found today: `api.open-meteo.com` timed out from this Mac while the
   previous-runs host answered; Yahoo returns 429 without a browser User-Agent and hands back a
   partial bar and a live tick; ERA5 lands five days late.

## What this plan could not cite

No `context.md` (context brief) exists for this slug and no parity items have been written, so nothing
here cites them by number. The Databricks APIs named (Files API `overwrite`, `pyspark.pipelines`,
auto CDC, Delta CHECK and informational primary keys, UC SQL table functions, `event_log`) are from
documentation and the local bundle schema, not from a run on this workspace; the first `dev` deploy is
their probe.

## Questions for the owner

1. Free Edition "may not be used for commercial purposes", and Open-Meteo lists promotional use as
   commercial. Is a job-application demo inside both, or should the workspace get a payment method
   and Open-Meteo a key before the demo is shown?
2. Horizons 7 to 10 days cannot be backtested without lookahead. Shorten the outlook to 7 days
   (Recommended), or keep 10 with `hold` past day 6?
3. May stage 3 try `CREATE CATALOG weather_signal` once on default storage, keeping `workspace`
   schemas if it fails?
