#!/bin/zsh
cd /private/tmp/claude-502/-Users-jrepp-Developer-tempstock-databricks/e140b65a-22b2-4f90-8347-4830defab960/scratchpad
PY=~/Developer/tempstock/databricks/weather-signal/.worktrees/wmt-fetch/.venv/bin/python
rm -rf mut/src && cp -R rv-fetch-r1/src mut/src
python3 - mut/$1 "$2" "$3" <<'P'
import sys
f,a,b=sys.argv[1:4]; s=open(f).read(); assert a in s,a; open(f,'w').write(s.replace(a,b,1))
P
echo "== $4"; (cd mut && PYTHONPATH=$PWD/src timeout 100 $PY -m pytest tests/unit/test_backfill_plan.py tests/unit/test_validate_before_land.py tests/unit/test_history_command.py tests/unit/test_backfill_send.py tests/unit/test_backfill_driver.py tests/unit/test_sessions.py -q -p no:cacheprovider 2>&1 | tail -2)
