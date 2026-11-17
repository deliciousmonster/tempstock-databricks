# External calls spent by the foundation build (key never printed)

- Alpha Vantage: 2026-11-17T20:27:56Z TIME_SERIES_DAILY CDW compact: HTTP 200, 21283 bytes, 100 bars, newest 2026-11-16, keys ['Meta Data', 'Time Series (Daily)']
- Alpha Vantage: 2026-11-17T20:28:00Z TIME_SERIES_DAILY SPY compact: HTTP 200, 21388 bytes, 100 bars, newest 2026-11-16, keys ['Meta Data', 'Time Series (Daily)']

## 21:07 UTC, dev ingest job run 1078823253096075 (serverless, wheel from the bundle)

- Open-Meteo Previous Runs: 1 call, landed (`previous_runs: created`).
- Alpha Vantage: 1 call, SPY carried on the slot, landed. Running total 3 of 4.
- Key read from secret scope `weather-signal-dev` in the job; put there from the key file over stdin.

## 21:59-22:05 UTC, backfill send path proof (Mac, into dev_bronze/raw)

- Open-Meteo: 4 calls, 882 weighted (ERA5 1991 and 1992 landed; Previous Runs 2021-03-24 chunk once invalid, once landed flagged). Detail: send-path/status.md.
- Yahoo 0. Alpha Vantage 0; running total stays 3 of 4.
