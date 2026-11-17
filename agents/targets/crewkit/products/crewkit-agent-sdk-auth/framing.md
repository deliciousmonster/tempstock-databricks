---
slug: crewkit-agent-sdk-auth
task: framing_review
reviewed: plan.md as of 2026-11-17
base: crewkit 50bc13b (tag v0.14.1)
sdk_read: claude-agent-sdk 0.2.183 (bundled CLI 2.1.326), installed copy under targets/weather-signal/products/agent/scratch/.venv
reviewer: maintainer proxy, Claude (Opus family); the plan's author is presumably the same family. No second opinion ran: the brief allowed nothing outbound.
---

# Framing review: crewkit-agent-sdk-auth

Read without a `context.md` (the plan's front matter says none was written) and without a
`targets/crewkit/UPSTREAM-PRACTICE.md`, which does not exist. Parity item 1 is therefore unmet, and
this review read crewkit's sources directly in its place: `README.md`, `src/crewkit/llm.py`,
`src/crewkit/plan_llm.py`, `tests/test_crewkit.py`, `scripts/push.sh` and `pyproject.toml` at
`50bc13b`, and the two crews' `pyproject.toml`, `uv.lock` and callers.

## Premise

The premise holds. crewkit's README sells "a choice between an Anthropic API key and the Claude plan
Claude Code is signed in to", and the Agent SDK is a second way to reach that choice; the module
belongs in crewkit rather than in each caller. Gating on the CLI's account report before the client
reaches the caller is the right shape, and the measured route table is the evidence a maintainer
would want.

## Fit with the backend contract and the crews that pin it

- `llm.backend()` (`src/crewkit/llm.py`, `backend`, at `50bc13b`) takes the key when
  `ANTHROPIC_API_KEY` is truthy or `key_file.exists()`, and raises `SystemExit` otherwise on a bad
  value. A shared `_pick(asked, key_present)` keeps that only if `key_present` keeps both quirks: an
  empty `ANTHROPIC_API_KEY=""` counts as absent (plan), and a whitespace-only key file counts as
  present (api). The second means `resolve()` picks `api` and step 3 then refuses `empty_key`; that is
  correct, but `test_resolve` lists neither pair, and "agree on every pair" needs them named.
- developercrew calls nothing from `crewkit.llm` directly (its `crew.py` passes `KEY_FILE` into
  `CrewConfig`); employmentcrew's `main.py` calls `backend(ec.config.key_file)`. Both pin
  `v0.14.1` by tag in `[tool.uv.sources]` and lock `50bc13b`, so nothing moves until each bumps. With
  `_pick` preserving the two quirks above, a bump changes no behaviour on their CrewAI paths. Read
  from source, not run.
- crewkit's own `Backend` tests sit under `@needs_run` (`tests/test_crewkit.py`), so `backend()`
  is only exercised with the `run` extra today. The plan's unit file puts the `_pick` parity test in
  the core suite, which is an improvement.

## Undocumented fields and how the gate degrades

The plan says the `account` block "is not in the SDK's documented contract", citing only the Python
reference. That is half right. The TypeScript reference documents the same initialize response:
`SDKControlInitializeResponse` carries `account: AccountInfo` and `claude_code_version?: string`, and
`AccountInfo` is `{ email?, organization?, subscriptionType?, tokenSource?, apiKeySource? }`, every
field optional (code.claude.com/docs/en/agent-sdk/typescript, "SDKControlInitializeResponse" and
"AccountInfo", read 2026-11-17). The Python reference documents `get_server_info()` only as "the
server's initialization info, including available commands and output styles" and documents no
account field (code.claude.com/docs/en/agent-sdk/python, read 2026-11-17).

So four of the five keys the gate matches are documented, and the one it leans on hardest for the
provider routes, `apiProvider`, is not. `ApiKeySource` is documented with ten values, `"none"` among
them, so the `api` rule's literal `"ANTHROPIC_API_KEY"` is a documented value.

Degradation, read from the plan: the exact-key-set rule fails closed on any change, including a
documented optional key appearing or `apiProvider` disappearing. Failing closed is right. Two gaps:

- A refusal on `account_shape` tells the operator nothing about what changed. The verdict can carry
  the observed key names, sorted, never values; that is what a public user would paste into an issue.
- The extra's floor `claude-agent-sdk>=0.2.183` lets a fresh install resolve an SDK whose bundled
  CLI the fixtures never saw. PyPI's newest release is 0.2.183, uploaded 2026-11-16 (registry queried
  2026-11-17), so today the floor and the pin coincide; the next release breaks that. crewkit already
  pins its other extra exactly (`crewai[anthropic]==1.15.28`), and the fixtures are keyed to
  `2.1.326`, so the extra should pin `==0.2.183` and move with each re-record.

`get_server_info()` does no I/O. In 0.2.183 it returns `getattr(self._query,
"_initialization_result", None)` (`claude_agent_sdk/client.py`, `ClaudeSDKClient.get_server_info`),
stored by `Query.initialize` during `connect()`. Step 7's "under the same bound" and K6's
`Unavailable("gate_timeout")` describe a wait that cannot happen and a code no test can reach. The
real unknown at step 7 is a `None` return, which `check(None, ...)` already refuses as
`account_missing`. The initialize wait itself is bounded inside the SDK by
`CLAUDE_CODE_STREAM_CLOSE_TIMEOUT`, floor 60 s (`client.py`, `_connect_inner`), so the plan's 30 s
`fail_after` is the one that fires; that is fine and worth one line.

## Holes in the isolation the plan claims

The plan calls the environment "the only defence" against a redirected route, since
`ANTHROPIC_BASE_URL` reads as the subscription (reviewer, measured). Three other routes reach the
child's configuration without passing through `os.environ`:

- `ClaudeAgentOptions.settings` becomes `--settings` (`subprocess_cli.py`, `_build_command`), and
  `setting_sources=[]` does not suppress a flag-supplied file. Settings carry an `env` block that
  Claude Code copies into its environment (code.claude.com/docs/en/env-vars, "In settings files"),
  and `ANTHROPIC_BASE_URL` is not among the variables a settings `env` is barred from setting
  (code.claude.com/docs/en/settings-reference, "Variables Claude Code ignores in env", which bars
  only project and local settings). Settings can also name an `apiKeyHelper`. Expected, not
  measured. `extra_args` reaches the same flag. Step 2 checks five fields and neither of these.
- Managed settings on the machine apply whatever `setting_sources` says, with the same `env` block.
  crewkit cannot refuse them; "What this does not do" should name them beside the system proxy.
- Anthropic profiles and federation credentials: an active profile in `~/.config/anthropic` with
  `oidc_federation` ranks above `/login` (code.claude.com/docs/en/authentication, "Authentication
  precedence"). It is a file under the kept `HOME`, not a variable, so the reduction misses it, and
  its account shape is unprobed. Expected to fail the exact-key rule, not measured; a probe row and a
  "does not do" line are cheap.

`CLAUDE_CODE_OAUTH_TOKEN`, `ANTHROPIC_PROFILE` and the federation variables fall under the
`CLAUDE` and `ANTHROPIC_` prefixes, so the forbidden list already covers them.

## The irrevocable reduction, and an alternative not weighed

Step 4 empties `os.environ` for the rest of the process. `llm()` already writes into `os.environ`,
so mutating it has precedent in crewkit, but a library call that strips every variable a caller did
not name is a large side effect for a public package, and "a process that calls `connect` is single
purpose" is a rule crewkit would be imposing on every caller.

The SDK snapshots `os.environ` once, at spawn, inside `SubprocessCLITransport.connect`
(`inherited_env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}`). That allows a third
option the alternatives do not list: reduce `os.environ` for the span of `client.connect()` only,
restore everything except `ANTHROPIC_API_KEY` afterwards, and keep the key out of the parent for
good. The plan's stated reason against leaving `os.environ` alone, a shell-exported key readable by
every library, is met by removing that one name. The clause against it is threads: another thread
reading the environment during the window sees the reduced set. Weigh it with that clause, then
choose; either answer is defensible, but the plan should show it was weighed.

## Extra and dependency shape

- `claude-agent-sdk` requires Python `>=3.10` and pulls `anyio`, `jsonschema`, `mcp>=1.23,<3` and
  `sniffio` (its 0.2.183 `METADATA`). crewkit's lock already resolves `mcp` 1.28.1 and `anyio`
  4.15.1 for the `run` extra, inside the SDK's ranges, so a joint lock is expected to resolve; not
  run. Importing `claude_agent_sdk` only inside `connect()` keeps the core at `pyyaml`, matching the
  README's "The `run` extra" contract.
- `connect` uses `anyio.fail_after` directly; anyio arrives through the SDK, which is acceptable
  inside the extra, but the extra should name `anyio` itself if crewkit calls it.
- The verification's install check, `--with dist/crewkit-0.15.0-...whl --with claude-agent-sdk`,
  installs the SDK beside the wheel and so never exercises the extra's declaration. It should install
  `crewkit[agent-sdk]` from the wheel.

## Tests

- `tests/test_agent_sdk_process.py` and `tests/test_agent_sdk_live.py` sit under `tests/`, which
  `python -m unittest discover -s tests` imports in the core suite. Without the extra, an import of
  `claude_agent_sdk` at module level errors the core run. They need the guard
  `tests/test_crewkit.py` already uses for CrewAI: catch `ModuleNotFoundError` for that package only
  and `skipIf`.
- `test_options_refused` and `test_key_handoff` need a `ClaudeAgentOptions` and an `options.env` on
  the copy; the unit file "imports no SDK". Say which: a stand-in dataclass with the same field names
  (and a process-layer test that the real class still has them), or move both to the process file.
- `test_child_env` loads "every variable name of a configured interactive shell on this Mac". That
  fixture publishes the owner's tool and employer names the day crewkit goes public. Use a written
  list of representative names instead.
- K6's `gate_timeout` has no test and cannot have one (above). Drop the code or replace it with the
  `None` case.
- Add a test per hole closed in step 2: `settings` set, `extra_args` naming `settings`; mutation:
  drop the check.
- Every leg is local darwin and no CI exists, which the plan states. Parity item 6 is met by naming
  it.

## What a public reader would trip on

- Anthropic's note, which the plan quotes, reads: "Unless previously approved, Anthropic does not
  allow third party developers to offer claude.ai login or rate limits for their products, including
  agents built on the Claude Agent SDK." A public crewkit whose `connect` has a `plan` mode exists to
  run the Agent SDK on a claude.ai login. The owner chose "Both, subscription here" for his own
  runs; publishing that mode is a separate decision, and it is the owner's before the visibility
  change, not the engineer's.
- `auto` silently picks the subscription when no key is set. For a stranger with Claude Code signed
  in, the first `connect` bills their plan without their saying so. Inside `connect`, refusing an
  unpinned backend (`Refused("backend_unpinned")`) turns C1's hazard into a refusal in crewkit rather
  than a line in one caller's plist, and `backend()` keeps `auto` for the CrewAI path, so the crews do
  not change. `_pick` is still shared.
- The design note and item map cite `targets/weather-signal/...` logs, probes and reviews that are not
  in the repository. The note that ships has to stand on what ships: the fixtures, the tests and the
  docs it quotes.
- Fixture and test names carrying "Claude Ultra" or the owner's account are fine only as redacted
  values; the plan already records no `email` or `organization`.
- `scripts/push.sh` exits unless the repository is private. It will need changing at the visibility
  change, outside this slug.

## Parity items a plan can meet

| Item | State | Source |
|---|---|---|
| 1 context.md | not met: none written | plan front matter |
| 2 invariant and its test | met: `test_gate_before_prompt`, `test_gate_reverse` | plan, Tests |
| 3 unknown authorizes nothing | met in intent; `gate_timeout` row is unreachable, `None` is the real unknown | `ClaudeSDKClient.get_server_info` |
| 4 upstream primitive weighed | partly: `llm.backend()` reused through `_pick`; the documented `AccountInfo` type not cited; scoped env reduction not weighed | TS reference; `subprocess_cli.py` |
| 5 layers fit | met, with the skip guard and the stand-in options added | `tests/test_crewkit.py` pattern |
| 6 legs named | met: local darwin only, no CI | `targets/crewkit/AGENTS.md` |
| 7 design note | present; must not cite unshipped evidence | plan, Design note |
| 8 alternatives and limits | met, plus the three additions below | plan |

## Changes

1. Cite the TypeScript reference's `SDKControlInitializeResponse` and `AccountInfo` as the documented
   contract; mark `apiProvider` alone as undocumented, and say the exact-key rule refuses when the CLI
   adds a documented optional key or drops `apiProvider`.
2. Carry the observed account key names (sorted, no values) and `cli_version` in an `account_shape`
   refusal, with a test that no value appears.
3. Pin the extra to `claude-agent-sdk==0.2.183`, as `run` pins CrewAI, and name `anyio` if crewkit
   calls it; widen the pin only with a re-recorded fixture set.
4. Remove `gate_timeout` from step 7 and K6; record `get_server_info()` as a cached read and the
   `None` return as `account_missing`, with a fixture for it.
5. Add `settings` (must be `None`) and `extra_args` (must be empty, or an allowlist without
   `settings`) to step 2's refusals, each with a test and a mutation; name managed settings and
   Anthropic profile files under "What this does not do", and add a probe row for an active
   `oidc_federation` profile or say it was not probed.
6. Weigh a reduction scoped to `client.connect()`, restoring all but the key, against the permanent
   one, with the thread clause, in Alternatives.
7. Name the `ANTHROPIC_API_KEY=""` and whitespace-only key file pairs in `test_resolve`.
8. Guard the process and live files with a `ModuleNotFoundError` skip for `claude_agent_sdk` so the
   core suite stays green without the extra; state how the unit file builds options without the SDK.
9. Replace the recorded shell-name fixture with a written list.
10. Change the install check to install `crewkit[agent-sdk]` from the built wheel.
11. Refuse an unpinned backend in `connect` (`backend_unpinned`), leaving `backend()`'s `auto`
    unchanged, or record why not.
12. Put the publication of `plan` mode to the owner as a decision before crewkit goes public, quoting
    the overview's note; until then the README paragraph says `plan` runs on the user's own sign-in
    for their own runs and quotes the note in full.
13. Cite `CLAUDE_CODE_SKIP_PROMPT_HISTORY` to code.claude.com/docs/en/env-vars, which documents it as
    skipping prompt history and transcripts, instead of the sessions page as another review read it.

Pages read 2026-11-17: code.claude.com/docs/en/agent-sdk/overview, /agent-sdk/quickstart,
/agent-sdk/python, /agent-sdk/typescript, /authentication, /env-vars, /settings-reference;
pypi.org/pypi/claude-agent-sdk/json.

designVerdict was not written: the folder holds no `check.json`, and the brief named only this file.

Verdict: revise
