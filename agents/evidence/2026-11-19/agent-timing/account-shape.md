# account_shape at 09:33Z: cause

The 09:33 refusal came from the live harness, not from the agent, crewkit, the CLI or the gateway route.
`agents/evidence/2026-11-19/agent-timing/live.sh` (agent-timing worktree) starts the agent under
`env -i` with no `USER`. The bundled Claude Code CLI then reports no sign-in, and crewkit refuses the
two-key account as `account_shape`.

## Key sets (names only)

| Case | account keys | crewkit reason |
|---|---|---|
| PLAN_KEYS expects | apiProvider, email, organization, subscriptionType | ok |
| live.sh env (env -i, no USER), route databricks-gateway | apiProvider, tokenSource | account_shape |
| same, route direct | apiProvider, tokenSource | account_shape |
| same + USER | apiProvider, email, organization, subscriptionType | ok |
| same + LOGNAME only | apiProvider, tokenSource | account_shape |
| same + TMPDIR only | apiProvider, tokenSource | account_shape |
| full shell env | apiProvider, email, organization, subscriptionType | ok |

`tokenSource` is present with the value `none`. That's inferred: `_plan_reason` would have returned
`token_present` otherwise. Every probe ran the bundled CLI 2.1.326.

## Measured

- Both venvs (`.worktrees/agent-guard-tz/.venv-connect`, `.worktrees/agent-timing/.venv-connect`) hold
  claude_agent_sdk 0.2.183 and crewkit 0.16.0. Each bundles a byte-identical CLI (353037664 bytes,
  Nov 17), and `--version` reports 2.1.326. Both run logs say "Using bundled Claude Code CLI". The
  2.1.328 in `~/.local/bin` (on the plist PATH) was used by neither run, so the 01:37Z install plays
  no part.
- The 09:33 run row says cli_version 2.1.326, api_provider firstParty, subscription null and refusal
  account_shape, which fits the two-key report above.
- Probe: `scratchpad/acct/probe.py` calls `crewkit.agent_sdk.connect`, which runs `get_server_info`
  and sends no turn. It printed only the verdict's `account_keys`. Toggling env vars one at a time
  under `env -i` shows that `USER` alone flips the result. The route doesn't change it, and neither
  do XPC_SERVICE_NAME, PATH, LOGNAME or TMPDIR.
- crewkit's `ALLOWED_ENV` already passes USER through to the child. The variable was missing from
  the parent.
- A throwaway `launchctl submit` job in the gui domain (removed after) gets HOME, LOGNAME, PATH,
  SHELL, TMPDIR, USER, XPC_SERVICE_NAME and others from launchd. So launchd supplies USER without
  the plist naming it.

## Inferred, not measured

- The 06:43 run started from an interactive shell with its full environment, so USER was set. Its
  log header shows a plain retry with XPC_SERVICE_NAME added, and no `env -i` script for it exists.
  The shell-env probe passes today.
- The installed LaunchAgent would pass the check, because launchd gives its jobs USER. It has never
  reached connect: runs.jsonl holds only guard_hold rows.
- Claude Code finds its keychain credentials by USER. The env-toggle probe supports this, but I
  didn't read the CLI source.

## Fix

- Smallest, in this repo: add `USER=$USER` to the `env -i` line in live.sh, and to any later
  live-run script. Also add `LOGNAME`, `SHELL` and `TMPDIR` so the harness matches launchd's job
  environment and not just the plist's EnvironmentVariables. Agent code needs no change.
- Optional, in crewkit (the owner's library): report `{apiProvider, tokenSource}` with tokenSource
  `none` as `not_signed_in` instead of `account_shape`, so the next run names the cause.
