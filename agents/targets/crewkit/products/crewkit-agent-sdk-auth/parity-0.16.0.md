---
slug: crewkit-agent-sdk-auth
task: parity_review
release: 0.16.0
branch: agent-sdk at 6a480b4 (`~/Developer/crews/crewkit-agent-sdk`); round 1 read 258ef9b
base: v0.15.0 (annotated tag 7d5b7d5 on 423704f, main)
parityPatchId: 494757509b49856e012590a6ccbce3988e1aa320
reviewed: 2026-11-17, round 2
reviewer: maintainer proxy, Claude (Opus family). The branch's author is presumably the same family. No second opinion ran; the brief allowed nothing outbound.
---

# Parity review, 0.16.0: crewkit-agent-sdk-auth

## Round 2: 6a480b4

Round 2 reads 6a480b4, amended from 258ef9b, against v0.15.0 on a fresh detached clone
(`<scratchpad>/parity-0160/c2`); the worktree is clean. `parityPatchId` above is
`git diff v0.15.0...HEAD | git patch-id --stable` at 6a480b4; round 1's
`bd83fd3b085236f3c6f0065e9ebf493e685714de` (258ef9b) is stale. Between the two tips only
`pyproject.toml`, `uv.lock` and `tests/test_databricks_gateway_unit.py` change. `src/` is
byte-identical to 9746392's, so the 45-mutation control and the live runs there still cover the code.

| Run, measured on darwin | Result |
|---|---|
| `uv lock --check` | agrees; the lock gains `anyio` under `databricks` and both `>=4.5` specifiers, no version moves |
| `unittest discover -s tests`, 3.11.17, both extras | 267 OK, 24 skipped |
| Same, 3.11.17, core only | 267 OK, 39 skipped |
| `gates all`, `test-layers` (3 layers), `fails-on-base` (5 files, base exit 2, head exit 0), all `--base v0.15.0` | pass |
| Wheel installed with `crewkit[databricks]` only, `preflight()` on a missing profile | reaches the token step: `DatabricksGatewayUnavailable databricks_gateway_token` (round 1: `ModuleNotFoundError: anyio`) |
| `databricks` extra without anyio, `test_extras_carry_anyio` | red |

The record's `parity-0.16.0/*.log` agree.

| Change | State on 6a480b4 |
|---|---|
| 1 `pyproject.toml` | done: `anyio>=4.5` in `agent-sdk` and `databricks`, relocked; `test_extras_carry_anyio` reads `pyproject.toml` and skips outside the source tree, which is right for a metadata check |
| 2 Commit body | done: the extras and why anyio 4.0 fails; `plan` for the user's own machine with the README's note; `route_not_built:api`; the token readable by the same user for the child's life; the CrewAI path and `llm.backend()` ignore the route; live tests only under `CREWKIT_LIVE=1`, no prompt; the five files that fail on v0.15.0 (fails-on-base confirms) |
| 3 The record | done: plan lines 211, 476, 594, 672, 804 and 807 say `ApiClient` never passes `debug_headers` at 0.167.0, keep the rejection on the retry budget and the gateway header, and rename the mutation for crewkit's own GET |

Author and committer `deliciousmonster <2762604+deliciousmonster@users.noreply.github.com>`,
committed `2026-11-17T21:56:37Z`; no trailer. Parity item 8 moves to met, and item 7's extras
sentence is now true. Outside this release stays as round 1 wrote it.

## Round 1: 258ef9b

Round 1 reads 258ef9b against v0.15.0 on a fresh detached clone
(`<scratchpad>/parity-0160/c`, `git clone --no-hardlinks`, tags fetched from the worktree). The
worktree was not touched. `parityPatchId` is the first field of
`git diff v0.15.0...HEAD | git patch-id --stable` at 258ef9b. The folder holds no `check.json`, so
the id is recorded here only. `agent-sdk` sits directly on 423704f, so the diff is 0.16.0's alone.
No Claude or Databricks call was made; the one network read was PyPI's JSON API.

## What ran here (measured on darwin, 2026-11-17, load average 10 to 13, a peer's Databricks integration test running)

| Run | Result |
|---|---|
| `uv lock --check` | lock agrees with `pyproject.toml` |
| `unittest discover -s tests`, 3.11.17 (crewkit's floor), both new extras | 266 OK, 24 skipped (CrewAI's) |
| Same, 3.11.17, core only (`claude_agent_sdk` absent) | 266 OK, 39 skipped; `test_agent_sdk_unit` runs its 10 tests without the extra |
| `gates all --profile python --base v0.15.0` | pass |
| `python tests/test_agent_sdk_process.py` as a script | runs; every new file ends on the `__main__` block |
| Wheel built, installed with `crewkit[databricks]` only, `preflight()` called | `ModuleNotFoundError: No module named 'anyio'` (change 1) |
| `anyio` 4.0.0 and 4.1.0, `to_thread.run_sync` signature | `abandon_on_cancel` absent in 4.0.0, present in 4.1.0 |
| PyPI: `claude-agent-sdk` 0.2.183, `databricks-sdk` 0.167.0, `mcp` 1.23.0 | both SDKs `requires_python >=3.10`; the SDK needs `anyio>=4.0.0`, `mcp>=1.23` needs `anyio>=4.5`; SDK wheels for macOS arm64 and x86_64, manylinux aarch64 and x86_64, win_amd64, and an sdist |
| The plan's own redaction mutation, the two GETs through the Databricks SDK's `ApiClient` | `test_databricks_redaction` stays green (Departure 2) |
| 10 mutations of my own (below) | 7 red; 3 leave their target test green, each named below |

The record's logs agree and were read, not rerun: `v0.15.0/checks.log` (lock, `gates all`,
test-layers, fails-on-base on all five files at 258ef9b) and `mutations.log` (45 of 45 red on
9746392). `git diff 9746392 258ef9b` touches only `README.md` and `tests/test_spec.py`, both
v0.15.0's own amendment, so the control and the live runs on 9746392 still cover `src/`.

### Mutations sampled here

Each a text edit in the scratch clone, run with the named test files on 3.11.17, then reverted. None
is among the record's 45. Log: `<scratchpad>/parity-0160/mut.log`.

| Mutation | Red |
|---|---|
| `plan` rule without the `tokenSource` check | `test_check_plan` |
| `forbidden()` matches proxy names case-sensitively | `test_keep_env_forbidden` (lowercase `https_proxy`) |
| `connect` no longer calls `check_keep_env` | `test_databricks_child_env` |
| models GET without the service header | `test_databricks_preflight` |
| `cli_version` check dropped | `test_check_version` |
| token TTL test with its sign flipped | `test_databricks_token` |
| 5xx mapped to `databricks_gateway_service_unknown` | `test_databricks_preflight` |
| plan's `api_client` mutation, real `ApiClient` | redaction leg green; `test_databricks_preflight` errors only on the stand-in's extra `/.well-known` GET |
| `asked = True` in `connect` | none: equivalent in outcome. Under `auto`, no key refuses `plan_not_pinned` first, and a key gives `api`, which then refuses `route_not_built:api` in place of `route_needs_backend`. Only the code differs |
| `_close` never calls `interrupt()` | none: no test pins the interrupt step; the plan names none (K7 rests on the reviewer's one measured run) |

## The Engineer's three departures

**`api_key_present` for the no-sign-in key shape in `plan`.** Accepted. `_plan_reason` reads
`apiKeySource` before the key set, so `{apiKeySource, apiProvider, tokenSource: "none"}` refuses as
`api_key_present`, a code the plan's rule table already lists for `plan`, and the more exact of the
two. The invariant is unchanged: the shape refuses. `test_agent_sdk_unit.py:116` pins the code per
fixture, so a reorder that changed it would go red. The plan's test-table row for `test_check_plan`
still says "refuse on `account_shape`" for both no-sign-in shapes; Build records the departure, and
that is enough for the record.

**The redaction mutation standing in for the Databricks SDK client.** Not accepted as written,
though nothing on the branch changes. The plan rejects `WorkspaceClient(...).api_client.do` because,
read at databricks-sdk 0.167.0, request headers reach its round-trip log and `_unknown_error` when
`DATABRICKS_DEBUG_HEADERS` is set. At 0.167.0 that switch never reaches the client:
`databricks/sdk/core.py`, `ApiClient.__init__`, builds `_BaseClient` without `debug_headers`, so it
takes `_BaseClient`'s default `False`, and `_Parser` gets the same `False`. `Config` reads
`DATABRICKS_DEBUG_HEADERS` into `cfg.debug_headers`, which nothing on the `ApiClient` path consumes.
Measured: with the two GETs rewritten through a real `ApiClient` and the variable set, the root
logger at DEBUG logged each `GET <path>` line with no header and no canary, and
`test_databricks_redaction` passed. So the named mutation would not have gone red, and the stand-in
the Engineer wrote (a header logged at DEBUG) models a leak the SDK does not have on this path at
this version. The test still guards crewkit's own code against logging the headers, which is worth
keeping. The rejection of `api_client` still stands on the plan's other grounds: GET retries up to
`retry_timeout_seconds` (300 s) against the 10 s bound, and a gateway token header the client treats
as any other. Change 3 corrects the record.

**`connect` taking six parameters.** Accepted. The plan's contract names all six, so this departs
from the linter's default, not from the plan. crewkit configures no ruff and no `PLR0913`; at
258ef9b eleven other functions in `src/crewkit/` take six or seven (`plan_llm.call`,
`install._place`, `update.check` among them). Folding `key_file`, `keep_env` and `timeout_s` into an
options object would add a type for one caller.

## Parity items

| # | Item | State | Source |
|---|---|---|---|
| 1 | `context.md` names the notes of touched and sibling directories | not met, recorded: no `context.md` for this slug; the plan's item map (framing parity 1) leaves a context brief to the Lead and the framing reviews read crewkit at 50bc13b directly. The siblings that matter are named in the plan: `llm.backend()`, `plan_llm._env()` | plan, Item map |
| 2 | Invariant stated, a named test enforces it | met: no prompt before the account check, both directions; `test_gate_before_prompt`, `test_gate_reverse`, `test_gate_none`, `test_databricks_key_shape`, each asserting no `user` frame | tests; `mutations.log` |
| 3 | Unknown authorizes no destructive act | met: every unknown refuses or raises before a prompt; `check` is total; the preflight's timeouts and 5xx are `databricks_gateway_unreachable` before any spawn (`test_databricks_before_spawn`); the token never enters an exception's chain (`_token` raises outside its `except`) | source; runs above |
| 4 | Upstream's primitive reused | met for crewkit's own: `_pick` and `key_present` shared by `llm.backend()` and `resolve()`, pinned by `test_pick_is_shared`. For the Databricks SDK: `Config.authenticate()` reused; `ApiClient` rejected on a premise that does not hold at 0.167.0 (Departure 2, change 3) | `llm.py`; SDK source |
| 5 | Test layers fit, a test exercises the mechanism | met: unit for `_pick`, `check`, the reduction; process against a fake CLI through the real SDK for the gate, the window and the child's environment; live with zero prompts against the bundled CLI. 52 of 55 mutations red across the record and this round; of the three green, one is equivalent, one pins an untested close step, and one is the plan's own redaction mutation (Departure 2) | logs; tables above |
| 6 | Every CI leg collects the tests, each leg ran or is named | met for the documented leg: no CI, local darwin, measured here on 3.11.17 with and without the extras, recorded on 3.14t and 3.13. `discover -s tests` collects all five new files. No Linux or Windows leg: the SDK ships wheels for both, not run there. Live ran once at the build, zero prompts | runs above; `checks.log` |
| 7 | Design note where the target keeps notes | met: README "The Agent SDK path", with the module rows, the extras paragraph, `CREW_LLM_ROUTE`, and Anthropic's note quoted in full with `plan` scoped to the user's own machine. The extras sentence is wrong for `crewkit[databricks]` alone (change 1) | diff |
| 8 | Alternatives and limits written for the maintainer | added, with a gap: README carries the subscription scope, the same-user token exposure, `ug claude` as the documented client and the CrewAI path ignoring the route. The commit body carries none of the limits (change 2) | `git log -1 258ef9b` |
| 9 | Target's published review checks applied | not applicable: crewkit publishes none, and no `targets/crewkit/UPSTREAM-PRACTICE.md` exists | target folder |
| 10 | Built-artifact control, every leg run | met: 45 of 45 mutations red against the installed wheel on 9746392, whose `src/` equals 258ef9b's; the new tests against the wheel in a 3.12 venv, 25 passed, 2 live skipped | `mutations.log`; plan Build |

## Release shape against crewkit's history

- **Scope.** 29 files, 1,738 insertions, 10 deletions: two new modules, `llm.py` (`key_present`,
  `_pick`; `backend()` keeps its `SystemExit` and its three values), five test files, two shared
  fixtures, the fake CLI, eleven account fixtures and `initialize.json` under
  `tests/fixtures/accounts/2.1.326/`, two Databricks bodies with every string value replaced,
  README, `pyproject.toml`, `uv.lock`. Nothing outside the plan's Build list. A scan of the diff
  for home paths, the owner's names, the workspace host, the real service names and token shapes
  found none.
- **Version and lock.** 0.15.0 to 0.16.0 in both. The lock adds `claude-agent-sdk` 0.2.183,
  `databricks-sdk` 0.167.0 and their dependencies, and `provides-extras` gains `agent-sdk` and
  `databricks`. Newest tag `v0.15.0`.
- **Extras and floor.** Both pins admit 3.11 (PyPI). `agent-sdk` declares `anyio>=4`, but
  `databricks_gateway` calls `to_thread.run_sync(..., abandon_on_cancel=True)`, which anyio 4.0.0
  lacks (measured). Under `agent-sdk` the SDK's `mcp>=1.23` already forces `anyio>=4.5`, so that
  floor is wrong but cannot resolve wrong. Under `databricks` alone anyio is not installed at all
  (change 1).
- **Author.** Author and committer `deliciousmonster <2762604+deliciousmonster@users.noreply.github.com>`,
  authored `2026-11-17T20:47:57Z`, committed `21:38:20Z` at the rebase, the row
  `targets/crewkit/AGENTS.md` names.
- **Trailer.** None, under the crew's rule.
- **Message.** Title in crewkit's `crewkit X.Y.Z:` form. The body says what `connect` does, the
  route, the extras and that `llm.backend()` is unchanged. It omits what 0.15.0's body was held to
  (change 2).
- **README.** `CREW_LLM_ROUTE` is documented with its pairing, the two `CREW_DATABRICKS_*`
  variables, the install line `crewkit[agent-sdk,databricks]`, the before-the-prompt
  `DatabricksGatewayUnavailable` and `route="direct"`. The subscription note is quoted in full and
  matches the plan's text from code.claude.com/docs/en/agent-sdk/overview. Code spans render; no
  nested backticks.

## Changes

1. **`pyproject.toml`.** Add anyio to the `databricks` extra and raise both floors to what the code
   calls: `databricks = ["databricks-sdk==0.167.0", "anyio>=4.5"]` and `anyio>=4.5` in
   `agent-sdk`. 4.1 is the true floor for `abandon_on_cancel`; 4.5 matches what `mcp` already
   forces, so the lock does not move. Relock with `uv lock`, rerun `uv lock --check`, and repeat the
   wheel check above (`crewkit[databricks]` alone, `preflight()` reaches the token step). This
   changes the diff, so `parityPatchId` goes stale; the gates rerun on the amended commit, and no
   source changes, so the control stands.
2. **Commit body.** Add, in 423704f's manner: that `plan` is for the user's own use on their own
   machine, with the README carrying Anthropic's note; that `api` on `databricks-gateway` refuses
   `route_not_built:api`; that the Databricks token sits in the child's environment, readable by
   the same user's processes for the child's life; that the CrewAI path (`plan_llm._env()`'s
   two-name blocklist) and `llm.backend()` ignore the route and are unchanged; that the live tests
   run only under `CREWKIT_LIVE=1` and send no prompt; and the five test files that fail on v0.15.0
   (fails-on-base confirms). The body is outside the patch id.
3. **The record, not the branch.** In the plan's Alternatives entry for the Databricks SDK client,
   the r5 sf2 and K3 rows, and Build's departure line: at 0.167.0 `ApiClient` never passes
   `debug_headers`, so `DATABRICKS_DEBUG_HEADERS` does not put headers in its log or errors on that
   path, and the plan's named mutation leaves `test_databricks_redaction` green (measured here).
   Keep the rejection on the retry budget and on keeping the gateway header in crewkit's own
   twenty lines; rename the mutation for what it guards, a header logged at DEBUG by crewkit's own
   GET. The test's `DATABRICKS_DEBUG_HEADERS` setting is inert at this version and can stay as a
   guard against a later SDK.

## Outside this release

- `urllib` follows a 3xx and copies every request header but `Content-Length` and `Content-Type`
  to the new URL (`urllib/request.py`, `HTTPRedirectHandler.redirect_request`, read at 3.11.17, not
  run), so a profile host that redirected to another host would receive the token. The host is the
  user's own `~/.databrickscfg` entry. A no-redirect opener would close it; worth a line in What
  this does not do.
- `CREW_DATABRICKS_SERVICE` goes into the URL path unencoded and into `ANTHROPIC_CUSTOM_HEADERS`
  unchecked, so a value with `/` reaches another path and one with a newline adds a header line.
  It is the user's own variable; a check against `<catalog>.<schema>.<name>` would refuse it early.
- No test pins `interrupt()` before `disconnect()` on close (mutation above). The plan's
  0.71 s against 5.53 s is one measured run each.
- `route_needs_backend` is reachable only through `resolve_route` called directly; through
  `connect`, `auto` refuses first as `plan_not_pinned` or `route_not_built:api`.

Verdict: ready
