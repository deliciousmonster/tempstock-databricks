# dev proof: verify: PASS

- bootstrap ended 2026-11-24T23:42:50.762499+00:00
- verified 2026-11-30T15:44:24.415372+00:00

| result | check | detail |
|---|---|---|
| pass | bootstrap phases | exit 0; reader, readercheck added after this bootstrap began |
| pass | table workspace.dev_daily.era5_first_seen | 24068 rows |
| pass | table workspace.dev_daily.forecast_daily | 718037 rows |
| pass | table workspace.dev_daily.forecast_fill_check | 84000 rows |
| pass | table workspace.dev_daily.forecast_fill_quarantine | 163 rows |
| pass | table workspace.dev_daily.forecast_fill_summary | 24 rows |
| pass | table workspace.dev_daily.forecast_hourly | 17237900 rows |
| pass | table workspace.dev_daily.forecast_quarantined_days | 13 rows |
| pass | table workspace.dev_daily.metros | 50 rows |
| pass | table workspace.dev_daily.prices_daily | 24584 rows |
| pass | table workspace.dev_daily.prices_intraday | 25 rows |
| pass | table workspace.dev_daily.prices_raw | 38956 rows |
| pass | table workspace.dev_daily.sessions | 11577 rows |
| pass | table workspace.dev_daily.weather_observed_daily | 1203450 rows |
| pass | table workspace.dev_raw.raw_envelopes | 448 rows |
| pass | table workspace.dev_signals.agent_runs | 96 rows |
| pass | table workspace.dev_signals.forecast_index | 14361 rows |
| pass | table workspace.dev_signals.normals | 366 rows |
| pass | table workspace.dev_signals.recommendations | 618 rows |
| pass | table workspace.dev_signals.signal_backtest | 9034 rows |
| pass | table workspace.dev_signals.temp_index_daily | 24069 rows |
| pass | normals period | 1961-1990 366 of 366 days with a normal; want 1961-1990, 366 days with a normal |
| pass | job dev_weather-signal-backtest | schedule none |
| pass | job dev_weather-signal-ingest | schedule UNPAUSED |
| pass | job dev_weather-signal-score | schedule UNPAUSED |
| pass | job dev_weather-signal-train | schedule UNPAUSED |
| pass | job dev_weather-signal-ui-snapshot | schedule UNPAUSED |
| pass | app running | app RUNNING, compute ACTIVE, deployment SUCCEEDED |
| pass | app serving | app log: deployment 01f1ecaba9131f19b5030cc450b3cb89 startup complete (2026-11-30T10:49:17Z) |
| pass | agent secret profile | current-user me exit 0, is the agent: True |
| pass | launch agent | python /Users/jrepp/Developer/tempstock/databricks/.venv-connect/bin/python, prefix 'dev_', profile 'weather-signal-agent'; want /Users/jrepp/Developer/tempstock/databricks/.venv-connect/bin/, 'dev_', 'weather-signal-agent'; loaded True |
| pass | first scheduled score run | run 466666692811304: TERMINATED SUCCESS |
| pass | table workspace.dev_signals.signal | 745 rows |
| pass | dashboard | published; 14 of 14 datasets ran |
| pass | forecast for the current targets | newest forecast envelope fetched 2026-11-30T15:08:21+00:00 (bootstrap began 2026-11-24T22:55:57+00:00); index rows for 6 of 6 targets |
| pass | calls for today's targets | as_of 2026-11-30T14:30:00+00:00: 7 of 7 targets |
| pass | each call carries its reason | 7 holds (forecast_quarantined 1, horizon_unavailable 1, no_champion 5) |
| pass | App serves the outlook | HTTP 200, 7 calls; v_ui_outlook 7 |
