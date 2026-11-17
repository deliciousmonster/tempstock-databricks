---
slug: crewkit-agent-sdk-auth
target: crewkit
task: design
track: products
written: 2026-11-17
status: design, no code
repository: ~/Developer/crews/crewkit
base: 50bc13b (tag v0.14.1, main), read 2026-11-17
release: 0.15.0, one release
python: ">=3.11 (crewkit's floor); the new extra pulls claude-agent-sdk>=0.2.183, which bundles Claude Code 2.1.326"
inputs:
  - state/decisions.md, 2026-11-17: "Both, subscription here"; "crewkit should manage the key or subscription choice/config"
  - targets/weather-signal/products/agent/review-design.md ("crewkit contract", C1 to C7)
  - targets/weather-signal/products/agent/repro-round1.md (C1 to C7 reproduced)
  - targets/weather-signal/products/agent/framing.md (F-a, F-b)
  - targets/weather-signal/products/agent/review-design-r2.md, repro-round2.md (M2, should_fix 1 and 10)
  - targets/weather-signal/products/agent/scratch/ (spike, run-*.log) and scratch/probe2/out.txt
caller: targets/weather-signal/products/agent/plan.md
context_brief: none written for this slug
layers:
  - name: unit
    path: "tests/test_agent_sdk_unit.py"
  - name: process
    path: "tests/test_agent_sdk_process.py"
  - name: live
    path: "tests/test_agent_sdk_live.py"
tests:
  - {name: tests/test_agent_sdk_unit.py, ci: [macos-local]}
  - {name: tests/test_agent_sdk_process.py, ci: [macos-local]}
  - {name: tests/test_agent_sdk_live.py, ci: [macos-local]}
---

# crewkit 0.15.0: one gated entry to the Claude Agent SDK

crewkit gains a module, `crewkit.agent_sdk`, with one function a caller uses:
`connect(options, ...)`, an async context manager that resolves the backend the way
`crewkit.llm.backend()` does, reduces the process environment to an allowlist, hands an API key to
the Claude Code child and to nothing else, starts the SDK client, asks the CLI who it is, and yields
the client only when the answer matches the resolved backend. Every refusal is an ordinary exception
carrying a verdict, so the caller can still write its own record of the run. The weather-signal
agent is the first caller; it owns its tools, prompt and hooks, and owns none of the auth logic.

This replaces the shelved `crewkit-plan-langchain`. Nothing from that design is reused: not its
`crewkit.plan` split, not its fake `claude` binaries, not its release number's contents. Its finding
of a v0.14.1 defect (a `Session` pooled after the `_unread` retry) stays open and unfixed here.

## The invariant

**A prompt leaves through `connect` only when the CLI's own account report matches the backend
crewkit resolved, in both directions, and only after that check.** `plan` admits only the Claude
subscription sign-in; `api` admits only an `ANTHROPIC_API_KEY` the caller's run supplied. Missing,
malformed, unexpected or late answers refuse. The client object does not reach the caller before the
check passes, so no caller code path can send a frame first. What the gate measures is the report; that the
account billed is the account reported is expected, not measured, and overage is off on the owner's
sign-in, so an over-limit hour's billing has not been seen (review r2 sf4).

Two supporting rules:

- **The key reaches only the child.** In `api`, the key is read at the point of use, refused when
  empty, removed from `os.environ` if it was there, and passed through `ClaudeAgentOptions.env`,
  which the SDK merges into the child's environment only (`subprocess_cli.py`, `connect`, read at
  claude-agent-sdk 0.2.183).
- **The child's inherited environment is an allowlist.** The SDK merges `options.env` over
  `os.environ` and cannot delete a variable, so `connect` reduces `os.environ` itself, before the
  client starts, to named variables. A redirected route (`ANTHROPIC_BASE_URL`) looks like the
  subscription to the gate (reviewer, measured), so the environment is the only defence against it.

## What was measured (2026-11-17, this Mac, zero prompts unless stated)

From the agent spike (`targets/weather-signal/products/agent/scratch/run-*.log`), the review and its
repro, and `scratch/probe2/out.txt` for this design. Every probe below is
`ClaudeSDKClient.get_server_info()` with no prompt, under `env -i HOME USER LOGNAME PATH TMPDIR`,
CLI 2.1.326. `email` and `organization` values are never recorded.

| Route | `account` keys and values | Source |
|---|---|---|
| clean (subscription sign-in) | `apiProvider: firstParty`, `subscriptionType: <plan name>`, `email`, `organization` | spike, probe2 |
| `ANTHROPIC_API_KEY=<dummy>` in the parent | `apiKeySource: ANTHROPIC_API_KEY`, `apiProvider: firstParty`, `tokenSource: claude.ai` | spike, probe2 |
| the same key through `options.env` only | identical to the parent route | probe2 |
| `ANTHROPIC_API_KEY=` (empty) | identical to clean: an empty key is the subscription | spike, probe2 |
| `ANTHROPIC_AUTH_TOKEN=dummy` | `apiProvider: firstParty`, `tokenSource: ANTHROPIC_AUTH_TOKEN` | probe2 |
| key and token together | `apiKeySource: ANTHROPIC_API_KEY`, `apiProvider: firstParty`, `tokenSource: ANTHROPIC_AUTH_TOKEN` | probe2 |
| `CLAUDE_CODE_USE_BEDROCK=1` | `apiProvider: bedrock` only | spike, probe2 |
| `CLAUDE_CODE_USE_VERTEX=1` | `apiProvider: vertex` only | probe2 |
| `CLAUDE_CODE_USE_FOUNDRY=1` | `apiProvider: foundry` only | probe2 |
| `CLAUDE_CODE_USE_ANTHROPIC_AWS=1` | `apiProvider: anthropicAws` only | probe2 |
| `CLAUDE_CONFIG_DIR=<empty dir>` | `apiProvider`, `tokenSource`, no `subscriptionType` | reviewer |
| no sign-in (fresh empty `HOME`), key through `options.env` | `apiKeySource: ANTHROPIC_API_KEY`, `apiProvider: firstParty`, `tokenSource: "none"` | review r2 (4 of 4), repro r2 (3 of 3) |
| no sign-in (fresh empty `HOME`), no key | `apiProvider: firstParty`, `tokenSource: "none"` | review r2, repro r2 |
| `ANTHROPIC_BASE_URL=http://127.0.0.1:9` | identical to clean | reviewer |

On this Mac, an API key run still reports `tokenSource: claude.ai`, because the sign-in exists and
the key takes precedence over it. On a machine with no sign-in, `tokenSource` is present with the
string `"none"`; round 2 expected it absent and its `api` rule refused the shape (repro r2, M2).

`get_server_info()` also carries a top-level `auth_conflict` (probe3, 2 of 2 each route, zero
prompts): absent on the subscription route, and under a key on this signed-in Mac an object
`{api_key_source: "ANTHROPIC_API_KEY", token_source: <9-character string>}`, with the CLI warning on
stderr that the key takes precedence over the claude.ai login. Not probed on a machine with no
sign-in, where there is no login to conflict with. The init frame is read only after a prompt is sent (repro C4: 15 s of
`receive_messages()` after `get_server_info()` yielded 0 frames), so it can't gate.

Read from crewkit at `50bc13b`: `llm.backend()` returns a string and raises `SystemExit` on a bad
`CREW_LLM_BACKEND`; `auto` returns `api` whenever `ANTHROPIC_API_KEY` is set or the key file exists
(repro C1); `plan_llm._env()` removes two names and forwards the rest (repro C2); `llm()` writes the
key file's stripped text into `os.environ`, and a whitespace-only file yields `''` (repro C5). There
is no CI workflow; every leg is local darwin (`targets/crewkit/AGENTS.md`).

## The contract

```python
# crewkit/agent_sdk.py; imports claude_agent_sdk only inside connect()
Backend = Literal["plan", "api"]

@dataclass(frozen=True)
class Verdict:
    backend: Backend
    allowed: bool
    reason: str                 # "ok" or a refusal code below
    cli_version: str | None
    api_provider: str | None
    subscription: str | None    # the plan name; never email or organization

class AgentSdkError(Exception):        # never SystemExit; carries no key and no argv
    reason: str
    verdict: Verdict | None
class Refused(AgentSdkError): ...      # policy: the run must not reach the model
class Unavailable(AgentSdkError): ...  # the CLI did not answer in time, or exited

def resolve(key_file: Path | None) -> Backend                     # raises Refused("backend_invalid")
def check(account: object, backend: Backend, cli_version: object) -> Verdict  # pure, total

@asynccontextmanager
async def connect(options: ClaudeAgentOptions, *, key_file: Path | None = None,
                  keep_env: Sequence[str] = (), timeout_s: float = 30.0
                  ) -> AsyncIterator[tuple[ClaudeSDKClient, Verdict]]: ...
```

`connect`, in order. Each step either passes or raises before the next:

1. **Resolve.** `CREW_LLM_BACKEND` in `auto|api|plan`, with `auto` meaning what it means in
   `backend()` today: `api` when a key is set or filed, else `plan`. A bad value is
   `Refused("backend_invalid")`. `llm.backend()` keeps its `SystemExit` for the CLI and the CrewAI
   path; both now call one pure `_pick(asked, key_present)`, so they cannot disagree. `auto` keeps
   its silent switch, which a scheduled caller must not rely on: the weather-signal plist pins
   `CREW_LLM_BACKEND=plan`, and `test_resolve` records the hazard.
2. **Options.** Refuse (`Refused("options_unsafe:<field>")`) unless `options.tools` is a list (a
   preset or `None` brings back the built-ins), `setting_sources == []`, `strict_mcp_config` is true,
   `permission_mode == "dontAsk"`, `options.env` names nothing on the forbidden list, and, in `api`,
   `max_budget_usd` is set. The caller owns its tools, prompt, hooks and `allowed_tools`; crewkit
   owns these five refusals and their test.
3. **Key (api only).** From `ANTHROPIC_API_KEY` if set, else `key_file.read_text()`, stripped. Empty
   or whitespace is `Refused("empty_key")`; neither present is `Refused("no_key")`. A read error is
   `Refused("key_unreadable")` with the errno name only.
4. **Environment.** `os.environ` is reduced to `HOME`, `USER`, `LOGNAME`, `PATH`, `TMPDIR`, `LANG`,
   `TZ` and the caller's `keep_env`. A `keep_env` name on the forbidden list is
   `Refused("keep_env_forbidden:<name>")`. Forbidden: any name starting `ANTHROPIC_`, `CLAUDE`,
   `AWS_`, `CLOUD_ML_`, `GOOGLE_`, `GCLOUD_`, `VERTEX_`, `AZURE_`; `HTTP_PROXY`, `HTTPS_PROXY`,
   `ALL_PROXY` in either case; `NODE_OPTIONS`, `NODE_EXTRA_CA_CERTS`. The reduction is the point of
   the call and is not undone: a process that calls `connect` is single purpose, and Databricks
   Connect or MLflow get what they need through `keep_env` (`DATABRICKS_CONFIG_PROFILE`).
5. **Child env.** `options` is copied with `env` set to `{"CLAUDE_CODE_SKIP_PROMPT_HISTORY": "1"}`
   plus, in `api`, `{"ANTHROPIC_API_KEY": key}`. The variable keeps the run's transcript out of
   `~/.claude/projects/` (the SDK's sessions page, as the framing review read it; not measured,
   since a connect alone writes no transcript either way, probe2 `new_files 0`).
6. **Start.** `ClaudeSDKClient(options).connect()` under `anyio.fail_after(timeout_s)`. Timeout is
   `Unavailable("connect_timeout")`; `CLINotFoundError`, `CLIConnectionError` and `ProcessError`
   are `Unavailable("cli_failed:<class>")`.
7. **Gate.** `get_server_info()` under the same bound, then
   `check(info.get("account"), backend, info.get("claude_code_version"))`. Not allowed: disconnect,
   raise `Refused(verdict.reason, verdict)`. A timeout here is `Unavailable("gate_timeout")` and
   sends nothing.
8. **Yield** `(client, verdict)`. On exit, `interrupt()` bounded at 5 s, then `disconnect()`, both
   in `finally`. The reviewer measured the pair close a timed-out turn in 0.71 s against 5.53 s for
   `disconnect()` alone (one run each).

`check` is total: any input returns a `Verdict`, nothing raises. Its rules, matched on the exact key
set so a CLI that adds or drops a key refuses until the shape is recorded:

| Backend | Allowed only when | Refusal codes |
|---|---|---|
| `plan` | keys exactly `{apiProvider, email, organization, subscriptionType}`; `apiProvider == "firstParty"`; `subscriptionType` a non-empty string; no top-level `auth_conflict` | `account_missing`, `account_shape`, `provider:<value>`, `not_subscription`, `api_key_present`, `token_present`, `auth_conflict` |
| `api` | keys exactly `{apiKeySource, apiProvider}` or `{apiKeySource, apiProvider, tokenSource}`; `apiKeySource == "ANTHROPIC_API_KEY"`; `apiProvider == "firstParty"`; `tokenSource`, if present, one of `"claude.ai"` (signed-in machine) or `"none"` (no sign-in) | `account_missing`, `account_shape`, `provider:<value>`, `subscription_in_api_mode`, `token_present` |

The no-sign-in shape without a key, `{apiProvider, tokenSource: "none"}`, refuses in `plan` on
`account_shape` (no `subscriptionType`) and in `api` on `account_shape` (no `apiKeySource`). A bearer
token reports `tokenSource: ANTHROPIC_AUTH_TOKEN` and refuses in both. `auth_conflict` is a second,
independent `plan` discriminator: a key that slipped past the env reduction shows there even if the
account block changed shape. In `api` it is recorded in the verdict and not gated, since on a machine
with no sign-in it is expected absent, not measured.
| either | `cli_version` a non-empty string | `cli_version_unknown` |

The `account` block is not in the SDK's documented contract: the Python reference describes
`get_server_info()` as initialization info "including available commands and output styles". So the
gate is tied to the CLI that produced the shapes three ways: the exact-key-set rule turns a changed
shape into a refusal, the verdict records `cli_version` for the caller's run log, and the recorded
fixtures live under `tests/fixtures/accounts/2.1.326/`, re-recorded by the live test on a CLI bump.
A version allowlist was weighed and set aside: the SDK ships the CLI often, and a release of crewkit
per CLI patch would gate nothing the shape rule doesn't.

## Failure semantics

"Unknown" is a timeout, an exception or an answer that can't be read. It never sends a prompt.

| # | Act | Yes | No | Unknown | Mechanism |
|---|---|---|---|---|---|
| K1 | `CREW_LLM_BACKEND` valid | resolve | `Refused("backend_invalid")` | n/a | `_pick`, pure |
| K2 | Options safe | continue | `Refused("options_unsafe:...")` | n/a | five field checks |
| K3 | Key present and non-empty (api) | continue | `Refused("no_key" / "empty_key")` | read error: `Refused("key_unreadable")` | read at use, stripped |
| K4 | `keep_env` names allowed | reduce env | `Refused("keep_env_forbidden:...")` | n/a | forbidden list, written apart from the allowlist |
| K5 | CLI starts and answers initialize | continue | exits: `Unavailable("cli_failed:...")` | timeout: `Unavailable("connect_timeout")`, child disconnected | `fail_after`, SDK close |
| K6 | Account matches backend | yield | `Refused(verdict)`, disconnected, no user frame sent | timeout: `Unavailable("gate_timeout")` | `check`, exact shape |
| K7 | Close | n/a | n/a | `interrupt` or `disconnect` exceeds its bound: give up, leave the child to the SDK's `atexit` reaper and stdin EOF (spike: child gone within 1 s of interpreter exit, every exit path) | bounded `finally` |

`connect` writes no file, logs no key, and passes no argv of its own beyond what the SDK builds from
`options`. It removes nothing but environment variables of its own process.

## Alternatives considered

- **Do less: a pure `check()` and an env helper, the caller wires them.** Smaller, and the caller can
  then send a prompt before calling `check` (review C4). Rejected for the invariant; `check` stays
  public for tests and for callers on the `claude -p` path.
- **A `cli_path` shim that execs the bundled CLI with `env -i`.** Leaves `os.environ` alone, so
  Databricks and MLflow keep everything. It adds an executable crewkit must find and keep in step
  with the SDK's bundled path, and it leaves a key exported in the shell sitting in the parent for
  every library to read. Rejected; `keep_env` covers what the caller needs.
- **Gate on the init frame's `apiKeySource`.** Arrives after the prompt, and reads `none` for a
  bearer token, Bedrock and Vertex (spike). Rejected.
- **Make `auto` never pick `api` for scheduled runs.** A fourth mode would change a public variable's
  meaning for the crews' CrewAI path; pinning `plan` in the caller is one line and testable there.
- **Fold into `plan_llm`.** That module drives `claude -p` for CrewAI and imports CrewAI; the SDK
  path shares only `_pick` and the forbidden list with it.
- **A Databricks secret scope as a key source.** The framing review names it as the route to a
  Lakeflow job. Not built: `key_file` takes any path, and a secret-scope reader belongs to the caller
  that runs in Databricks.

## What this does not do

- It does not fix `plan_llm._env()`'s two-name blocklist on the `claude -p` path; the crews' CrewAI
  runs keep today's behaviour. That is a separate change, named here so a reader doesn't assume it.
- It does not make subscription use of the SDK permitted by Anthropic's terms. The overview's note
  reads: "Unless previously approved, Anthropic does not allow third party developers to offer
  claude.ai login or rate limits for their products, including agents built on the Claude Agent SDK.
  Use the API key authentication methods described in the Quickstart instead."
  (https://code.claude.com/docs/en/agent-sdk/overview, read 2026-11-17), and SDK use is governed by
  the Commercial Terms. The owner chose "Both, subscription here".
- No Bedrock, Vertex, Foundry or Claude Platform on AWS backend; all four refuse in both modes.
- No spend accounting beyond requiring `max_budget_usd` in `api`.
- It does not detect a route redirected by something outside the environment (a system proxy, a
  hosts entry).
- crewkit stays private until the owner names the visibility change; a reviewer who clones
  weather-signal can't install this until then.

## Tests

Tests are `unittest`, as the suite is. No CI exists; every leg is local darwin, and the folder says
"placed on the leg, not run in CI" for each. The unit file imports no SDK and runs in the core suite
(`uv run python -m unittest discover -s tests`). The process file needs the new extra
(`uv run --extra agent-sdk python -m unittest tests.test_agent_sdk_process`) and uses a fake CLI
passed as `cli_path`: a script of about 30 lines written for this suite (the reviewer's 16-line
`scratch/repro/fakecli.py` shows the protocol) that answers initialize with the account JSON named
by `FAKE_ACCOUNT` and with `hook_on_failure_supported: true`, which the real CLI 2.1.326 reports and
without which a caller's `HookMatcher(on_failure="block")` fails the connect with
`CLIConnectionError` (review r2 sf1), writes every frame it receives and its own environment's names to `FAKE_LOG`, and
can hang or exit on cue. The live file runs only with `CREWKIT_LIVE=1`, sends no prompt, and spends
nothing. Each test fails on `50bc13b` because `crewkit.agent_sdk` doesn't exist.

| Test | Layer | Mechanism | Mutation that must fail it |
|---|---|---|---|
| `test_resolve` | unit | `auto` with an env key gives `api`, with a key file gives `api` (the hazard, recorded); pinned `plan` with both gives `plan`; `backend()` and `resolve()` agree on every pair | ignore the pin in `_pick` |
| `test_resolve_error` | unit | a bad value raises `Refused`, an `Exception`; `except Exception` in the test catches it | raise `SystemExit` as `backend()` does |
| `test_check_plan` | unit | every recorded 2.1.326 fixture: only the subscription shape allows; API key, bearer, key and token, Bedrock, Vertex, Foundry, Claude Platform on AWS, empty config dir all refuse with their codes; the no-sign-in shapes, with and without a key, refuse on `account_shape`; the subscription shape with an `auth_conflict` beside it refuses `auth_conflict`; `None`, `{}`, a list, `subscriptionType: ""` and one unknown extra key refuse | test `apiProvider == "firstParty"` alone; match keys as a subset; drop the `auth_conflict` check |
| `test_check_api` | unit | the API key shape with no `tokenSource`, with `tokenSource: claude.ai` and with `tokenSource: "none"` (the no-sign-in fixture from repro r2) allows; the subscription shape refuses with `subscription_in_api_mode`; key and token refuses `token_present`; `tokenSource: ""` and `tokenSource: "None"` refuse | round 2's rule, `"claude.ai"` only (the no-sign-in fixture fails); accept the subscription shape in `api`; accept any `tokenSource` |
| `test_fake_contract` | process | the fake's initialize answer holds every key, other than `account`, that a recorded 2.1.326 answer holds and the SDK reads, `hook_on_failure_supported: true` among them; a connect with an `on_failure="block"` hook succeeds against it | drop `hook_on_failure_supported` from the fake (the connect fails with `CLIConnectionError`, so the gate tests would pass on the wrong error) |
| `test_check_version` | unit | `cli_version` `None`, `""` or an int refuses; the verdict carries the string | default a missing version to `"unknown"` and allow |
| `test_child_env` | unit | `os.environ` loaded from a recorded name list (every variable name of a configured interactive shell on this Mac, plus every provider name in the quickstart): after the reduction, the names left equal a literal expected set written in the test, not computed from the module | today's `_env()` blocklist; drop `CLAUDE_CONFIG_DIR` by adding it to the allowlist |
| `test_keep_env_forbidden` | unit | `keep_env=["ANTHROPIC_BASE_URL"]`, `["CLAUDE_CONFIG_DIR"]`, `["HTTPS_PROXY"]` each refuse | drop the `keep_env` check |
| `test_key_handoff` | unit | api with a key file: `os.environ` has no `ANTHROPIC_API_KEY` after, `options.env` has it; with the key exported: removed from `os.environ`; whitespace-only file and `ANTHROPIC_API_KEY=""` refuse `empty_key` | write the key into `os.environ` as `llm()` does; drop the empty check |
| `test_options_refused` | unit | each of the five unsafe fields refuses with its field name | drop the `setting_sources` check; drop the `max_budget_usd` check in `api` |
| `test_errors_redacted` | unit | no refusal's `str()`, `repr()` or `verdict` contains the key, `email` or `organization` | put the account dict in the message |
| `test_gate_before_prompt` | process | fake returns the bearer shape: `connect` raises `Refused("token_present")`, the caller's body never runs, `FAKE_LOG` holds no `user` frame | yield the client before `check` |
| `test_gate_reverse` | process | `api` backend, fake returns the subscription shape: refused, no `user` frame | drop the `api` direction in `check` |
| `test_child_sees_allowlist` | process | `plan`, parent env seeded with the recorded names: the fake's environment holds the allowlist, `CLAUDE_CODE_SKIP_PROMPT_HISTORY`, and the SDK's own `CLAUDE_CODE_ENTRYPOINT`, `CLAUDE_AGENT_SDK_VERSION` and session-state variable, nothing else; in `api` also the key, which the parent no longer holds | skip the reduction; omit the skip-history variable |
| `test_connect_timeout` | process | fake never answers initialize, `timeout_s=1`: `Unavailable("connect_timeout")` within 7 s; `pgrep -P <own pid>` inside the live process shows no child | remove `fail_after` |
| `test_cli_exits` | process | fake exits 1 at initialize, and is SIGKILLed after initialize: `Unavailable("cli_failed:ProcessError")` or `...CLIConnectionError`, never a bare SDK exception | let `ProcessError` escape |
| `test_live_account` | live | real bundled CLI, zero prompts: `plan` allows; `api` with a dummy key in `options.env` allows on shape (the key is never used); the observed shapes equal the recorded fixtures for this CLI version, else the test fails and prints the re-record command | loosen the exact key-set rule (the live shapes stop being compared) |

The control: build the wheel, install it in a scratch venv with the extra, run the suite against the
installed package, then apply each mutation as a patch, record which test went red, and revert,
under `targets/crewkit/evidence/<date>/crewkit-agent-sdk-auth/`.

## Verification, as commands

    cd ~/Developer/crews/crewkit   # in a worktree off 50bc13b, branch crewkit-agent-sdk-auth
    uv sync --locked --all-extras
    uv run python -m unittest discover -s tests
    uv run --extra agent-sdk python -m unittest tests.test_agent_sdk_unit tests.test_agent_sdk_process
    CREWKIT_LIVE=1 uv run --extra agent-sdk python -m unittest tests.test_agent_sdk_live   # zero prompts
    uv build && uv run --isolated --with dist/crewkit-0.15.0-py3-none-any.whl --with claude-agent-sdk python -c "import crewkit.agent_sdk"
    uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir . --base 50bc13b

Release (version bump to 0.15.0, tag, push through `scripts/push.sh`) is an outbound act that waits
on the owner's word.

## Design note for the product

`crewkit.agent_sdk.connect` is how a crew's program reaches Claude through the Agent SDK. It picks the
backend the crew is configured for, runs the Claude Code child in a minimal environment, gives an API
key to that child alone, and asks the child which account it is about to bill before any prompt
leaves. If the answer isn't the backend that was chosen, the call refuses with a reason the program
can log, and nothing is sent.

## README paragraph, in Anthropic's terms

> crewkit runs the Agent SDK on one of two credentials. `CREW_LLM_BACKEND=api` uses an Anthropic API
> key, the authentication the Agent SDK documents for anything you deploy. `CREW_LLM_BACKEND=plan`
> uses the Claude subscription Claude Code is signed in to on your own machine, for local runs only.
> `auto` takes the key when one is set and the subscription otherwise; scheduled jobs should pin one.
> Either way, crewkit checks which account the CLI reports before sending a prompt and refuses on a
> mismatch.

## Item map

| Id | Source | Change | Test (mutation) |
|---|---|---|---|
| C1 | review, reproduced | `auto` kept, hazard recorded; caller pins `plan`; `_pick` shared by `backend()` and `resolve()` | `test_resolve` (ignore the pin) |
| C2 | review, reproduced | allowlist reduction of `os.environ` with `keep_env`; forbidden list including `CLAUDE_CONFIG_DIR`, `ANTHROPIC_BASE_URL`, proxies | `test_child_env` (today's blocklist); `test_keep_env_forbidden`; `test_child_sees_allowlist` (skip the reduction) |
| C3 | review, reproduced | `check()` returns a `Verdict`, exact key sets, both directions, total | `test_check_plan` (provider alone; subset match); `test_check_api` (subscription accepted in `api`) |
| M2 (r2) | review r2, reproduced | `api` admits `tokenSource: "none"`; the no-sign-in shapes recorded as fixtures; `plan` still refuses the no-sign-in shape on `account_shape` | `test_check_api` (round 2's `"claude.ai"`-only rule); `test_check_plan` (no-sign-in fixture) |
| r2 sf1 | review r2 | fake CLI reports `hook_on_failure_supported: true`; its initialize keys pinned to a recorded answer | `test_fake_contract` (drop the field) |
| r2 sf10 | review r2 | top-level `auth_conflict` refused in `plan`, recorded in `api` (probe3: absent on the subscription, present under a key) | `test_check_plan` (drop the check) |
| r2 sf4 | review r2 | the invariant's billing half marked expected: overage is off on the owner's sign-in, so what an over-limit hour bills is unmeasured | none: a claim corrected |
| C4 | review, reproduced | client yielded only after the gate; init frame named detect-only | `test_gate_before_prompt` (yield before `check`); `test_gate_reverse` |
| C5 | review, reproduced | key read at use, empty refused, removed from `os.environ`, handed through `options.env` | `test_key_handoff` (write into `os.environ`; drop empty check) |
| C6 | review, reproduced | SDK path exists as `connect`; crewkit owns the five isolation refusals, the caller owns its options; every error an `Exception` | `test_options_refused`; `test_resolve_error` (`SystemExit`); `test_cli_exits` |
| C7 | review, reproduced | `cli_version` in every verdict, refusal when unknown; fixtures per version; live re-record test | `test_check_version`; `test_live_account` (loosen the shape rule) |
| must_fix 5 | agent review, reproduced | the `api` path is designed and gated; empty key refused | `test_check_api`; `test_key_handoff` |
| framing F-a | agent framing | invariant restated (r3: the measured account report; billing expected); `account` marked undocumented; full note quoted | `test_live_account` |
| framing F-b | agent framing | one narrow call; key child-only; secret scope named as the move path, not built; README paragraph; visibility named as a dependency | `test_key_handoff` |
| framing F-c | agent framing | `CLAUDE_CODE_SKIP_PROMPT_HISTORY` set in the child env | `test_child_sees_allowlist` (omit it) |
| framing F-d | agent framing | `max_budget_usd` required in `api` | `test_options_refused` (drop the check) |
| sf3 | agent review | not in crewkit: keychain and launchd stay with the caller | none here |
