# dev proof: verify: FAIL

- bootstrap ended 2026-11-24T23:42:50.762499+00:00
- verified 2026-12-01T16:56:19.471639+00:00

| result | check | detail |
|---|---|---|
| pass | bootstrap phases | exit 0; reader, readercheck added after this bootstrap began |
| pass | table workspace.dev_daily.era5_first_seen | 24069 rows |
| pass | table workspace.dev_daily.forecast_daily | 718386 rows |
| pass | table workspace.dev_daily.forecast_fill_check | 92400 rows |
| pass | table workspace.dev_daily.forecast_fill_quarantine | 318 rows |
| pass | table workspace.dev_daily.forecast_fill_summary | 49 rows |
| pass | table workspace.dev_daily.forecast_hourly | 17246650 rows |
| pass | table workspace.dev_daily.forecast_quarantined_days | 14 rows |
| pass | table workspace.dev_daily.metros | 50 rows |
| pass | table workspace.dev_daily.prices_daily | 24587 rows |
| pass | table workspace.dev_daily.prices_intraday | 26 rows |
| pass | table workspace.dev_daily.prices_raw | 41459 rows |
| pass | table workspace.dev_daily.sessions | 11577 rows |
| pass | table workspace.dev_daily.weather_observed_daily | 1203500 rows |
| pass | table workspace.dev_raw.raw_envelopes | 509 rows |
| pass | table workspace.dev_signals.agent_runs | 122 rows |
| pass | table workspace.dev_signals.forecast_index | 14368 rows |
| pass | table workspace.dev_signals.normals | 366 rows |
| pass | table workspace.dev_signals.recommendations | 788 rows |
| pass | table workspace.dev_signals.signal_backtest | 9034 rows |
| pass | table workspace.dev_signals.temp_index_daily | 24070 rows |
| pass | normals period | 1961-1990 366 of 366 days with a normal; want 1961-1990, 366 days with a normal |
| pass | job dev_weather-signal-backtest | schedule none |
| pass | job dev_weather-signal-ingest | schedule UNPAUSED |
| pass | job dev_weather-signal-score | schedule UNPAUSED |
| pass | job dev_weather-signal-train | schedule UNPAUSED |
| pass | job dev_weather-signal-ui-snapshot | schedule UNPAUSED |
| pass | app running | app RUNNING, compute ACTIVE, deployment SUCCEEDED |
| pass | app serving | app log: deployment 01f1ed96682c11cc8f837890190cdccf startup complete (2026-12-01T14:49:41Z) |
| pass | agent secret profile | current-user me exit 0, is the agent: True |
| FAIL | launch agent | python /Users/jrepp/Developer/tempstock/databricks/.venv-connect/bin/python, prefix 'dev_', profile 'weather-signal-agent'; want /Users/jrepp/Developer/tempstock/databricks/.claude/worktrees/agent-a775e95f9cdb9a0b6/.venv-connect/bin/, 'dev_', 'weather-signal-agent'; loaded True |
| pass | first scheduled score run | run 466666692811304: TERMINATED SUCCESS |
| pass | table workspace.dev_signals.signal | 922 rows |
| FAIL | dashboard | did not answer: Unknown: databricks lakeview list: exit -6: stderr:
    @        0x11774d180  grpc_core::(anonymous namespace)::ThreadInternalsPosix::ThreadInternalsPosix()::{lambda()#1}::__invoke()
    @        0x194af8ce4   |
| pass | forecast for the current targets | newest forecast envelope fetched 2026-12-01T16:07:39+00:00 (bootstrap began 2026-11-24T22:55:57+00:00); index rows for 6 of 6 targets |
| pass | calls for today's targets | as_of 2026-12-01T16:30:00+00:00: 7 of 7 targets |
| pass | each call carries its reason | 7 holds (horizon_unavailable 1, no_champion 6) |
| FAIL | App serves the outlook | HTTP 200, 7 calls; v_ui_outlook 7; differ on 2026-12-01 hold, 2026-12-01 hold, 2026-12-02 hold, 2026-12-02 hold, 2026-12-03 hold, 2026-12-03 hold, 2026-12-04 hold, 2026-12-04 hold, 2026-12-05 hold, 2026-12-05 hold, 2026-12-06 hold, 2026-12-06 hold, 2026-12-07 hold, 2026-12-07 hold |
