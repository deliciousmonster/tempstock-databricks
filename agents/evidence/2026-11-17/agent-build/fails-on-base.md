# Fails on base

The agent's test files copied into a detached worktree of `foundation` (6ff283f), run with the agent
venv's interpreter and `PYTHONPATH=<base>/src:<base>`, so `weather_signal` resolves to the base source.

    13 failed, 1 passed, 3 skipped, 23 errors (final tests; 11 failed before the trace-id and group-leader legs)

- 23 collection errors: `ModuleNotFoundError: No module named 'weather_signal.agent'`.
- 13 failed: the process tests, each at the worker's `python -m weather_signal.agent` (no module).
- 1 passed: `test_fake_cli_contract.py::test_initialize_keys`. It checks the fake CLI against the keys
  recorded from CLI 2.1.326 and imports no agent code; its sibling leg (connect with the agent's hook)
  fails on base. A harness self-check, so it can't fail on base; named here rather than forced.
- 3 skipped: the live gate (`WEATHER_SIGNAL_LIVE` unset) and `test_agent_identity` (no OAuth secret).

The first run of this check found a harness leak: the process tests passed on base (12 of them),
because the worker's env didn't carry `PYTHONPATH`, so its `python -m weather_signal.agent` imported the
branch through the venv's editable install. The harness now passes `PYTHONPATH` through; the counts
above are after that fix.
