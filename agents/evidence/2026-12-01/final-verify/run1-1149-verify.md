# dev proof: verify: FAIL

- bootstrap ended 2026-11-24T23:42:50.762499+00:00
- verified 2026-12-01T18:55:41.921493+00:00

| result | check | detail |
|---|---|---|
| pass | bootstrap phases | exit 0; reader, readercheck added after this bootstrap began |
| pass | table workspace.dev_daily.era5_first_seen | 24069 rows |
| pass | table workspace.dev_daily.forecast_daily | 718386 rows |
| pass | table workspace.dev_daily.forecast_fill_check | 93100 rows |
| pass | table workspace.dev_daily.forecast_fill_quarantine | 318 rows |
| pass | table workspace.dev_daily.forecast_fill_summary | 49 rows |
| pass | table workspace.dev_daily.forecast_hourly | 17247350 rows |
| pass | table workspace.dev_daily.forecast_quarantined_days | 14 rows |
| pass | table workspace.dev_daily.metros | 50 rows |
| pass | table workspace.dev_daily.prices_daily | 24587 rows |
| pass | table workspace.dev_daily.prices_intraday | 28 rows |
| pass | table workspace.dev_daily.prices_raw | 41659 rows |
| pass | table workspace.dev_daily.sessions | 11577 rows |
| pass | table workspace.dev_daily.weather_observed_daily | 1203500 rows |
| pass | table workspace.dev_raw.raw_envelopes | 515 rows |
| pass | table workspace.dev_signals.agent_runs | 124 rows |
| pass | table workspace.dev_signals.forecast_index | 14368 rows |
| pass | table workspace.dev_signals.normals | 366 rows |
| pass | table workspace.dev_signals.recommendations | 802 rows |
| pass | table workspace.dev_signals.signal_backtest | 9034 rows |
| pass | table workspace.dev_signals.temp_index_daily | 24070 rows |
| pass | normals period | 1961-1990 366 of 366 days with a normal; want 1961-1990, 366 days with a normal |
| pass | job dev_TempStock UI snapshot | schedule UNPAUSED |
| pass | job dev_TempStock backtest | schedule none |
| pass | job dev_TempStock ingest | schedule UNPAUSED |
| pass | job dev_TempStock score | schedule UNPAUSED |
| pass | job dev_TempStock train | schedule UNPAUSED |
| pass | app running | app RUNNING, compute ACTIVE, deployment SUCCEEDED |
| pass | app serving | app log: deployment 01f1edafeeac1ca8b98041bf93143375 startup complete (2026-12-01T17:52:22Z) |
| pass | agent secret profile | current-user me exit 0, is the agent: True |
| pass | launch agent | python /Users/jrepp/Developer/tempstock/databricks/.venv-connect/bin/python, prefix 'dev_', profile 'weather-signal-agent'; want /Users/jrepp/Developer/tempstock/databricks/.venv-connect/bin/, 'dev_', 'weather-signal-agent'; loaded True |
| pass | first scheduled score run | run 466666692811304: TERMINATED SUCCESS |
| pass | table workspace.dev_signals.signal | 936 rows |
| pass | dashboard | published; 14 of 14 datasets ran |
| pass | forecast for the current targets | newest forecast envelope fetched 2026-12-01T18:08:52+00:00 (bootstrap began 2026-11-24T22:55:57+00:00); index rows for 6 of 6 targets |
| pass | calls for today's targets | as_of 2026-12-01T18:30:00+00:00: 7 of 7 targets |
| pass | each call carries its reason | 7 holds (horizon_unavailable 1, no_champion 6) |
| FAIL | App serves the outlook | HTTP 200, 7 calls; v_ui_outlook 7; differ on 2026-12-01 hold, 2026-12-01 hold, 2026-12-02 hold, 2026-12-02 hold, 2026-12-03 hold, 2026-12-03 hold, 2026-12-04 hold, 2026-12-04 hold, 2026-12-05 hold, 2026-12-05 hold, 2026-12-06 hold, 2026-12-06 hold, 2026-12-07 hold, 2026-12-07 hold |
