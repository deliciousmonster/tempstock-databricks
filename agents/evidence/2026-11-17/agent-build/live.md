# Live checks, 2026-11-17

Claude calls spent: 5 gateway turns through `workspace.default.claude_subscription`, 1 forced direct
(budget: 6 and 1). Databricks through Connect and REST only; Delta writes only to `dev_*`. No Alpha
Vantage call. Every run row below holds a `trace_id` of `tr-` and 32 hex.

| Check | Turns | Result |
|---|---|---|
| `test_isolation_live` (1st run) | 1 gateway | failed on the test's own slug: it kept `_` that the CLI turns into `-`. Init frame not kept |
| `test_isolation_live` (2nd run) | 1 gateway | passed; init frame in `isolation-init.json`: the three tools, MCP `ws` only, memory path under the agent cwd's slug, `apiKeySource: none`, no new file under either project slug |
| `test_route_live`, unknown service | 1 direct | passed: `direct_fallback`, `databricks_gateway_service_unknown`, 7 rows, `ok` (`route-live-rows.json`) |
| `test_route_live`, `claude_subscription` | 1 gateway | passed: `databricks-gateway`, 7 rows, `ok`; no token, signature or last 16 characters in stderr, the run row or the local MLflow store |
| `test_hour_end_to_end` on `dev` | 1 gateway | passed: 7 rows through the real MERGE, 6 downgraded (`stale_inputs`, a 2014 scratch hour), 1 not; no contradiction; one trace id on every row (`e2e-row.json`, `writer` redacted) |
| `run --as-of 2014-04-02T07:30Z --dry-run` (docs' command, dev names) | 1 gateway | rc 0, 7 bound rows printed, nothing written (`dry-run-stdout.txt`) |

No model:

| Check | Result |
|---|---|
| `test_merge_source` (dev Delta, stub explainer, lying reader) | passed; red under the in-memory-source mutation (`control.md`) |
| `test_agent_runs_table` | MERGE once and UPDATE refused pass; the two CHECK legs fail, as expected until foundation change 10 |
| `test_agent_identity` | skipped (`identity.md`) |
| `test_launchd_job` (throwaway `dev.weather-signal.agent-test-*` labels, booted out after) | a, c, d passed first run; b failed: the SIGTERM-deaf fake outlived the worker. Probe (`lgprobe` below): launchd's exit cleanup sends SIGTERM only, so a child ignoring it lived on with or without `ExitTimeOut`. Fixed in `deadline.py`; b passes. Final run: see the end of this file |

Probe, two throwaway labels each: a child that dies on SIGTERM was gone 6 s after the job's
faulthandler exit (with and without a watchdog child); a child with SIGTERM ignored was alive at 6 s
and 30 s, with no `ExitTimeOut` and with 5 s.

Final `test_launchd_job` run, after the group kill and with leg b timing the child from the worker's
exit (12 s dump, or the 15 s backstop if the dump hangs): `5 passed in 436.15s`; no
`agent-test` label left in `launchctl list`. One earlier full run had b red at the old 3 s bound
while it passed alone four times; the bound then started at the dump's first line, not the exit.

Suites at the end: worktree venv, unit + contract + process (with the foundation's): `385 passed`.
The same against a rebuilt wheel in a fresh venv: `385 passed`.
