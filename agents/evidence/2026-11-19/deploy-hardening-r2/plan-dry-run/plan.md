# dev proof plan, 2026-11-19T18:41:13.431773+00:00

## Refusals
- /Users/jrepp/Developer/tempstock/databricks/.worktrees/deploy-hardening is a linked worktree; run the proof from the main checkout /Users/jrepp/Developer/tempstock/databricks
- run under /Users/jrepp/Developer/tempstock/databricks/.worktrees/deploy-hardening/.venv-connect (the LaunchAgent keeps bootstrap's Python)

## Present now (dev_ / dev-)
- schema dev_app
- schema dev_daily
- schema dev_ops
- schema dev_raw
- schema dev_signals
- app dev-weather-signal-ui
- job dev_weather-signal-score
- job dev_weather-signal-backtest
- job dev_weather-signal-train
- job dev_weather-signal-ui-snapshot
- job dev_weather-signal-ingest
- pipeline dev_weather-signal
- genie space dev_weather-signal 01f1e3de8d8518fba47555df9d7ba70a

## 1. Pause every dev schedule, wait for active runs, archive, list again

- raw: 30 files to archive from /Volumes/workspace/dev_raw/raw
- ledger: 26 files to archive from /Volumes/workspace/dev_raw/ledger
- workspace.dev_signals.signal: export as JSON lines
- workspace.dev_signals.recommendations: export as JSON lines
- workspace.dev_signals.agent_runs: export as JSON lines
- workspace.dev_signals.recommendations_eval: export as JSON lines
- workspace.dev_signals.signal_backtest: export as JSON lines

## 2. Destroy: 19 deployed resources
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
- resources.volumes.seed
- resources.volumes.ui
- genie space 01f1e3de8d8518fba47555df9d7ba70a

## 3. Bootstrap
    /Users/jrepp/Developer/tempstock/databricks/.worktrees/deploy-hardening/.venv/bin/weather-signal bootstrap --profile weather-signal --target dev --seed-from /Users/jrepp/Developer/tempstock/data --ledger-from agents/evidence/2026-11-19/deploy-hardening-r2/plan-dry-run/archive/ledger

## 4. Verify, then verify-agent after the next :40
