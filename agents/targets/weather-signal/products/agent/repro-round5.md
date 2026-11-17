# Repro round 5 (skeptic), weather-signal/agent

Round 5. Scratch: `scratch/repro5/` (`exit1.py`, `run1.sh`, `srv.py`, `cli.sh`, `req-*.log`, `out-*.json`). Own scripts; the reviewer's `r5rev/` not run. Darwin, Python 3.12.13 (repro4 venv) and 3.15.1 (system), CLI 2.1.326. No Anthropic or Databricks call (CLI pointed at a 127.0.0.1 server, dummy API key, scratch HOME and config dir, `--setting-sources project`, strict empty MCP config). No commits, nothing outbound. Only recorded PIDs signalled; none left running.

## must_fix 1: reproduced (measured)

`faulthandler.dump_traceback_later(3, exit=True, file=f)`, a non-daemon thread (or a `ThreadPoolExecutor` task) sleeping 60 s, main thread ends. Command: `PY=../repro4/.venv/bin/python bash scratch/repro5/run1.sh` (and without `PY`, 3.15).

| Case | cancel on normal path | Result |
|---|---|---|
| thread | yes | still running at 20 s (killed by script), dump file 0 bytes |
| pool | yes | still running at 20 s, dump file 0 bytes |
| thread, control | no | exit rc 1 at 3.75 s, dump 654 bytes |
| pool, control | no | exit rc 1 at 4.56 s, dump 1358 bytes |

Same on 3.15.1 (control 4.7 s and 4.5 s; cancel cases running at 20 s). The surviving thread here ends at 60 s on its own; the point is that no deadline bounds the wait.

## must_fix 2: reproduced (measured)

`bash scratch/repro5/cli.sh <status> 300` runs `claude -p` against `srv.py`, which answers every request with the status. The CLI makes 12 POSTs (11 attempts plus a HEAD), then returns `is_error` true, `terminal_reason` api_error, `api_error_status` equal to the status.

| Status | CLI returns | Request times (s) |
|---|---|---|
| 503 | rc 1 at 178.9 s | 1.4 2.0 3.1 5.2 9.8 19.1 37.2 76.1 110.6 146.0 178.8 |
| 502 | rc 1 at 181.5 s | similar, last 180.9 |
| 504 | rc 1 at 183.6 s | similar, last 183.2 |

All three finish about 30 s after the plan's 150 s gateway turn, so the turn-bound expiry fires first and the 502/503/504 fallback branch cannot see a status. At 150 s the CLI had made 10 of 11 attempts, so the status does arrive, only late. Runs were in parallel (three CLIs at once); timing on an idle box may differ by seconds, not by 30 s. The server's time zero starts at its own start, about 0.9 s before the CLI's first call. Control: 401 and 404 return in seconds in the reviewer's table, not rerun here.

First attempts in this round produced no request lines: a race reading the port file before the server wrote it, fixed in `cli.sh`; those runs are not counted.
