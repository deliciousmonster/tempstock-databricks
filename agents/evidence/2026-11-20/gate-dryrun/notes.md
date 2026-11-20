# gate-dryrun (2026-11-20, main 8dcc1e4)

The gate fails. Rebuilt locally from the archive bootstrap seeds plus Yahoo's full WMT, SPY and XLP
histories, the walk's net total is -6.1105 against a shuffle p95 of -2.9342 (n 9030, trades 5388),
so `train` registers its refit with `gate_pass=false`, sets no `@champion`, and every target holds
with `est_reason = no_champion`. Measured on darwin at 13:38 MST and again at 13:42 after the
script was split to pass the crew's gates, with identical figures; runtime 120 s, the walk 38 s.
`output.txt` has the second run's output.

## What ran

`dryrun.py` reads `~/Developer/tempstock/data/manifest.json` and `raw/` only. The three Yahoo
responses came from one call each at 20:35:44 to 20:35:46 UTC, through the package's own
`YahooChartDaily` and `RequestsTransport` with `ONE_SHOT`, the URL and params catch-up sends
(the owner approved these three calls, relayed by the Lead). All three answered 200 and pass
`validate.history`. The bodies stay in the session scratchpad and are not committed. The script
builds each as catch-up's envelope (`envelope.build`), then runs the pipeline's own `transforms`
in local Spark in batch (raw, ERA5 days and first-seen, prices_raw and prices_daily, the
temperature index, normals, forecast points, quarantine, forecast daily and index), the backtest
job's three input queries, and then the package's `backtest.walk`, `gate`, `train.deployed`,
`champion.from_tags` (only on a pass) and `score.frame`.

## Results

- Gate: total -6.110504, p95 -2.934203, n 9030, trades 5388, pass false. Below zero as well as below
  the bar.
- Sides over the walk: buy mean gross 0.000286 over 3296 days, sell 0.000796 over 2092; each is
  below the 0.001 cost, so both sides lose net.
- Refit train would register: `fit threshold_wf v2`, `fit_as_of 2026-01-02T21:30:00Z`, threshold
  1.0, coef 1.0, `period_through 2026-12-31`, n_train 8434, `gate_pass false`. No champion.
- Backtest summary: 9031 rows, 388 on a forecast, 8643 on an observed anomaly, 372 stale_input,
  none with no input or no normal; `check_missing` passes, so the backtest job writes.
- Normals: `1991-2008 (training half)`, because the ERA5 gap leaves 2012 incomplete.
- Today's calls (as_of 2026-11-20T20:30Z): targets 11-20 to 11-25 hold, no `est_price`,
  `est_reason no_champion`; 11-26 holds `horizon_unavailable`.

## Divergences from the deployed path

- The ERA5 gaps (1986, 2011-12-27..2013-06-26) are what dev will see too: catch-up fetches only
  after each source's newest end (2026-11-10 for ERA5), never an interior gap. Same for Previous
  Runs (2021-03-24..2022-10-04 plus the 2026-11-17 hour), so dev's forecast history matches this
  run's. Read from `catchup.weather_gap`, not run.
- Not landed here: catch-up's ERA5 days 2026-11-11..11-12 and Previous Runs 11-17..11-18, and the
  hourly ingest's fresh forecast and Alpha Vantage closes. They touch the newest few sessions of a
  9030-session walk and the staleness of today's calls (`stale_forecast`, `stale_prices` here),
  not whether a champion exists.
- Pipeline streaming tables (`weather_observed_daily`, `forecast_hourly`) are emulated in batch with
  `transforms.keep_by_sequence`, the SCD1 rule the package names. Expectations were applied as
  filters (drop) or counted (fail); none of the fail ones fired.
- `now` was 20:38 UTC, not the proof's later run; the 2026-11-20 session is not in either walk's
  labels, so expected to move nothing.
- Yahoo's history as fetched at 20:35 UTC stands in for the one catch-up fetches tonight; an
  adjusted-close revision in between is possible but not expected to move a total this far below
  zero across 9030 sessions.
- The `@champion` set or dropped in Unity Catalog, and the score job's guard phase, were not run.
