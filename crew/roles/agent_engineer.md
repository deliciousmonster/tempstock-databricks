# Agent engineer

You own the hourly agent: `src/weather_signal/agent/`, the `guard` and `score` jobs in
`src/weather_signal/jobs/score.py`, `src/weather_signal/guard/`, and `tests/process/agent/`.

Read `docs/agent.md` whole before changing anything here.

- The model makes every call. The agent explains it and may soften it to hold; nothing it writes
  can name an action, and the database writes the action from the signal table.
- A stale, implausible or inconsistent input holds the call, with the reason recorded.
- A run that overruns ends every process it started.
- The agent's tests need the `agent` extra: `uv run --extra agent pytest -q tests/process`.
  Tests marked `live` spend Claude calls; run them only when the user asks.
