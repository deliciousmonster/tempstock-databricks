# Grants on workspace.default and the project .mcp.json, 2026-11-29

Carries out the owner's two decisions of 2026-11-29 (agents/state/decisions.md). Times are MST.
Profile `weather-signal` (owner) for the grant change; warehouse `5614ef5d495acf76`.

## A. The users group's CREATE privileges on workspace.default

Measured:

- 1:15 pm, before: `grants get` and `get-effective` on `workspace.default` show one assignment,
  `_workspace_users_workspace_7474649871717555` with CREATE_FUNCTION, CREATE_MATERIALIZED_VIEW,
  CREATE_MODEL, CREATE_TABLE, CREATE_VOLUME and USE_SCHEMA, all direct (`before-grants.json`,
  `before-effective.json`). The reader (3a05c6c9-...) and the agent (1d4f74a4-..., in `users`)
  held all six effectively through that group (`before-effective-principals.jsonl`).
- 1:15:39 pm: `grants update schema workspace.default` removed the five CREATE privileges from
  that group alone, exit 0 (`revoke.log`). After: the group holds USE_SCHEMA only, and nothing
  else is assigned (`after-grants.json`, `after-effective.json`).
- As the reader, `CREATE TABLE workspace.default.reader_probe (x int)` answered FAILED,
  `PERMISSION_DENIED: ... does not have CREATE TABLE on Schema 'workspace.default'`, exit 1
  (`reader-create.log`); `tables get workspace.default.reader_probe` says it does not exist.
- As the reader, `SELECT count(*) FROM workspace.dev_app.v_ui_outlook` answered SUCCEEDED, exit 0
  (`reader-select.log`).
- Gateway: the Mac agent's 1:40 pm run, the first after the revoke, logged `connected
  route=databricks-gateway` at 1:46:32 pm and `app check: dev-weather-signal-ui compute ACTIVE,
  deployed` at 1:47:33 pm; launchd's LastExitStatus is 0 (`agent-run.log`, log lines 3801 on of
  `~/Library/Logs/weather-signal/agent.log`). The 12:40 pm run, before the revoke, logged the same
  connect line.
- Read from the plist, not measured: the relay (`CREW_DATABRICKS_SERVICE=
  workspace.default.weather_signal_agent`) signs in with `CREW_DATABRICKS_PROFILE=weather-signal`,
  the owner; the agent principal (`WEATHER_SIGNAL_PROFILE=weather-signal-agent`) does the data
  reads and writes. The run proves the relay works as configured; it does not isolate the agent
  principal's own path to the relay.
- Nothing that should work broke, so nothing was restored.

Read, not measured: no bundle resource or bootstrap phase grants on `workspace.default`
(`git grep` over src, resources and databricks.yml finds only dev_/prod schema grants and the
reader's own securables). So the revoke is a one-time workspace change; docs/operations.md says so.

## B. The project .mcp.json

- `.mcp.json` at the root: the `databricks-sql` entry from docs/operations.md, host from
  `~/.local/state/weather-signal/reader.json`, helper
  `/Users/jrepp/Developer/tempstock/databricks/.venv/bin/python -m weather_signal.deploy.reader headers`.
  No secret in it; `tests/unit/mcp/test_mcp_config.py` pins its shape and that.
- `mcp-probe.log`, from a probe script outside the repo that reads `.mcp.json`, runs its
  headersHelper and speaks JSON-RPC to the URL (the token is never printed; only its length):
  helper exit 0, one `Authorization` key, scheme Bearer, token length 991; initialize HTTP 200
  (server dbsql 1.0.0); tools/list HTTP 200 (`execute_sql`, `poll_sql_result`); `execute_sql`
  of `SELECT count(*) FROM workspace.dev_app.v_ui_outlook` SUCCEEDED; `CREATE TABLE
  workspace.dev_app.reader_mcp_probe AS SELECT 1` and `CREATE TABLE workspace.default.reader_mcp_probe`
  both FAILED with PERMISSION_DENIED (sql_state 42501).
- This went over HTTP directly, not through a Claude Code session; Claude Code loading the file
  was not exercised.

## Offline check (the `check` skill), worktree at fd5cd10

- `uv sync --locked` exit 0.
- `ruff check src app tests` exit 1, 4 findings (`check-ruff.log`): B905 twice in
  tests/fixtures/synthetic_prices.py, F811 twice in tests/unit/deploy/conftest.py. Neither file is
  touched here; the new test passes ruff alone.
- `mypy` exit 1, 11 errors in 4 files (`check-mypy.log`): deploy/phases.py (2),
  research/r1_walk.py, research/r3_cpc.py, research/r3_study.py (7). No src file is touched here.
  Pre-existing by the diff; not rerun on a main checkout.
- pytest offline suite: 1605 passed, 5 skipped, exit 0 (`check-pytest.log`).
- tests/unit/mcp/test_mcp_config.py: 3 failed with `.mcp.json` moved away (as on main), 3 passed
  with it.
