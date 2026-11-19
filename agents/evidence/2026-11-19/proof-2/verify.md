# dev proof: verify: PASS

- bootstrap ended 2026-11-19T21:39:21.685119+00:00
- verified 2026-11-19T23:06:01.451348+00:00

| result | check | detail |
|---|---|---|
| pass | bootstrap phases | exit 0 |
| pass | table workspace.dev_daily.era5_first_seen | 17300 rows |
| pass | table workspace.dev_daily.forecast_daily | 196997 rows |
| pass | table workspace.dev_daily.forecast_fill_check | 15050 rows |
| pass | table workspace.dev_daily.forecast_fill_quarantine | 18 rows |
| pass | table workspace.dev_daily.forecast_fill_summary | 3 rows |
| pass | table workspace.dev_daily.forecast_hourly | 4734750 rows |
| pass | table workspace.dev_daily.forecast_quarantined_days | 3 rows |
| pass | table workspace.dev_daily.metros | 50 rows |
| pass | table workspace.dev_daily.prices_daily | 24569 rows |
| pass | table workspace.dev_daily.prices_raw | 28238 rows |
| pass | table workspace.dev_daily.sessions | 11577 rows |
| pass | table workspace.dev_daily.weather_observed_daily | 865000 rows |
| pass | table workspace.dev_raw.raw_envelopes | 99 rows |
| pass | table workspace.dev_signals.agent_runs | 3 rows |
| pass | table workspace.dev_signals.forecast_index | 3940 rows |
| pass | table workspace.dev_signals.normals | 366 rows |
| pass | table workspace.dev_signals.recommendations | 7 rows |
| pass | table workspace.dev_signals.signal | 7 rows |
| pass | table workspace.dev_signals.signal_backtest | 9031 rows |
| pass | table workspace.dev_signals.temp_index_daily | 17300 rows |
| pass | job dev_weather-signal-backtest | schedule none |
| pass | job dev_weather-signal-ingest | schedule UNPAUSED |
| pass | job dev_weather-signal-score | schedule UNPAUSED |
| pass | job dev_weather-signal-train | schedule none |
| pass | job dev_weather-signal-ui-snapshot | schedule UNPAUSED |
| pass | app running | app RUNNING, compute ACTIVE, deployment SUCCEEDED |
| pass | app serving | app log: deployment 01f1e45f81ca170a9612e63210ae673e startup complete (2026-11-19T21:24:00Z) |
| pass | agent secret profile | current-user me exit 0, is the agent: True |
| pass | launch agent | python /Users/jrepp/Developer/tempstock/databricks/.venv-connect/bin/python, prefix 'dev_', profile 'weather-signal-agent'; want /Users/jrepp/Developer/tempstock/databricks/.venv-connect/bin/, 'dev_', 'weather-signal-agent'; loaded True |
| pass | first scheduled score run | run 183880009121475: TERMINATED SUCCESS |
