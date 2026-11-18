#!/bin/zsh
S=/private/tmp/claude-502/-Users-jrepp-Developer-tempstock-databricks/e140b65a-22b2-4f90-8347-4830defab960/scratchpad
PY=~/Developer/tempstock/databricks/weather-signal/.worktrees/wmt-fetch/.venv/bin/python
rm -rf $S/mut2 && mkdir $S/mut2 && rsync -a --exclude .git --exclude .venv --exclude node_modules $S/rv-fetch-r2/ $S/mut2/
python3 - $S/mut2/$1 "$2" "$3" <<'P'
import sys
f,a,b=sys.argv[1:4]; s=open(f).read(); assert a in s,a; open(f,'w').write(s.replace(a,b,1))
P
echo "== $4"; (cd $S/mut2 && PYTHONPATH=$PWD/src timeout 200 $PY -m pytest tests/unit -q -p no:cacheprovider 2>&1 | tail -2)
