#!/bin/bash
# usage: ab.sh <test node> <out>; 10 runs, each beside 10 busy processes
S=/private/tmp/claude-502/-Users-jrepp-Developer-tempstock-databricks/e140b65a-22b2-4f90-8347-4830defab960/scratchpad
cd /Users/jrepp/Developer/tempstock/databricks/.worktrees/deadline-flake
: > "$2"; uv sync --extra agent -q
$S/flake/load.sh 10 900 $S/flake/load.pids
echo "# $1, 10 runs, each beside 10 busy python processes (load.sh 10); load before: $(sysctl -n vm.loadavg)" >> "$2"
for i in $(seq 10); do
  out=$(uv run --extra agent pytest -q -p no:cacheprovider "$1" --tb=line 2>&1)
  echo "run $i load1=$(sysctl -n vm.loadavg | awk '{print $2}'): $(echo "$out" | grep -E '^E |^/.*:[0-9]+:|passed|failed' | tr '\n' ' ' | cut -c1-260)" >> "$2"
done
xargs kill < $S/flake/load.pids 2>/dev/null
echo "# passed: $(grep -c ' passed in' "$2") / 10" >> "$2"
