# Relay moved to weather-signal-agent, 2026-11-29

Owner ruling: "Move the relay to the agent" (decisions.md, 2026-11-29).

## State before (read and measured, 2:15 pm MST)

- `~/Library/LaunchAgents/dev.weather-signal.agent.plist` (before.plist, installed 2026-11-24):
  `WEATHER_SIGNAL_PROFILE=weather-signal-agent` but `CREW_DATABRICKS_PROFILE=weather-signal`. The
  source is `src/weather_signal/agent/launchd.py`, which hard-coded `GATEWAY_PROFILE =
  "weather-signal"`; bootstrap's `agent` phase runs its `install`.
- The relay is the model provider service `workspace.default.weather_signal_agent` (relayed
  Anthropic config), made by hand on 2026-11-17; no code creates it or grants on it.
- weather-signal-agent: USE CATALOG on `workspace` directly (setup.grants), USE SCHEMA on
  `workspace.default` only through the users group, nothing on the service.
- crewkit's preflight as weather-signal-agent: token ok, service GET 403, models GET 200, so the
  hour would have gone `direct_fallback` (`databricks_gateway_auth`) on that profile.
- `system.ai_gateway.usage`: the 12:46 pm and 1:46 pm MST hours relayed as requester_type USER,
  the owner.

## Least privilege

EXECUTE on the model provider service is the caller privilege Databricks documents for model
services, with USE CATALOG and USE SCHEMA. The agent already had the latter two, so EXECUTE alone
was added (grants.md). Measured after it: service GET 200, models GET 200 as the agent.

Coded in `src/weather_signal/deploy/agent.py`: `grant_relay` adds EXECUTE when the agent lacks it
(`grants update`, add only); `done` is false until it holds and the plist relays as the agent;
the phase stops with exit 2 if USE CATALOG or USE SCHEMA no longer reach the agent, and grants
neither. Nothing on `workspace.default` was granted; the users group's CREATE stays revoked.

## Config change

`launchd.environment` sets `CREW_DATABRICKS_PROFILE` to the install `--profile`, so the hour has
one identity. Reinstalled by the documented command, run from the main checkout's `.venv-connect`
python with the branch's `src` on PYTHONPATH (ProgramArguments unchanged):
`python -m weather_signal.agent install --profile weather-signal-agent --schema-prefix dev_ --yes`,
which ran `launchctl bootout` then `bootstrap` on `dev.weather-signal.agent` only. The diff of
before.plist and after.plist is that one string.

## Proof

- Direct call, 2:25 pm MST: one Haiku turn through crewkit `connect` with
  `CREW_DATABRICKS_PROFILE=weather-signal-agent`: route databricks-gateway, reply "relayed",
  is_error False, 9.4 s wall. `system.ai_gateway.usage`: two rows at 21:25:14Z, requester the
  agent's application id, requester_type SERVICE_PRINCIPAL, auth_mode OAUTH, status 200.
- Hourly run, 2:40 pm MST (as_of 21:30Z): `connected route=databricks-gateway` at 2:45:47 pm,
  outcome ok, no fallback, launchd last exit code 0 (run-log.txt). No `weather-signal` profile
  load anywhere in the hour; the 1:40 pm hour loaded it at connect.
- Usage rows, read by the Lead at 3:20 pm MST with the owner's profile (`system.ai_gateway.usage`, grouped by minute): 12:46-12:47 pm USER 4, 1:46 pm USER 4, then 2:25 pm SERVICE_PRINCIPAL 2 and 2:45-2:46 pm SERVICE_PRINCIPAL 4, every one from 1d4f74a4 (the agent), status 200. Five calls at 1:16 pm came from a different principal, 3a05c6c9…, not the agent and not identified. weather-signal-reader cannot read this table (no USE SCHEMA on system.ai_gateway), as intended.

## Checks

Offline suite (`pytest -m "not integration and not live"`): 1660 passed, 6 skipped. ruff 4 errors
and mypy 11 errors in 4 files, all in files this change doesn't touch, the same counts as main.
Not run: `tests/process` (needs the agent extra in the worktree venv) and the live tests.

## Open

- Tracing timed out this hour (`tracing off for this run: TimeoutError`); the hour still ran ok.
  The log has 38 such lines, including the 12:46 pm hour before the change, so it predates it.
- The service itself is still made by hand; a new workspace repeats it before bootstrap.
