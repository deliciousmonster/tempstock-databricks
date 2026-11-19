# proof-verify (d7d7578) break review, round 1

Verdict: 0 must-fix. Scratch copy: scratchpad/review-pv (detached d7d7578). Nothing run against the app or launchctl; no `apps logs` call made (evidence file read instead).

Measured: `uv run pytest tests/unit/bootstrap -q`, 277 passed (bootstrap dir only, not the whole suite). `grep` shows no remaining user of the removed `Proof.http` / `_http`; non-verify behaviour is unchanged (proof.py only drops the unused field and helper).
Reproduced on pure functions (`pc.app_log_check`, scratchpad/t.py):
- Log "start, startup complete, Traceback, RuntimeError" returns ok=True. Real-world false PASS needs a crash with no "Application shutdown" line that app_check (compute state) also misses; not shown, so should-fix not must-fix.
- Older deployment's startup/shutdown before the last "Starting deployment <id>" is ignored (correct). An old container's shutdown after the new start gives a false FAIL (safe side).
- Id match is a substring; real ids are 32 hex from the API, so a prefix collision is not reachable.

Known gap (startup pushed out of the 200-line tail): false FAIL only, never a PASS. Rate: should-not-fix / info. The evidence shows 67 lines for a 3.4 hour old deployment; a chatty app would hit it, and the detail text names "not in the app log's last lines", which is enough for an operator.

Should-fix:
1. app_log_check only looks for a shutdown line. A crash (OOM kill, traceback loop) after startup passes the log leg. Cheap hardening: also fail on a "Traceback" or "Error" line after the last startup line, or rely on and document app_check. Expected, not reproduced end to end.
2. verify-agent joins recommendations by `as_of` and `written_at >= run.started_at`, with no run id (the table has none). If the graded run is ok but wrote nothing and a later run for the same as_of wrote rows, the "recommendation per signal row" check passes. Read from the SQL, not run against dev; the join is unchanged from main, but the new "first run with signal" choice leans on it. Scenario needs two runs for one hour.
3. Tests fake `p.ctx.sql`, so the new LEFT JOIN `has_signal` SQL and the `has_signal` hour match are not exercised by any test; they are read, not run. The live evidence (verify-agent.md) does show the join working once.
4. `has_signal` is judged at verify time against the live signal table. A run that was signal_missing when it ran, with its hour's signal landing later, becomes the graded run and FAILs (false FAIL, safe side).

Checked and fine: runs before bootstrap are excluded by `started_at >= since`; the run id is regex-checked before it is interpolated; outcome must be `ok`, and zero signal rows fails ("bool(signal)"); exit 1 with lines present is read as intended (a non-passing log with rc != 0 appends the exit text).
