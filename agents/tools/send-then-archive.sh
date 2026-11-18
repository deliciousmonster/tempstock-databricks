#!/bin/zsh
# Send the ERA5 tail (old plan) after the quota day turns, then archive raw/ to ~/Developer/tempstock/data.
# Replaces backfill-then-archive.sh once the old tables were deleted (owner, 2026-11-18): no pipeline, no score.
W=~/Developer/tempstock/databricks
LOG=$W/agents/evidence/2026-11-18/send-then-archive.log
exec >>$LOG 2>&1
echo "pid $$ start $(date -u +%FT%TZ)"
cd $W/weather-signal-foundation
export DATABRICKS_CONFIG_PROFILE=weather-signal
for i in 1 2 3 4 5 6; do
  .venv-connect/bin/weather-signal --schema-prefix dev_ backfill --send; rc=$?
  echo "pass $i rc=$rc $(date -u +%FT%TZ)"
  [ $rc -eq 0 ] && break
  [ $rc -eq 75 ] && { echo "locked; stop"; exit 75; }
  sleep 600
done
.venv-connect/bin/python -I $W/agents/tools/archive-bronze.py ~/Developer/tempstock/data 2>&1 | grep -v -e WARN -e ev_poll
echo "archive done $(date -u +%FT%TZ)"
