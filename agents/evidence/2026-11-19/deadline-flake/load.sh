#!/bin/bash
# CPU load: N busy python processes, each exits by itself after SECONDS; PIDs to $3.
n=$1; secs=$2; pids=$3; : > "$pids"
for i in $(seq "$n"); do
  python3 -I -c "import time,sys
u=time.time()+float(sys.argv[1])
while time.time()<u: pass" "$secs" & echo $! >> "$pids"
done
