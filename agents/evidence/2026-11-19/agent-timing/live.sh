#!/bin/zsh
# The plist's environment, this worktree's Connect venv, its own cache so the :40 LaunchAgent's reconcile can't claim this run.
WT=/Users/jrepp/Developer/tempstock/databricks/.worktrees/agent-timing
OUT=$WT/agents/evidence/2026-11-19/agent-timing/live-run.txt
cd /private/tmp/claude-502/-Users-jrepp-Developer-tempstock-databricks/e140b65a-22b2-4f90-8347-4830defab960/scratchpad/agent-timing/cache
{ date -u; echo "env: plist EnvironmentVariables + XPC_SERVICE_NAME=dev.weather-signal.agent; seams: cache_dir only"; } > $OUT
env -i HOME=$HOME \
  CREW_DATABRICKS_PROFILE=weather-signal \
  CREW_DATABRICKS_SERVICE=workspace.default.weather_signal_agent \
  CREW_LLM_BACKEND=plan CREW_LLM_ROUTE=databricks-gateway \
  PATH=$HOME/.local/bin:/usr/bin:/bin:/usr/sbin:/sbin \
  WEATHER_SIGNAL_PROFILE=weather-signal-agent WEATHER_SIGNAL_SCHEMA_PREFIX=dev_ \
  XPC_SERVICE_NAME=dev.weather-signal.agent \
  $WT/.venv-connect/bin/python -m weather_signal.agent run --seams /private/tmp/claude-502/-Users-jrepp-Developer-tempstock-databricks/e140b65a-22b2-4f90-8347-4830defab960/scratchpad/agent-timing/seams.json >> $OUT 2>&1
echo "exit $?" >> $OUT; date -u >> $OUT
