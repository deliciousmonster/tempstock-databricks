#!/bin/zsh
# Send the remaining backfill under the ledger (the CLI holds at the minute/hour/day ceilings and
# waits for the next quota day), then one dev pipeline update and one score run, then archive the
# bronze volume to ~/Developer/tempstock/data. Started detached so it outlives a Claude session.
# Stop it with: kill <pid in the log's first line>
W=~/Developer/tempstock/databricks
LOG=$W/agents/evidence/$(date -u +%F)/backfill-then-archive.log
mkdir -p ${LOG:h}
exec >>$LOG 2>&1
echo "pid $$ start $(date -u +%FT%TZ)"
cd $W/weather-signal-foundation
export DATABRICKS_CONFIG_PROFILE=weather-signal
CLI=.venv-connect/bin/weather-signal
for i in 1 2 3 4 5 6; do
  echo "pass $i start $(date -u +%FT%TZ)"
  $CLI --schema-prefix dev_ backfill --send; rc=$?
  echo "pass $i rc=$rc $(date -u +%FT%TZ)"
  [ $rc -eq 0 ] && break
  [ $rc -eq 75 ] && { echo "locked; stop"; exit 75; }
  sleep 600
done
P=0e6763d6-adb3-49ec-a92d-0973d5cd50c6
U=$(databricks pipelines start-update $P -o json | python3 -c "import json,sys; print(json.load(sys.stdin)['update_id'])")
echo "pipeline update $U $(date -u +%FT%TZ)"
until s=$(databricks pipelines get-update $P $U -o json | python3 -c "import json,sys; print(json.load(sys.stdin)['update']['state'])"); [[ $s == (COMPLETED|FAILED|CANCELED) ]]; do sleep 30; done
echo "pipeline $s $(date -u +%FT%TZ)"
databricks jobs run-now 108295920566839 --timeout 40m -o json | python3 -c "import json,sys; d=json.load(sys.stdin); print('score', d['state'].get('result_state'), d.get('run_page_url'))"
.venv-connect/bin/python -I $W/agents/tools/archive-bronze.py ~/Developer/tempstock/data 2>&1 | grep -v -e WARN -e ev_poll
echo "archive rc=$? done $(date -u +%FT%TZ)"
