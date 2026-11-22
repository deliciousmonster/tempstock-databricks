# dev proof: verify: PASS

- bootstrap ended 2026-11-22T02:24:29.477442+00:00
- verified 2026-11-22T03:19:37.185064+00:00

| result | check | detail |
|---|---|---|
| pass | bootstrap phases | exit 0 |
| pass | table workspace.dev_daily.era5_first_seen | 24059 rows |
| pass | table workspace.dev_daily.forecast_daily | 714889 rows |
| pass | table workspace.dev_daily.forecast_fill_check | 52850 rows |
| pass | table workspace.dev_daily.forecast_fill_quarantine | 58 rows |
| pass | table workspace.dev_daily.forecast_fill_summary | 9 rows |
| pass | table workspace.dev_daily.forecast_hourly | 17165800 rows |
| pass | table workspace.dev_daily.forecast_quarantined_days | 11 rows |
| pass | table workspace.dev_daily.metros | 50 rows |
| pass | table workspace.dev_daily.prices_daily | 24572 rows |
| pass | table workspace.dev_daily.prices_intraday | 0 rows |
| pass | table workspace.dev_daily.prices_raw | 28041 rows |
| pass | table workspace.dev_daily.sessions | 11577 rows |
| pass | table workspace.dev_daily.weather_observed_daily | 1202950 rows |
| pass | table workspace.dev_raw.raw_envelopes | 224 rows |
| pass | table workspace.dev_signals.agent_runs | 0 rows |
| pass | table workspace.dev_signals.forecast_index | 14298 rows |
| pass | table workspace.dev_signals.normals | 366 rows |
| pass | table workspace.dev_signals.recommendations | 0 rows |
| pass | table workspace.dev_signals.signal_backtest | 9032 rows |
| pass | table workspace.dev_signals.temp_index_daily | 24059 rows |
| pass | normals period | 1961-1990 366 of 366 days with a normal; want 1961-1990, 366 days with a normal |
| pass | job dev_weather-signal-backtest | schedule none |
| pass | job dev_weather-signal-ingest | schedule UNPAUSED |
| pass | job dev_weather-signal-score | schedule UNPAUSED |
| pass | job dev_weather-signal-train | schedule UNPAUSED |
| pass | job dev_weather-signal-ui-snapshot | schedule UNPAUSED |
| pass | app running | app RUNNING, compute ACTIVE, deployment SUCCEEDED |
| pass | app serving | app log: deployment 01f1e619b9eb16ff84e5264a1aceb3de startup complete (2026-11-22T02:09:31Z) |
| pass | agent secret profile | current-user me exit 0, is the agent: True |
| pass | launch agent | python /Users/jrepp/Developer/tempstock/databricks/.venv-connect/bin/python, prefix 'dev_', profile 'weather-signal-agent'; want /Users/jrepp/Developer/tempstock/databricks/.venv-connect/bin/, 'dev_', 'weather-signal-agent'; loaded True |
| pass | first scheduled score run | run 1103354894872074: TERMINATED SUCCESS |
| pass | table workspace.dev_signals.signal | 6 rows |
| pass | dashboard | published; 14 of 14 datasets ran |
| pass | forecast for the current targets | newest forecast envelope fetched 2026-11-22T02:01:00+00:00 (bootstrap began 2026-11-22T01:45:22+00:00); index rows for 5 of 5 targets |
| pass | calls for today's targets | as_of 2026-11-22T02:30:00+00:00: 6 of 6 targets |
| pass | each call carries its reason | 6 holds (horizon_unavailable 1, no_champion 5) |
| pass | App serves the outlook | HTTP 200, 6 calls; v_ui_outlook 6 |
