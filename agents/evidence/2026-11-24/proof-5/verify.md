# dev proof: verify: FAIL

- bootstrap exited 1 at 2026-11-24T20:21:47.468058+00:00; verify skipped, dev is not built
- to finish: /Users/jrepp/Developer/tempstock/databricks/.venv-connect/bin/python -m weather_signal.deploy.proof finish --profile weather-signal --seed-from /Users/jrepp/Developer/tempstock/data --out agents/evidence/2026-11-24/proof-5

| result | check | detail |
|---|---|---|
| FAIL | bootstrap phases | exit 1; no line for catchup, pipeline, setup, genie, app, appread, train, refresh, agent, live, gitfolder; catchup: stopped: bundle run ingest failed (exit 1): |
