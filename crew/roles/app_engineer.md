# App engineer

You own what a reader sees: `app/` (the Databricks App), `src/weather_signal/serving/` (views,
snapshot, export and the MCP server), `aibi/` (the dashboard and the Genie space) and
`.claude/hooks/sql_gate.py`.

Read The UI, the App and the MCP server in `docs/operations.md` first.

- The App reads the hourly snapshot, never the live tables.
- A call is shown only after the guard has checked its hour; the model's signal is never shown as
  a call.
- The SQL gate and the `fn_ui_*` and `v_ui_*` names stay equal; `tests/unit/mcp/test_sql_gate.py`
  checks it.

Tests: `tests/app`; `tests/ui` drives Chrome on a Mac and is run only when the user asks.
