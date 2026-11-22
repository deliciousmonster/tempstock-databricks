# A recorded Claude Code session over the managed MCP server (TASK-043, REQ-033)

Run 2026-11-21 at about 20:35 MST on the Mac, Claude Code 2.1.328, `claude -p --model sonnet`
(the init line reports `claude-sonnet-5-5`), profile `weather-signal` (the owner's OAuth), dev
`workspace.dev_app`, warehouse `5614ef5d495acf76` (`STOPPED` before the run).

## What ran

`run.sh` renders `mcp.json` and `settings.json` into a temporary folder, filling in the host and
the paths, and runs one non-interactive session from an empty folder outside the repository, so no
project `CLAUDE.md` or memory reaches it. The session has one MCP server and no built-in tools:

- `mcp.json`: the HTTP server `databricks-sql` at
  `https://<host>/ai-gateway/mcp-services/system.ai.dbsql`, the path the UI plan measured on
  2026-11-17 (`agents/targets/weather-signal/products/ui/plan.md`, round 3). Its `headersHelper`
  is `headers.sh`, which runs `databricks auth token -p $WS_PROFILE` at call time and prints the
  `Authorization` header on stdout to Claude Code. No token is in argv, either config or the
  transcript.
- `settings.json`: `.claude/hooks/sql_gate.py` wired as the `PreToolUse` hook on `execute_sql`,
  as `docs/operations.md` (The UI, the App and the MCP server) gives it, with
  `WS_UI_SCHEMA=dev_app`.
- `--strict-mcp-config --tools "" --allowedTools mcp__databricks-sql__execute_sql
  mcp__databricks-sql__poll_sql_result --no-session-persistence`.
- `prompt.txt` asks for the current WMT outlook with its reasons, and the champion gate's result.

`scrub.py` copies the stream-json output, replacing any bearer value, `dapi` or JWT token, the
host and the home folder. Both transcripts held none of the first three before the scrub
(measured, `grep`).

## Runs

1. `transcript-r1-gate-did-not-run.jsonl`. The hook pointed at the worktree's `.venv`, which does
   not exist; each of three `SELECT`s came back `sql_gate did not run` and nothing reached
   Databricks. The gate fails closed as designed. That run's cwd was the worktree, so the
   project's `CLAUDE.md` reached it and Sonnet quoted gate figures from `presentation/claims.md`,
   saying so; `run.sh` now runs from an empty folder.
2. `transcript.jsonl`, the session of record. 5 turns, 33 s, four statements, all `SUCCEEDED`:
   `SELECT * FROM workspace.dev_app.v_ui_outlook LIMIT 20`, the same on `v_ui_calls`,
   `v_ui_status` and `v_ui_index LIMIT 5`. No other statement ran.

## What the session answered (quoted from `transcript.jsonl`, the `result` line)

- Outlook as of 2026-11-22T02:30Z (19:30 MST on 11-21): "Every day shows `shown_action` =
  **hold**. The model's signal is `always_hold` v1, with score 0.0, so it isn't a call." Reasons
  11-22 to 11-26 `no_champion`, 11-27 `horizon_unavailable`; no downgrade reason, no audit problem.
- Guard: "the views have no per-call guard column ... I can't tie that to individual calls, so I
  won't call any of them verified."
- Gate: "`v_ui_status` has run `h0:threshold_wf:2` with `gate_pass` = **false**", `gate_total`
  -4.4825, `gate_p95` -2.0255, `gate_n` 9030, `gate_trades` 4876. These equal claims row 6i.

## What is measured and what is not

- Measured: the managed `system.ai.dbsql` server answers on Free Edition through Claude Code's
  `headersHelper`; Sonnet answered both questions from the views alone.
- Measured in run 1 only: the hook is wired and blocks when it cannot run. The stream-json output
  carries no `PreToolUse` events, so run 2 does not show the gate's allow; it shows only that no
  statement was denied.
- Not measured: a write refused. The session ran as the owner, who can write through `dbsql`
  (plan round 3, `managed-dbsql-write.log`); the bound here is the gate and the tool allowlist, not
  the identity. The reader principal (`weather-signal-reader`) is still not created.
- Read, not run: the App holds no Claude credential (`grep -i 'anthropic|claude'` over `app/` and
  `resources/weather_signal_ui.app.yml` finds nothing). The session wrote nothing to the workspace;
  the warehouse started for the reads.
- Integrity: the session used `dbsql` alone, so it had guard inputs and no `integrity` field; the
  local `weather-signal-mcp` server, which applies the App's rule, was not in this session.

Rerun: `WS_PYTHON=<a python with sqlglot> sh run.sh`; set `TMPDIR` to keep the unscrubbed copy
out of `/tmp`.
