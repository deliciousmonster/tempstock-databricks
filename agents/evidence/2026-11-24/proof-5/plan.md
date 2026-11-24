# dev proof plan, 2026-11-24T19:25:29.471829+00:00

## Refusals
- none

## Present now (dev_ / dev-)
- schema dev_app
- schema dev_daily
- schema dev_ops
- schema dev_raw
- schema dev_signals
- app dev-weather-signal-ui
- job dev_weather-signal-score
- job dev_weather-signal-backtest
- job dev_weather-signal-ingest
- job dev_weather-signal-train
- job dev_weather-signal-ui-snapshot
- pipeline dev_weather-signal
- genie space dev_weather-signal 01f1e61979161f87b6ee30c0e99235fb

## 1. Pause every dev schedule, wait for active runs, archive, list again

- raw: 138 files to archive from /Volumes/workspace/dev_raw/raw
- ledger: 262 files to archive from /Volumes/workspace/dev_raw/ledger
- workspace.dev_signals.signal: export as JSON lines
- workspace.dev_signals.recommendations: export as JSON lines
- workspace.dev_signals.agent_runs: export as JSON lines
- workspace.dev_signals.recommendations_eval: export as JSON lines
- workspace.dev_signals.signal_backtest: export as JSON lines

## 2. Destroy: 18 deployed resources
- resources.apps.ui_app
- resources.dashboards.ui_dashboard
- resources.jobs.backtest
- resources.jobs.ingest
- resources.jobs.score
- resources.jobs.train
- resources.jobs.ui_snapshot
- resources.pipelines.weather_signal
- resources.registered_models.stock_signal
- resources.schemas.app
- resources.schemas.daily
- resources.schemas.ops
- resources.schemas.raw
- resources.schemas.signals
- resources.secret_scopes.alphavantage
- resources.volumes.ledger
- resources.volumes.raw_files
- resources.volumes.ui
- genie space 01f1e61979161f87b6ee30c0e99235fb

## 3. Bootstrap
    /Users/jrepp/Developer/tempstock/databricks/.venv-connect/bin/weather-signal bootstrap --profile weather-signal --target dev --seed-from /Users/jrepp/Developer/tempstock/data

- the ledger starts empty (--fresh-ledger); agents/evidence/2026-11-24/proof-5/archive/ledger is not restored

## 4. Verify, then verify-agent after the next :40
