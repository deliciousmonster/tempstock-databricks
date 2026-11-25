# dev proof: verify: FAIL

- bootstrap ended 2026-11-25T17:12:44+00:00
- verified 2026-11-25T18:20:20.427960+00:00

| result | check | detail |
|---|---|---|
| pass | bootstrap phases | exit 0 |
| pass | table workspace.dev_daily.era5_first_seen | 24063 rows |
| pass | table workspace.dev_daily.forecast_daily | 716289 rows |
| pass | table workspace.dev_daily.forecast_fill_check | 55650 rows |
| pass | table workspace.dev_daily.forecast_fill_quarantine | 64 rows |
| pass | table workspace.dev_daily.forecast_fill_summary | 10 rows |
| pass | table workspace.dev_daily.forecast_hourly | 17195900 rows |
| pass | table workspace.dev_daily.forecast_quarantined_days | 12 rows |
| pass | table workspace.dev_daily.metros | 50 rows |
| pass | table workspace.dev_daily.prices_daily | 24578 rows |
| pass | table workspace.dev_daily.prices_intraday | 30 rows |
| pass | table workspace.dev_daily.prices_raw | 29947 rows |
| pass | table workspace.dev_daily.sessions | 11577 rows |
| pass | table workspace.dev_daily.weather_observed_daily | 1203200 rows |
| pass | table workspace.dev_raw.raw_envelopes | 257 rows |
| pass | table workspace.dev_signals.agent_runs | 18 rows |
| pass | table workspace.dev_signals.forecast_index | 14326 rows |
| pass | table workspace.dev_signals.normals | 366 rows |
| pass | table workspace.dev_signals.recommendations | 108 rows |
| pass | table workspace.dev_signals.signal_backtest | 9034 rows |
| pass | table workspace.dev_signals.temp_index_daily | 24064 rows |
| pass | normals period | 1961-1990 366 of 366 days with a normal; want 1961-1990, 366 days with a normal |
| pass | job dev_weather-signal-backtest | schedule none |
| pass | job dev_weather-signal-ingest | schedule UNPAUSED |
| pass | job dev_weather-signal-score | schedule UNPAUSED |
| pass | job dev_weather-signal-train | schedule UNPAUSED |
| pass | job dev_weather-signal-ui-snapshot | schedule UNPAUSED |
| pass | app running | app RUNNING, compute ACTIVE, deployment SUCCEEDED |
| FAIL | app serving | app log: deployment 01f1e8f2a4891805ad7f67bdbbd0cdce shut down (2026-11-25T17:07:11Z) |
| pass | agent secret profile | current-user me exit 0, is the agent: True |
| pass | launch agent | python /Users/jrepp/Developer/tempstock/databricks/.venv-connect/bin/python, prefix 'dev_', profile 'weather-signal-agent'; want /Users/jrepp/Developer/tempstock/databricks/.venv-connect/bin/, 'dev_', 'weather-signal-agent'; loaded True |
| pass | first scheduled score run | run 488205666296496: TERMINATED SUCCESS |
| pass | table workspace.dev_signals.signal | 121 rows |
| pass | dashboard | published; 14 of 14 datasets ran |
| FAIL | forecast for the current targets | newest forecast envelope fetched 2026-11-25T15:08:33+00:00 (bootstrap began 2026-11-25T16:45:05+00:00); index rows for 6 of 6 targets |
| pass | calls for today's targets | as_of 2026-11-25T17:30:00+00:00: 7 of 7 targets |
| pass | each call carries its reason | 7 holds (horizon_unavailable 1, no_champion 6) |
| pass | App serves the outlook | HTTP 200, 7 calls; v_ui_outlook 7 |
