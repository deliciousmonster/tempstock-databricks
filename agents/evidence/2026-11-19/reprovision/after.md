# Reprovision 2026-11-19, after (bootstrap exit 0 at 02:10:18Z, ui 04e10f6)

Runs in bootstrap.log: run 1 (865bf25) bundle failed on Genie; run 2 (d8bf496) setup needed Connect, genie listing lag; run 3 train failed on the registry URI; run 4 (04e10f6, `.venv-connect`) all phases, exit 0. Run 4 began about 01:40Z; the first run began 00:31:12Z.
Run 4 phases: preflight, principals, bundle, secret done; seed ran (7 of 91 files, landed since); catchup ran; pipeline done; setup ran; genie, app done; train ran; refresh ran.

## Schemas (measured)
dev_raw, dev_daily, dev_signals, dev_app, dev_ops, all present. Tables: raw 1, daily 11, signals 7 plus 2 views, app 7 views, ops 5.

## Raw volume vs manifest (measured)
Manifest raw files: 93; the folder holds 93. Volume holds 99 (12,139,976 bytes): alphavantage 3, open-meteo-era5 49, open-meteo-previous-runs 43, yahoo 4. Sizes match the local file for every shared path. Two manifest files are not on the volume: both yahoo/2013/06/27 envelopes, the CDW and XLK ones the seed leaves out (tickers outside config). Eight volume files are not in the folder: written by the ingest job's catch-up (yahoo 1991 WMT history, ERA5 to 2026-11-11, two previous-runs slots, two Alpha Vantage). The ledger volume started empty.
`raw_envelopes` rows: era5 42, previous-runs 42, yahoo 4, alphavantage 2.

## Rows and dates (measured)
- prices_daily 24,566 rows: WMT 9,036 (1991-01-02..2026-11-18), SPY 8,510 (1993-01-29..2026-11-18), XLP 7,020 (1998-12-22..2026-11-18).
- weather_observed_daily 737,150 rows, 50 metros, 1961-01-01..2026-11-11.
- forecast_daily 196,647 rows, target 2021-03-24..2026-11-23, newest known_at 2026-11-18T05:00Z.
- sessions 11,577 rows, 1990-01-02..2035-12-31 (calendar).
- temp_index_daily 14,743 rows, 1961-01-01..2026-11-11.
- normals 366 rows, n_years 4 to 16, period "1991-2006 (training half)".
- signal_backtest 9,030 rows: observed 8,641 (as_of 1991-01-10..2026-11-13), forecast 389 (2021-03-25..2026-11-18); calls buy 4,983, hold 2,053, sell 1,994.
- forecast_index 3,933 rows, 2021-03-24..2026-11-23.
- signal (live) 0 rows: bootstrap leaves live score to the schedule; score has not run.

## Train (read from the train task log)
Split: 7,648 sessions 1991-01-02 to 2026-11-11; training before 2006-03-03T00:00:00Z, evaluation from it. Normals 1961-1990 were not complete in the index (ERA5 holds 1961-1970 and 1991-2007 only, plus 2013 on), so the training-half fallback applied. Registered workspace.dev_signals.stock_signal version 1; the `champion` alias returns version 1. Its three tags were not read (the API call I tried does not exist).

## Catch-up (ingest job, catch_up=true; runs at 01:05Z, 01:13Z, 01:45Z, all SUCCESS)
Newest ends per source: ERA5 2026-11-11, previous-runs 2026-11-18, yahoo WMT 2026-11-19, SPY 2026-11-17, XLP 2026-11-19. Each run: planned 1, landed 0, failed 1, deferred 0, left "yahoo SPY: 1 sessions missing or null, first 2026-11-18". The job exited SUCCESS despite failed 1, where the spec says a failed chunk on catch_up=true is exit 1. Unresolved; prices_daily does hold SPY 2026-11-18.

## App, Genie, jobs (measured)
App dev-weather-signal-ui: https://dev-weather-signal-ui-7474649871717555.aws.databricksapps.com , app RUNNING, compute ACTIVE, deployment SUCCEEDED. Genie space dev_weather-signal exists once.
Schedules: score PAUSED (0 30 * * * ?), ingest PAUSED (0 5 * * * ?), ui-snapshot PAUSED (0 15 * * * ?); backtest and train unscheduled. Unpausing is the owner's step.
Backtest run SUCCESS (about 02:00Z), ui_snapshot run SUCCESS (02:06Z), snapshot.json on the ui volume.
