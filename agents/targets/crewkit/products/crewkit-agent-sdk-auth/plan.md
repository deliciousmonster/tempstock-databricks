---
slug: crewkit-agent-sdk-auth
target: crewkit
task: design
track: products
round: 6
written: 2026-11-17
previous: scratch/plan-r5.md (round 5)
status: built, local commit 6a480b4 on branch agent-sdk (on tag v0.15.0, amended at parity 0.16.0), untagged and unpushed
repository: ~/Developer/crews/crewkit
base: 50bc13b (tag v0.14.1, main), read 2026-11-17
release: 0.16.0, one release (0.14.2 and 0.15.0 went to crewkit-usage-hook; see Release)
branch: agent-sdk, worktree ~/Developer/crews/crewkit-agent-sdk, on 423704f (tag v0.15.0)
python: ">=3.11 (crewkit's floor); the agent-sdk extra pins claude-agent-sdk==0.2.183, which bundles Claude Code 2.1.326, and names anyio>=4.5; the databricks extra pins databricks-sdk==0.167.0, the version measured, and names anyio>=4.5"
inputs:
  - 'state/decisions.md, 2026-11-17: "Both, subscription here"; "crewkit should manage the key or subscription choice/config"'
  - targets/weather-signal/products/agent/review-design.md ("crewkit contract", C1 to C7)
  - targets/weather-signal/products/agent/repro-round1.md (C1 to C7 reproduced)
  - targets/weather-signal/products/agent/framing.md (F-a, F-b)
  - targets/weather-signal/products/agent/review-design-r2.md, repro-round2.md (M2, should_fix 1 and 10)
  - targets/weather-signal/products/agent/review-design-r3.md, repro-round3.md (must_fix 2)
  - targets/crewkit/products/crewkit-agent-sdk-auth/framing.md (changes 1 to 13)
  - 'state/decisions.md, 2026-11-17: "Ship it, opt-in, with the note"'
  - targets/weather-signal/products/agent/scratch/ (spike, run-*.log) and scratch/probe2/out.txt
  - 'state/decisions.md, 2026-11-17: "Gateway first, direct fallback" (Unity Gateway route)'
  - targets/weather-signal/products/gateway-probe/findings.md (provider service, one Haiku call, usage row)
  - targets/weather-signal/products/agent/scratch/r5/ (round 5 gateway probes, zero and two Haiku calls)
  - targets/weather-signal/products/agent/review-design-r5.md, repro-round5.md (must_fix 2, should_fix 1 and 2)
  - targets/crewkit/products/crewkit-agent-sdk-auth/framing-r2.md (K1 to K4)
  - 'state/decisions.md, 2026-11-17: "Fall back only before the prompt"; "Separate route setting"'
  - targets/weather-signal/products/agent/scratch/r6/out.md (round 6 probes: CLI retries, agent service, databricks-sdk read)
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
  - {name: tests/test_databricks_gateway_unit.py, ci: [macos-local]}
  - {name: tests/test_agent_sdk_process.py, ci: [macos-local]}
  - {name: tests/test_databricks_gateway_process.py, ci: [macos-local]}
  - {name: tests/test_agent_sdk_live.py, ci: [macos-local]}
---

# crewkit 0.16.0: one gated entry to the Claude Agent SDK

crewkit gains a module, `crewkit.agent_sdk`, with one function a caller uses:
`connect(options, ...)`, an async context manager that resolves the backend the way
`crewkit.llm.backend()` does, reduces the process environment to an allowlist, hands an API key to
the Claude Code child and to nothing else, starts the SDK client, asks the CLI who it is, and yields
the client only when the answer matches the resolved backend. Every refusal is an ordinary exception
carrying a verdict, so the caller can still write its own record of the run. The weather-signal
agent is the first caller; it owns its tools, prompt and hooks, and owns none of the auth logic.

Round 5 added the Databricks Unity AI Gateway as a third backend. Round 6 files it as what it is, a
route (framing r2 K1; owner, 2026-11-17, "Separate route setting"): `CREW_LLM_BACKEND` stays
`auto|api|plan` and still says who pays, and a new `CREW_LLM_ROUTE=direct|databricks-gateway` says
where the request goes. On `databricks-gateway` the same Claude sign-in is relayed through a Unity
Catalog model provider service, so each call also lands in the workspace's `system.ai_gateway.usage`
table. crewkit fetches the Databricks token, checks the provider service is in relayed mode and serves
models before any child starts, and raises `DatabricksGatewayUnavailable` when any of that fails. The
caller decides whether to go direct, and the owner's rule for the weather-signal agent is to do so only
then: once a prompt has gone to the gateway, its outcome stands (owner, 2026-11-17, "Fall back only
before the prompt"). So crewkit no longer classifies errors after the prompt; round 5's
`gateway_failure()` and its status list are gone (review r5 must_fix 2).

Every Databricks-only name says Databricks (framing r2 K2): the extra is `crewkit[databricks]`, the
variables `CREW_DATABRICKS_PROFILE` and `CREW_DATABRICKS_SERVICE`, the exception
`DatabricksGatewayUnavailable`, the codes `databricks_gateway_*`, and the preflight lives in its own
module, `crewkit.databricks_gateway`, so `crewkit.agent_sdk` reads as provider-neutral.

The subscription paths are opt-in: `connect` runs on the Claude sign-in only under an explicit
`CREW_LLM_BACKEND=plan`, on either route, and `auto` never picks it (owner, 2026-11-17, "Ship it,
opt-in, with the note"). The README quotes Anthropic's note in full and scopes `plan` to the user's
own use on their own machine, the gateway route included.

This replaces the shelved `crewkit-plan-langchain`. Nothing from that design is reused: not its
`crewkit.plan` split, not its fake `claude` binaries, not its release number's contents. Its finding
of a v0.14.1 defect (a `Session` pooled after the `_unread` retry) stays open and unfixed here.

## The invariant

**A prompt leaves through `connect` only when the CLI's own account report matches the backend
crewkit resolved, in both directions, and only after that check.** `plan` admits only the Claude
subscription sign-in; `api` admits only an `ANTHROPIC_API_KEY` the caller's run supplied. On the
`databricks-gateway` route, `plan` is admitted only after the named provider service has answered, in
the same `connect`, that it is in relayed mode and serves models to this token (step 3d). Missing,
malformed, unexpected or late answers refuse. The client object does not reach the caller before the
check passes, so no caller code path can send a frame first. What the gate measures is the report; that the
account billed is the account reported is expected, not measured, and overage is off on the owner's
sign-in, so an over-limit hour's billing has not been seen (review r2 sf4).

Three supporting rules:

- **The key reaches only the child.** In `api`, the key is read at the point of use, refused when
  empty, removed from `os.environ` if it was there, and passed through `ClaudeAgentOptions.env`,
  which the SDK merges into the child's environment only (`subprocess_cli.py`, `connect`, read at
  claude-agent-sdk 0.2.183).
- **The child's inherited environment is an allowlist.** The SDK merges `options.env` over
  `os.environ` and cannot delete a variable, and it snapshots `os.environ` once, at spawn, in
  `SubprocessCLITransport.connect` (read at 0.2.183). So `connect` reduces `os.environ` to named
  variables for the span of the SDK's `connect()` only, then restores every name except
  `ANTHROPIC_API_KEY`, which stays out of the parent for good. A redirected route (`ANTHROPIC_BASE_URL`) looks like the
  subscription to the gate (reviewer, measured), so the environment is the only defence against it.
- **The Databricks token reaches only the child, in one header.** On `databricks-gateway`, the token is fetched
  in-process at the point of use, held in a local, and placed in `options.env` as
  `ANTHROPIC_CUSTOM_HEADERS`; never in `os.environ`, argv, a file, a log line, an exception or the
  verdict. The base URL and the headers are built by crewkit alone; a caller can't pass either.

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

`get_server_info()` also carries a top-level `auth_conflict` (probe3, 2 of 2 each route; review r3
across six routes; zero prompts): absent for the subscription, an empty key, a bearer token alone and
a key on a fresh `HOME`; present, as `{api_key_source, token_source}`, only under a key on a signed-in
machine, where `account` already carries `apiKeySource`. It never appears on a route the exact-key
rule would admit in `plan`, so the gate does not read it (round 3 did, against a signature that
could not see it; repro r3 must_fix 2).

One unexplained result: repro r3's first key probe of a session returned the subscription shape, with
no `apiKeySource` and no `auth_conflict`; its two repeats returned the key shape (1 of 3, cause not
found). What the gate does with that answer, by backend:

- In `api` it refuses with `subscription_in_api_mode` before any prompt. That fails closed: the run
  loses its hour and bills nothing. `test_gate_reverse` pins it with the subscription fixture.
- In `plan` the key never reaches the child: it is out of the reduced environment, out of
  `options.env`, and `settings` and `extra_args` are refused (step 2). A misreport there would need a
  key arriving by a route crewkit doesn't control (managed settings, an Anthropic profile file) and
  the CLI reporting the subscription while using it. The gate can't see that case, so the defence is
  upstream of it: `test_child_sees_allowlist` asserts the fake child's environment holds no
  `ANTHROPIC_*` name in `plan`, and `test_options_refused` covers `settings` and `extra_args`.
  Whether a cold CLI can report the sign-in while a key is in its environment is not known; a live
  test that repeats the key probe from a cold start ten times is in `test_live_account`, and a
  subscription answer there fails the test. The init frame is read only after a prompt is sent (repro C4: 15 s of
`receive_messages()` after `get_server_info()` yielded 0 frames), so it can't gate.

Read from crewkit at `50bc13b`: `llm.backend()` returns a string and raises `SystemExit` on a bad
`CREW_LLM_BACKEND`; `auto` returns `api` whenever `ANTHROPIC_API_KEY` is set or the key file exists
(repro C1); `plan_llm._env()` removes two names and forwards the rest (repro C2); `llm()` writes the
key file's stripped text into `os.environ`, and a whitespace-only file yields `''` (repro C5). There
is no CI workflow; every leg is local darwin (`targets/crewkit/AGENTS.md`).

### Round 5: the gateway route (measured 2026-11-17, darwin, Python 3.12, databricks-sdk 0.167.0)

Scripts in `targets/weather-signal/products/agent/scratch/r5/`; each prints statuses, key names and
timings, never the token. The provider service is `workspace.default.claude_subscription`, created by
the gateway probe (`products/gateway-probe/findings.md`).

| Probe | Result | Script |
|---|---|---|
| token fetch, `Config(profile="weather-signal").authenticate()` | `auth_type` `databricks-cli` (the SDK runs `databricks auth token` and reads its stdout; the token never enters argv); `Authorization: Bearer <JWT>`; 1.37 s cold, 0.0 s cached | `tok.py` |
| token lifetime, read from the JWT's `exp` and `iat` | 3600 s lifetime; 3598 s left when read | `ttl.py` |
| `GET /api/2.1/unity-catalog/model-provider-services/<name>` | 200 in 0.77 s; `config.anthropic` holds `relayed: {}` and no `direct`; a name that doesn't exist gives 404 | `pre.py` |
| `GET /ai-gateway/anthropic/v1/models`, token plus `Databricks-Model-Provider-Service` | 200 in 0.65 s with a non-empty `data` for the real service; 200 with `data: []` for a service that doesn't exist; 401 for a bad token | `pre.py` |
| account report, zero prompts, gateway env in `options.env` only | exactly the subscription shape `{apiProvider: firstParty, email, organization, subscriptionType}`, no `auth_conflict`, identical to the direct route's | `info.py` |
| the same plus a dummy `ANTHROPIC_API_KEY` | the key shape `{apiKeySource, apiProvider, tokenSource}`, `auth_conflict` present | `info.py` |
| two Haiku turns on one SDK client through the gateway | connect 0.87 s; turn 1 1.39 s wall, turn 2 1.09 s wall, both `success` | `turn.py` (2 Haiku calls) |
| `ps -E -ww -p <pid>` and `ps eww -p <pid>` on the real CLI child with a canary in `ANTHROPIC_CUSTOM_HEADERS` | both show the canary; `ps -ww -o command=` does not (argv clean). Round 5's "did not appear" was wrong (review r5 should_fix 1, `r5rev/psenv.py`) | review r5 |

The provider-service endpoint, `/api/2.1/unity-catalog/model-provider-services`, and the
`config.anthropic.relayed` field are not in the Databricks pages read; the gateway probe found the
field from the API's error messages on create (findings, step 1). Both are undocumented, in the same
position as `apiProvider`: the `pre.py` bodies are kept as dated fixtures under
`tests/fixtures/databricks/2026-11-17/`, and a changed shape refuses
`databricks_gateway_not_relayed`, which the rule below already does (framing r2 K3).

So the account report can't tell the gateway route from the direct one; what makes a run `databricks-gateway`
is the environment crewkit built and the provider service's answer before the prompt. Whether the two
round 5 turns arrived at the gateway was not checked (their usage rows were not read); the probe's
`claude -p` call was, with `invocation_metadata.relayed = true`. The probe's 8.4 s for one call was a
cold `claude -p` with 22,036 cache-creation tokens and 1.8 s of API time; on a connected client a
gateway turn took 1.1 to 1.4 s here (n=2).

### Round 6 (`targets/weather-signal/products/agent/scratch/r6/out.md`; 1 Haiku call)

| Probe | Result |
|---|---|
| bundled CLI against a local server answering every request with 503, default retries | 11 attempts over about 180 s before a result (repro r5) |
| the same through the SDK, turn bound 20 s, then `interrupt()` and `disconnect()` | bound fired inside the backoff; `interrupt` 0.01 s, `disconnect` 0.55 s, child gone (n=1) |
| `CLAUDE_CODE_MAX_RETRIES=2` in the child env | `ResultMessage` with `api_error_status` 503 at 2.57 s (SDK); `claude -p` 503 at 4.9 s, 504 at 4.2 s; `=0` 503 at 2.7 s |
| `workspace.default.weather_signal_agent`, a relayed service for the weather-signal agent alone | created with the probe's body; one `claude -p` call through it, 3.93 s wall, 1.8 s API, rc 0 |
| `databricks-sdk` 0.167.0, read | GET retries run up to `retry_timeout_seconds`, default 300. Corrected at parity 0.16.0: `Config` reads `DATABRICKS_DEBUG_HEADERS` into `cfg.debug_headers`, but `ApiClient.__init__` builds `_BaseClient` without it, so on the `ApiClient` path no header reaches its log text or `_unknown_error` (measured by the parity review) |

## The contract

```python
# crewkit/agent_sdk.py; imports claude_agent_sdk only inside connect()
Backend = Literal["plan", "api"]                    # who pays: CREW_LLM_BACKEND, unchanged
Route = Literal["direct", "databricks-gateway"]     # where the request goes: CREW_LLM_ROUTE

@dataclass(frozen=True)
class Verdict:
    backend: Backend
    route: Route
    allowed: bool
    reason: str                 # "ok" or a refusal code below
    cli_version: str | None
    api_provider: str | None
    subscription: str | None    # the plan name; never email or organization
    account_keys: tuple[str, ...]  # sorted key names seen, never values; for account_shape reports
    databricks_service: str | None # the provider service on databricks-gateway; None otherwise

class AgentSdkError(Exception):        # never SystemExit; carries no key and no argv
    reason: str
    verdict: Verdict | None
class Refused(AgentSdkError): ...      # policy: the run must not reach the model
class Unavailable(AgentSdkError): ...  # the CLI did not answer in time, or exited

def resolve(key_file: Path | None, *, backend: Backend | None = None) -> Backend
    # Refused("backend_invalid" | "plan_not_pinned")
def resolve_route(backend: Backend, *, asked_backend: bool, route: Route | None = None) -> Route
    # Refused("route_invalid" | "route_needs_backend" | "route_not_built:api"
    #         | "databricks_gateway_unconfigured")
def check(account: object, backend: Backend, cli_version: object) -> Verdict  # pure, total

@asynccontextmanager
async def connect(options: ClaudeAgentOptions, *, key_file: Path | None = None,
                  keep_env: Sequence[str] = (), timeout_s: float = 30.0,
                  backend: Backend | None = None, route: Route | None = None,
                  ) -> AsyncIterator[tuple[ClaudeSDKClient, Verdict]]: ...

# crewkit/databricks_gateway.py; imports databricks.sdk only inside preflight()
@dataclass(frozen=True)
class DatabricksGateway:        # read from CREW_DATABRICKS_PROFILE and CREW_DATABRICKS_SERVICE
    profile: str                # a ~/.databrickscfg profile; its host gives the base URL
    service: str                # "<catalog>.<schema>.<name>" of an Anthropic provider service
    min_token_ttl_s: int = 600  # refuse a token that would expire inside the run
    timeout_s: float = 10.0     # bounds the token fetch and each preflight GET

class DatabricksGatewayUnavailable(Unavailable): ...  # before any child starts; K8 to K10

async def preflight(gw: DatabricksGateway) -> dict[str, str]  # the child's two env entries
```

`connect`, in order. Each step either passes or raises before the next:

1. **Resolve.** `CREW_LLM_BACKEND` in `auto|api|plan`, unset meaning `auto`. Both `llm.backend()`
   and `resolve()` call one pure `_pick(asked, key_present)`, so they agree on every input, and
   `key_present` keeps today's two quirks: `ANTHROPIC_API_KEY=""` is absent, and a whitespace-only key
   file is present (so `api` is picked and step 3 refuses `empty_key`). `resolve()` then refuses any
   `plan` that wasn't asked for by name: `auto` with no key is `Refused("plan_not_pinned")`, so the SDK
   path bills a subscription only under an explicit `CREW_LLM_BACKEND=plan` (owner, 2026-11-17).
   `llm.backend()` keeps `auto` falling to `plan` and its `SystemExit` for the CLI and the crews'
   CrewAI path, so neither crew changes behaviour on a bump. A bad value is `Refused("backend_invalid")`.
   Then the route: `CREW_LLM_ROUTE`, unset meaning `direct`, or the `route=` argument, which replaces
   it. A value outside `direct|databricks-gateway` is `Refused("route_invalid")`. `databricks-gateway`
   needs a backend named by the caller or by `CREW_LLM_BACKEND` (owner: "valid only with plan or api");
   under `auto` it is `Refused("route_needs_backend")`, so the gateway can't be reached by a default.
   `api` on `databricks-gateway` is a valid pair that 0.15.0 refuses with
   `Refused("route_not_built:api")` before any child starts: it needs a provider service in API-key
   mode (`config.anthropic.direct`), whose account report through the CLI has not been probed, and it
   is the move path the weather-signal framing names (Alternatives). `databricks-gateway` with
   `CREW_DATABRICKS_PROFILE` or `CREW_DATABRICKS_SERVICE` unset is
   `Refused("databricks_gateway_unconfigured")`. `llm.backend()` reads neither route variable, and
   `llm.BACKENDS` stays `auto|api|plan`, so one variable has one domain on both paths (framing r2 K1).
   The `backend=` argument, when given, replaces `CREW_LLM_BACKEND` and counts as naming it; a caller
   goes direct with `connect(..., route="direct")`, an unchanged backend on another route.
2. **Options.** Refuse (`Refused("options_unsafe:<field>")`) unless `options.tools` is a list (a
   preset or `None` brings back the built-ins), `setting_sources == []`, `strict_mcp_config` is true,
   `permission_mode == "dontAsk"`, `options.env` names nothing on the forbidden list, `settings` is
   `None`, `extra_args` is empty, and, in `api`, `max_budget_usd` is set. `settings` becomes
   `--settings`, which `setting_sources=[]` does not suppress, and a settings file's `env` block may set
   `ANTHROPIC_BASE_URL` or name an `apiKeyHelper` (code.claude.com/docs/en/settings-reference and
   /env-vars, read by the framing review; expected, not measured); `extra_args` reaches the same flag.
   The caller owns its tools, prompt, hooks and `allowed_tools`; crewkit owns these seven refusals and
   their test.
3. **Key (api only).** From `ANTHROPIC_API_KEY` if set, else `key_file.read_text()`, stripped. Empty
   or whitespace is `Refused("empty_key")`; neither present is `Refused("no_key")`. A read error is
   `Refused("key_unreadable")` with the errno name only.
3d. **Databricks gateway (`databricks-gateway` route only), before any child starts.**
   `crewkit.databricks_gateway.preflight`, each step bounded by `DatabricksGateway.timeout_s`; any
   failure raises `DatabricksGatewayUnavailable(code)` and nothing is spawned.
   - *Token.* `databricks.sdk.core.Config(profile=...).authenticate()["Authorization"]`, imported
     here and nowhere else, run in a worker thread under `anyio.fail_after`. An exception or timeout
     is `databricks_gateway_token`; a value that isn't `Bearer <JWT>` is the same code. The JWT's
     `exp` is read without verification (the signature is the gateway's to check); under
     `min_token_ttl_s` left is `databricks_gateway_token_short`. crewkit keeps no copy past
     `connect`: refresh is the Databricks SDK's and CLI's, and each `connect` fetches again. The CLI
     child reads the header once at spawn, so a token must outlive the child; 600 s covers the
     agent's longest turn (150 s) with margin, against a 3600 s lifetime (measured).
   - *Relayed.* `GET /api/2.1/unity-catalog/model-provider-services/<service>` (undocumented, see
     above): 200 with `config.anthropic.relayed` present and `config.anthropic.direct` absent, else
     `databricks_gateway_not_relayed` (a service switched to an API key would bill that key while the
     CLI still reports the subscription; this read is the billing gate the account report can't be).
     401 or 403 is `databricks_gateway_auth`, 404 `databricks_gateway_service_unknown`, a timeout or
     5xx `databricks_gateway_unreachable`.
   - *Serving.* `GET /ai-gateway/anthropic/v1/models` with the token and the service header: 200 with a
     non-empty `data`, else `databricks_gateway_service_unknown` (measured: an unknown service answers
     200 with an empty list); 401 or 403 `databricks_gateway_auth`; timeout or 5xx
     `databricks_gateway_unreachable`.
   The base URL is `<profile host>/ai-gateway/anthropic`. Both GETs use `urllib` with the token in a
   header built in the call, and an `HTTPError` is re-raised as the code alone, so neither its URL nor
   its headers can reach a traceback. Alternatives weighs the Databricks SDK's own API client.
4. **Environment.** `os.environ` is reduced to `HOME`, `USER`, `LOGNAME`, `PATH`, `TMPDIR`, `LANG`,
   `TZ` and the caller's `keep_env`. A `keep_env` name on the forbidden list is
   `Refused("keep_env_forbidden:<name>")`. Forbidden: any name starting `ANTHROPIC_`, `CLAUDE`,
   `AWS_`, `CLOUD_ML_`, `GOOGLE_`, `GCLOUD_`, `VERTEX_`, `AZURE_`; `HTTP_PROXY`, `HTTPS_PROXY`,
   `ALL_PROXY` in either case; `NODE_OPTIONS`, `NODE_EXTRA_CA_CERTS`. The reduction lasts from just
   before the SDK's `connect()` to just after it returns or raises; a `finally` then restores every
   saved name except `ANTHROPIC_API_KEY`. The child is spawned inside that window and snapshots the
   reduced set, so the rest of the caller's process (Databricks Connect, MLflow) keeps its
   environment. `keep_env` names what the child itself must inherit; the weather-signal agent passes
   none. Alternatives weighs this against a permanent reduction.
5. **Child env.** `options` is copied with `env` set to `{"CLAUDE_CODE_SKIP_PROMPT_HISTORY": "1"}`
   plus, in `api`, `{"ANTHROPIC_API_KEY": key}`, and on `databricks-gateway` the two entries
   `preflight` returned: `{"ANTHROPIC_BASE_URL": <base URL>, "ANTHROPIC_CUSTOM_HEADERS":
   "X-Databricks-AI-Gateway-Token: Bearer <token>\nDatabricks-Model-Provider-Service: <service>"}`,
   the form the probe's call used
   (docs.databricks.com/aws/en/ai-gateway/coding-agent-claude). These names are on the forbidden list
   for callers and set only here. The variable skips prompt history and transcripts
   (code.claude.com/docs/en/env-vars); review r2 measured no transcript written with it set, on one
   Haiku call.
6. **Start.** `ClaudeSDKClient(options).connect()` under `anyio.fail_after(timeout_s)`. Timeout is
   `Unavailable("connect_timeout")`; `CLINotFoundError`, `CLIConnectionError` and `ProcessError`
   are `Unavailable("cli_failed:<class>")`. The SDK's own initialize wait has a 60 s floor
   (`CLAUDE_CODE_STREAM_CLOSE_TIMEOUT`, `client.py`), so this 30 s bound is the one that fires.
7. **Gate.** `get_server_info()` is a cached read of the initialize answer the SDK stored during
   `connect()` (`ClaudeSDKClient.get_server_info` returns `_initialization_result`; no I/O, read at
   0.2.183), so it has no wait to bound. A `None` answer, or one without `account`, reaches `check`
   as `None` and refuses `account_missing`. Then
   `check(info.get("account"), backend, info.get("claude_code_version"))`. Not allowed: disconnect,
   raise `Refused(verdict.reason, verdict)`. The route doesn't change the rule: `plan` on
   `databricks-gateway` forwards the sign-in's own token and reports exactly the subscription shape
   (measured, round 5); a key in the child turns it into the key shape, which the rule refuses.
8. **Yield** `(client, verdict)`. On exit, `interrupt()` bounded at 5 s, then `disconnect()`, both
   in `finally`. The reviewer measured the pair close a timed-out turn in 0.71 s against 5.53 s for
   `disconnect()` alone (one run each).

`check` is total: any input returns a `Verdict`, nothing raises. Its rules, matched on the exact key
set so a CLI that adds or drops a key refuses until the shape is recorded:

| Backend | Allowed only when | Refusal codes |
|---|---|---|
| `plan` | keys exactly `{apiProvider, email, organization, subscriptionType}`; `apiProvider == "firstParty"`; `subscriptionType` a non-empty string | `account_missing`, `account_shape`, `provider:<value>`, `not_subscription`, `api_key_present`, `token_present` |
| `api` | keys exactly `{apiKeySource, apiProvider}` or `{apiKeySource, apiProvider, tokenSource}`; `apiKeySource == "ANTHROPIC_API_KEY"`; `apiProvider == "firstParty"`; `tokenSource`, if present, one of `"claude.ai"` (signed-in machine) or `"none"` (no sign-in) | `account_missing`, `account_shape`, `provider:<value>`, `subscription_in_api_mode`, `token_present` |
| either | `cli_version` a non-empty string | `cli_version_unknown` |

The no-sign-in shape without a key, `{apiProvider, tokenSource: "none"}`, refuses in `plan` on
`account_shape` (no `subscriptionType`) and in `api` on `account_shape` (no `apiKeySource`). A bearer
token reports `tokenSource: ANTHROPIC_AUTH_TOKEN` and refuses in both. Every verdict carries the
account's key names, sorted, never values, so an `account_shape` refusal says what changed in a form
a user can paste into an issue.

Most of the `account` block is documented, in the TypeScript reference rather than the Python one:
`SDKControlInitializeResponse` carries `account: AccountInfo` and `claude_code_version?`, and
`AccountInfo` is `{email?, organization?, subscriptionType?, tokenSource?, apiKeySource?}`, every
field optional, with `"ANTHROPIC_API_KEY"` among `ApiKeySource`'s documented values
(code.claude.com/docs/en/agent-sdk/typescript, read by the framing review 2026-11-17). The Python
reference documents `get_server_info()` only as initialization info "including available commands
and output styles". `apiProvider`, which the provider routes lean on, is undocumented. The exact-key
rule refuses when the CLI adds a documented optional key or drops `apiProvider`; that is the intended
failure. So the gate is tied to the CLI that produced the shapes three ways: the exact-key-set rule turns a changed
shape into a refusal, the verdict records `cli_version` for the caller's run log, and the recorded
fixtures live under `tests/fixtures/accounts/2.1.326/`, re-recorded by the live test on a CLI bump.
A version allowlist was weighed and set aside: the SDK ships the CLI often, and a release of crewkit
per CLI patch would gate nothing the shape rule doesn't.

### After the prompt, and going direct

crewkit classifies nothing after the prompt. Round 5's `gateway_failure(result)` mapped 502, 503 and
504 to a gateway code so the caller could fall back, and the real CLI retries those statuses for about
180 s before it returns one (repro r5), so a caller's turn bound fires first and the code never
arrives. The owner then ruled that a prompt sent to the gateway keeps its outcome, so the function has
no caller left and is dropped with its status list. A caller reads `ResultMessage.api_error_status` for
its own record if it wants one.

Before the prompt, `DatabricksGatewayUnavailable` tells the caller that nothing was sent and nothing
billed, so going direct is a fresh `connect(..., route="direct")` on the same backend. crewkit does
not do that itself: whether to is the caller's policy. A `Refused` on the gateway route is never a
gateway failure (the account shape, the options and the configuration refuse the same way direct),
and neither is a plain `Unavailable` (`connect_timeout`, `cli_failed:*`): the CLI's initialize
answer comes from the local child, which the gateway doesn't touch (the zero-prompt account probes
answered the same on both routes).

## Failure semantics

"Unknown" is a timeout, an exception or an answer that can't be read. It never sends a prompt.

| # | Act | Yes | No | Unknown | Mechanism |
|---|---|---|---|---|---|
| K1 | `CREW_LLM_BACKEND` valid | resolve | `Refused("backend_invalid")` | n/a | `_pick`, pure |
| K1b | `plan` asked for by name | resolve | `Refused("plan_not_pinned")` | n/a | `resolve`, after `_pick` |
| K2 | Options safe | continue | `Refused("options_unsafe:...")` | n/a | seven field checks |
| K3 | Key present and non-empty (api) | continue | `Refused("no_key" / "empty_key")` | read error: `Refused("key_unreadable")` | read at use, stripped |
| K4 | `keep_env` names allowed | reduce env | `Refused("keep_env_forbidden:...")` | n/a | forbidden list, written apart from the allowlist |
| K5 | CLI starts and answers initialize | continue | exits: `Unavailable("cli_failed:...")` | timeout: `Unavailable("connect_timeout")`, child disconnected | `fail_after`, SDK close |
| K4b | Environment restored | continue | n/a | a restore that raises is re-raised after the client is disconnected; the key stays removed | `finally` around the SDK's `connect()` |
| K6 | Account matches backend | yield | `Refused(verdict)`, disconnected, no user frame sent | `None` or no `account`: `Refused("account_missing")` | `check` on a cached read, exact shape |
| K1c | `CREW_LLM_ROUTE` valid, and `databricks-gateway` only with a named `plan` | resolve | `Refused("route_invalid" / "route_needs_backend" / "route_not_built:api" / "databricks_gateway_unconfigured")` | n/a | `resolve_route`, pure |
| K8 | Databricks token fetched, `Bearer` JWT, `exp` at least `min_token_ttl_s` away (`databricks-gateway`) | continue | `DatabricksGatewayUnavailable("databricks_gateway_token" / "databricks_gateway_token_short")` | timeout: `databricks_gateway_token` | `Config.authenticate()` in a thread, `fail_after` |
| K9 | Provider service exists and is relayed, not direct (`databricks-gateway`) | continue | `databricks_gateway_not_relayed`, `databricks_gateway_service_unknown` (404), `databricks_gateway_auth` (401, 403) | timeout or 5xx: `databricks_gateway_unreachable` | one GET, bounded |
| K10 | Gateway serves models for this token and service (`databricks-gateway`) | continue | empty `data`: `databricks_gateway_service_unknown`; 401 or 403: `databricks_gateway_auth` | timeout or 5xx: `databricks_gateway_unreachable` | one GET, bounded |
| K7 | Close | n/a | n/a | `interrupt` or `disconnect` exceeds its bound: give up, leave the child to the SDK's `atexit` reaper and stdin EOF (spike: child gone within 1 s of interpreter exit, every exit path) | bounded `finally` |

`connect` writes no file, logs no key or token, and passes no argv of its own beyond what the SDK
builds from `options`. It leaves its own process's environment as it found it, less `ANTHROPIC_API_KEY`.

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
- **Reduce `os.environ` for good, as round 3 did.** Simpler: no restore, no window. It imposes
  "a process that calls `connect` is single purpose" on every caller of a public package, and strips
  what Databricks Connect and MLflow read. The scoped reduction meets the reason for the permanent one,
  a shell-exported key readable by every library, by removing that one name for good. Its cost is
  threads: another thread reading the environment during the window sees the reduced set, and one
  writing it has its write undone by the restore. Chosen, with that clause in the docstring: call
  `connect` before starting threads that touch the environment. The weather-signal worker's only
  threads (the lifeline and the MLflow upload) start after it or don't touch the environment.
- **Leave `auto` able to pick `plan` in `connect`, and pin in the caller.** Round 3's choice. A
  stranger with Claude Code signed in and no key would bill their plan on first use without saying
  so. The owner ruled the SDK path opt-in; `plan_not_pinned` makes that a refusal in crewkit, and
  `backend()` keeps `auto` for the CrewAI path so the crews don't change.
- **`gateway` as a fourth `CREW_LLM_BACKEND` value (round 5).** One variable where a user sets one
  today. But `gateway` bills the same sign-in as `plan` under the same rule; it differs only in where
  the request goes. As a fourth value it gave one public variable two domains: `resolve()` accepted
  it while `llm.backend()` exited on it, so a crew process that set it for the SDK path and built a
  CrewAI agent through `llm()` died with a `SystemExit` naming three values. It also had no way to say
  "an API key held by a provider service" without a fifth value. Rejected for the split the owner chose:
  `CREW_LLM_BACKEND` keeps meaning who pays, `CREW_LLM_ROUTE` says where, and `Verdict` carries both
  (framing r2 K1). Its cost is a second variable, and a route the CrewAI path ignores (see "does not do").
- **Fallback inside `connect`.** One call, and the caller can't get it wrong before the prompt. Going
  direct is the caller's policy (the weather-signal agent goes direct only before the prompt, by the
  owner's rule), and crewkit would have to own that rule for every caller. crewkit raises a typed
  exception before the prompt; the caller decides.
- **Classify the turn's error after the prompt (round 5's `gateway_failure`).** Dropped: the CLI
  retries 502, 503 and 504 for about 180 s before it reports one (repro r5), past any turn bound a
  caller would set, and the owner ruled that a prompt sent to the gateway keeps its outcome.
- **Cap the CLI's retries with `CLAUDE_CODE_MAX_RETRIES`.** Documented ("default: 10",
  code.claude.com/docs/en/env-vars), and measured: at 2, a 503 comes back as a `ResultMessage` with
  `api_error_status` 503 in 2.57 s instead of about 180 s (round 6). Not set in 0.15.0. Under the
  owner's rule a 5xx and a turn-bound expiry give the hour the same outcome, so the cap would buy only
  the status in the record, and it would also cut the CLI's own recovery from a transient 529 on the
  direct route. The variable starts `CLAUDE`, so a caller can't set it either; a `max_retries`
  argument is the change if a caller needs it.
- **The Databricks SDK's API client for the two GETs.** `WorkspaceClient(profile=...).api_client.do`
  resolves the host, refreshes the token and maps statuses to typed errors, which would drop about
  twenty lines. Weighed on the redaction clause (framing r2 K3) and first read at databricks-sdk
  0.167.0 as putting request headers in its round-trip log and `_unknown_error` under
  `DATABRICKS_DEBUG_HEADERS`. The parity review corrected that: `ApiClient.__init__` builds
  `_BaseClient` without `debug_headers`, so the variable never reaches that path, and with the two
  GETs through a real `ApiClient` and the variable set, no header and no canary reached the log.
  Rejected on the other grounds, which stand: its GET retries run up to `retry_timeout_seconds`,
  300 s by default, against the 10 s bound, and the models GET carries the token in
  `X-Databricks-AI-Gateway-Token`, a header the client treats as any other. `urllib` with the code
  alone keeps the token's reach decided in crewkit's twenty lines. The token fetch still uses the SDK's
  `Config.authenticate()`, which sends no request of crewkit's.
- **Carry the gateway token by a helper, not in the environment.** Claude Code's `apiKeyHelper` lives
  in a settings file, which step 2 refuses for the reason it exists (a settings `env` block can
  redirect the route); and it supplies an Anthropic credential, not a Databricks header. Setting
  `ANTHROPIC_AUTH_TOKEN` to the Databricks token would replace the sign-in's own token, which the
  relayed mode forwards; the account report would turn to the bearer shape and refuse. The documented
  route is the custom-headers variable, so it is used, child-only.
- **Gate on the usage row.** `system.ai_gateway.usage` records `invocation_metadata.relayed` per call
  (measured on the probe's call), but rows arrive up to about an hour later (doc), after the money
  is spent. It stays a detection the caller can run; the pre-prompt relayed read is the gate.
- **Fold into `plan_llm`.** That module drives `claude -p` for CrewAI and imports CrewAI; the SDK
  path shares only `_pick` and the forbidden list with it.
- **A Databricks secret scope as a key source.** Round 1's move path. Superseded by `api` on
  `databricks-gateway`: a job running as a service principal against a provider service in API-key
  mode (`config.anthropic.direct`), where Unity Catalog holds the key and the job holds none. That pair
  is valid in `CREW_LLM_ROUTE` and refused as `route_not_built:api` in 0.15.0; building it needs a
  preflight that requires `direct` and refuses `relayed`, and an account rule for what the CLI reports
  when the key is the service's, which no probe has recorded.

## What this does not do

- It does not fix `plan_llm._env()`'s two-name blocklist on the `claude -p` path; the crews' CrewAI
  runs keep today's behaviour. That is a separate change, named here so a reader doesn't assume it.
- It does not make subscription use of the SDK permitted by Anthropic's terms. The overview's note
  reads: "Unless previously approved, Anthropic does not allow third party developers to offer
  claude.ai login or rate limits for their products, including agents built on the Claude Agent SDK.
  Use the API key authentication methods described in the Quickstart instead."
  (https://code.claude.com/docs/en/agent-sdk/overview, read 2026-11-17), and SDK use is governed by
  the Commercial Terms. The owner chose "Both, subscription here" for his own runs and "Ship it,
  opt-in, with the note" for public crewkit: `plan` is reachable only by name, and the README scopes
  it to the user's own use on their own machine.
- No Bedrock, Vertex, Foundry or Claude Platform on AWS backend; all four refuse in every mode.
- It does not prove a `databricks-gateway` call went through the gateway. The account report is the same on
  both routes, so the proof is the usage row, which arrives later; crewkit proves only that the child
  was started with the gateway's URL and headers after the service answered relayed.
- It does not close the window between the relayed read and the call: a service reconfigured to an
  API key in those seconds bills the key. Changing the service needs `CREATE SERVICE` or ownership
  on the schema, which the owner holds as workspace admin (gateway findings); who else holds it was not checked.
- The Databricks token sits in the child's environment for the child's life, and any process of the
  same user can read it there: `ps -E -ww -p <pid>` and `ps eww -p <pid>` print it on darwin (review
  r5, measured with a canary). It is in no argv, plist, file or log line crewkit writes. The same user
  can also read the keyring it came from, so the exposure is not new, but it is real for up to an hour
  of token life.
- It does not use the relayed mode on its documented path. Databricks documents the Claude
  subscription provider service for an interactive developer through `ug claude` ("`--provider` for a
  Claude Max/Enterprise model provider service is only supported with `ug claude`"; "each caller signs
  in with their own Claude subscription", docs.databricks.com/aws/en/ai-gateway/coding-agent-claude
  and .../claude-max-anthropic-enterprise-support, read 2026-11-17). crewkit's route is an SDK child
  with `ANTHROPIC_BASE_URL` and `ANTHROPIC_CUSTOM_HEADERS`; that it works is measured (three calls and
  two SDK turns, usage rows with `relayed = true`), not documented. The endpoint and the `relayed`
  field it reads came from the API's error messages.
- No gateway on the `claude -p` path: `llm.backend()` and the CrewAI path read neither
  `CREW_LLM_ROUTE` nor the Databricks variables, so a crew that sets the route still goes direct there.
  The README says the route applies to `crewkit.agent_sdk` only.
- `api` on `databricks-gateway` is refused, not built (Alternatives, the secret-scope entry).
- No spend accounting beyond requiring `max_budget_usd` in `api`.
- It does not detect a route redirected by something outside the environment (a system proxy, a
  hosts entry).
- It cannot refuse managed settings on the machine, which apply whatever `setting_sources` says and
  carry the same `env` block, nor an active Anthropic profile under `~/.config/anthropic` with
  `oidc_federation`, which ranks above `/login` (code.claude.com/docs/en/authentication) and lives in a file
  under the kept `HOME`, which the variable allowlist doesn't reach. No probe has read that profile's account shape; the exact-key rule is expected to refuse it.
- crewkit stays private until the owner names the visibility change; a reviewer who clones
  weather-signal can't install this until then.

## Tests

Tests are `unittest`, as the suite is. No CI exists; every leg is local darwin, and the folder says
"placed on the leg, not run in CI" for each. The unit file imports no SDK and runs in the core suite
(`uv run python -m unittest discover -s tests`); it tests `_pick`, `resolve`, `check` and the
environment reduction, none of which takes an options object. The process and live files import
`claude_agent_sdk` behind the guard `tests/test_crewkit.py` uses for CrewAI (catch
`ModuleNotFoundError` for that package only, then `skipIf`), so the core suite stays green without the
extra. Tests that need a real `ClaudeAgentOptions` (`test_options_refused`, `test_key_handoff`) live in
the process file. The process file needs the new extra
(`uv run --extra agent-sdk python -m unittest tests.test_agent_sdk_process`) and uses a fake CLI
passed as `cli_path`: a script of about 30 lines written for this suite (the reviewer's 16-line
`scratch/repro/fakecli.py` shows the protocol) that answers initialize with the account JSON named
by `FAKE_ACCOUNT` and with `hook_on_failure_supported: true`, which the real CLI 2.1.326 reports and
without which a caller's `HookMatcher(on_failure="block")` fails the connect with
`CLIConnectionError` (review r2 sf1), writes every frame it receives and its own environment's names to `FAKE_LOG`, and
can hang or exit on cue. The live file runs only with `CREWKIT_LIVE=1`, sends no prompt, and spends
nothing. The two Databricks gateway files follow the same guard for `claude_agent_sdk` and
`databricks.sdk`; the unit one patches `Config.authenticate` and serves the preflight from a local
`http.server` on 127.0.0.1 with the dated fixtures, so it needs neither a workspace nor a token. Every
token in them is one JWT-shaped canary, and each test that handles it asserts it absent from what it
must not reach. Each test fails on `50bc13b` because
`crewkit.agent_sdk` doesn't exist.

| Test | Layer | Mechanism | Mutation that must fail it |
|---|---|---|---|
| `test_resolve` | unit | `auto` with an env key gives `api`, with a key file gives `api`; `auto` and unset with no key refuse `plan_not_pinned` while `backend()` returns `plan` for both; pinned `plan` with a key gives `plan`; `ANTHROPIC_API_KEY=""` counts as no key, and a whitespace-only key file counts as a key (`api`, then `empty_key` at step 3); `_pick` gives the same answer to both callers on every pair | ignore the pin in `_pick`; let `resolve()` return `auto`'s `plan` |
| `test_resolve_error` | unit | a bad value raises `Refused`, an `Exception`; `except Exception` in the test catches it | raise `SystemExit` as `backend()` does |
| `test_check_plan` | unit | every recorded 2.1.326 fixture: only the subscription shape allows; API key, bearer, key and token, Bedrock, Vertex, Foundry, Claude Platform on AWS, empty config dir all refuse with their codes; the no-sign-in shapes, with and without a key, refuse on `account_shape`; `None` (the recorded `account`-less answer), `{}`, a list, `subscriptionType: ""` and one unknown extra key refuse; an `account_shape` verdict's `account_keys` is the sorted key list and holds no value | test `apiProvider == "firstParty"` alone; match keys as a subset; put values in `account_keys` |
| `test_check_api` | unit | the API key shape with no `tokenSource`, with `tokenSource: claude.ai` and with `tokenSource: "none"` (the no-sign-in fixture from repro r2) allows; the subscription shape refuses with `subscription_in_api_mode`; key and token refuses `token_present`; `tokenSource: ""` and `tokenSource: "None"` refuse | round 2's rule, `"claude.ai"` only (the no-sign-in fixture fails); accept the subscription shape in `api`; accept any `tokenSource` |
| `test_fake_contract` | process | the fake's initialize answer holds every key, other than `account`, that a recorded 2.1.326 answer holds and the SDK reads, `hook_on_failure_supported: true` among them; a connect with an `on_failure="block"` hook succeeds against it | drop `hook_on_failure_supported` from the fake (the connect fails with `CLIConnectionError`, so the gate tests would pass on the wrong error) |
| `test_check_version` | unit | `cli_version` `None`, `""` or an int refuses; the verdict carries the string | default a missing version to `"unknown"` and allow |
| `test_child_env` | unit | `os.environ` loaded from a written list of about 40 representative names (shell, toolchain, cloud, proxy, every provider name in the quickstart; no names recorded from a real machine): inside the window the names left equal a literal expected set written in the test; after it, `os.environ` equals the loaded set less `ANTHROPIC_API_KEY` | today's `_env()` blocklist; drop `CLAUDE_CONFIG_DIR` by adding it to the allowlist; skip the restore; restore the key too |
| `test_keep_env_forbidden` | unit | `keep_env=["ANTHROPIC_BASE_URL"]`, `["CLAUDE_CONFIG_DIR"]`, `["HTTPS_PROXY"]` each refuse | drop the `keep_env` check |
| `test_key_handoff` | process | api with a key file: `os.environ` has no `ANTHROPIC_API_KEY` after, `options.env` has it; with the key exported: removed from `os.environ`; whitespace-only file and `ANTHROPIC_API_KEY=""` refuse `empty_key` | write the key into `os.environ` as `llm()` does; drop the empty check |
| `test_options_refused` | process | each of the seven unsafe fields refuses with its field name: `settings` a path, `settings` a JSON string, `extra_args={"settings": ...}` and any non-empty `extra_args` among them | drop the `setting_sources` check; drop the `max_budget_usd` check in `api`; drop the `settings` check; drop the `extra_args` check |
| `test_errors_redacted` | unit | no refusal's `str()`, `repr()` or `verdict` contains the key, `email` or `organization` | put the account dict in the message |
| `test_gate_before_prompt` | process | fake returns the bearer shape: `connect` raises `Refused("token_present")`, the caller's body never runs, `FAKE_LOG` holds no `user` frame | yield the client before `check` |
| `test_gate_reverse` | process | `api` backend, fake returns the subscription shape (the answer repro r3's cold probe gave): refused `subscription_in_api_mode`, no `user` frame | drop the `api` direction in `check` |
| `test_gate_none` | process | fake answers initialize with no `account` key: `Refused("account_missing")`, no `user` frame | treat a missing account as the subscription |
| `test_child_sees_allowlist` | process | `plan`, parent env seeded with the written name list: the fake's environment holds the allowlist, `CLAUDE_CODE_SKIP_PROMPT_HISTORY`, and the SDK's own `CLAUDE_CODE_ENTRYPOINT`, `CLAUDE_AGENT_SDK_VERSION` and session-state variable, nothing else, and no `ANTHROPIC_*` name in `plan`; in `api` also the key, which the parent no longer holds; the parent's other names are back after `connect` returns | skip the reduction; restore before the SDK's `connect()` (the child sees the full set); omit the skip-history variable |
| `test_connect_timeout` | process | fake never answers initialize, `timeout_s=1`: `Unavailable("connect_timeout")` within 7 s; `pgrep -P <own pid>` inside the live process shows no child | remove `fail_after` |
| `test_cli_exits` | process | fake exits 1 at initialize, and is SIGKILLed after initialize: `Unavailable("cli_failed:ProcessError")` or `...CLIConnectionError`, never a bare SDK exception | let `ProcessError` escape |
| `test_resolve_route` | unit | `CREW_LLM_ROUTE` unset gives `direct`; `databricks-gateway` with `CREW_LLM_BACKEND=plan` and both Databricks variables gives it; under `auto` or unset backend refuses `route_needs_backend`; with `api` refuses `route_not_built:api`; either Databricks variable unset refuses `databricks_gateway_unconfigured`; `gateway` (round 5's value) refuses `backend_invalid` from `CREW_LLM_BACKEND` and `route_invalid` from `CREW_LLM_ROUTE`; `route="direct"` overrides the variable; `llm.BACKENDS` is still the three values and `llm.backend()` returns the same answer with `CREW_LLM_ROUTE` set or unset | let `auto` take `databricks-gateway`; add a value to `llm.BACKENDS`; accept `api` on the gateway route |
| `test_databricks_token` (databricks unit file) | unit | `authenticate` patched: raising, sleeping past `timeout_s`, returning a non-`Bearer` value, a JWT with 599 s left, and one with 3600 s left; the first four raise `DatabricksGatewayUnavailable` with `databricks_gateway_token` or `_token_short`, the last passes; the canary appears in no exception's `str`, `repr`, `__cause__` or `__context__` | drop the TTL check; chain the `HTTPError` with `from err` (its headers then reach the traceback) |
| `test_databricks_preflight` (databricks unit file) | unit | a local `http.server` on 127.0.0.1 serving the dated `pre.py` fixtures: relayed passes; a body with `direct` and no `relayed`, one with both, and one with no `anthropic` key refuse `databricks_gateway_not_relayed`; 404 gives `databricks_gateway_service_unknown`; models `data: []` gives the same; 401 and 403 give `databricks_gateway_auth`; 503 and a server that never answers give `databricks_gateway_unreachable` inside `timeout_s` plus 1 s | test `relayed` present without testing `direct` absent; treat 200 on models as serving without reading `data` |
| `test_databricks_redaction` (databricks unit file) | unit | `DATABRICKS_DEBUG_HEADERS=true` in the environment, the root logger at `DEBUG` with a capturing handler, the local server answering 401, then 200 with a body that isn't JSON: the canary is in no log record and no exception text | crewkit's own GET logs its request headers at DEBUG (renamed at parity 0.16.0: the plan's `api_client` mutation stays green at 0.167.0, and `DATABRICKS_DEBUG_HEADERS` is inert there, kept against a later SDK) |
| `test_databricks_child_env` (databricks process file) | process | fake CLI, the preflight served locally: the child's environment holds `ANTHROPIC_BASE_URL` equal to the profile host plus `/ai-gateway/anthropic`, and `ANTHROPIC_CUSTOM_HEADERS` with exactly the two header lines; the parent's `os.environ` never holds either name, before, inside or after the window; a `keep_env` or `options.env` naming either refuses; the verdict's `route` is `databricks-gateway` and `databricks_service` the service | set the headers in `os.environ` for the window (the parent then holds the token); accept a caller-supplied `ANTHROPIC_BASE_URL` |
| `test_databricks_before_spawn` (databricks process file) | process | each preflight failure in turn: no fake CLI process starts (`FAKE_LOG` absent) and `DatabricksGatewayUnavailable` carries the code; `Refused` from a bearer-shaped answer on the gateway route is `Refused`, not `DatabricksGatewayUnavailable` | run the preflight after the SDK's `connect()`; raise `DatabricksGatewayUnavailable` for an account-shape refusal |
| `test_databricks_key_shape` (databricks process file) | process | `plan` on `databricks-gateway`, fake answers the key shape recorded by `info.py` (gateway plus a key): `Refused`, no `user` frame | admit the key shape on the gateway route |
| `test_live_databricks` | live | `CREWKIT_LIVE=1` and the two `CREW_DATABRICKS_*` set: zero prompts; the real preflight passes against the named service; the account report through the gateway env equals the recorded subscription fixture; the provider-service body still has the fixture's key paths, else the test fails and prints the re-record command | skip the relayed read (the test asserts the read happened through a counter on the module's GET helper) |
| `test_live_account` | live | real bundled CLI, zero prompts: `plan` allows; `api` with a dummy key in `options.env` allows on shape (the key is never used); the observed shapes equal the recorded fixtures for this CLI version, else the test fails and prints the re-record command; the key probe repeated ten times, each in a fresh interpreter, never returns the subscription shape | loosen the exact key-set rule (the live shapes stop being compared) |

The control: build the wheel, install it in a scratch venv with the extra, run the suite against the
installed package, then apply each mutation as a patch, record which test went red, and revert,
under `targets/crewkit/evidence/<date>/crewkit-agent-sdk-auth/`.

## Verification, as commands

    cd ~/Developer/crews/crewkit   # in a worktree off 50bc13b, branch crewkit-agent-sdk-auth
    uv sync --locked --all-extras   # resolves run, agent-sdk and databricks together: a joint lock not yet resolved (framing r2)
    uv run python -m unittest discover -s tests
    uv run --extra agent-sdk python -m unittest tests.test_agent_sdk_unit tests.test_agent_sdk_process
    uv run --extra agent-sdk --extra databricks python -m unittest tests.test_databricks_gateway_unit tests.test_databricks_gateway_process
    CREWKIT_LIVE=1 CREW_LLM_BACKEND=plan CREW_LLM_ROUTE=databricks-gateway CREW_DATABRICKS_PROFILE=weather-signal \
      CREW_DATABRICKS_SERVICE=workspace.default.claude_subscription \
      uv run --extra agent-sdk --extra databricks python -m unittest tests.test_agent_sdk_live   # zero prompts
    uv build && uv run --isolated --with "crewkit[agent-sdk] @ file://$PWD/dist/crewkit-0.15.0-py3-none-any.whl" python -c "import claude_agent_sdk, crewkit.agent_sdk"   # the extra's own declaration
    uv run --isolated --with "crewkit @ file://$PWD/dist/crewkit-0.15.0-py3-none-any.whl" python -m unittest discover -s tests   # core without the extra: process and live files skip
    uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir . --base 50bc13b

Commands as run at the build, with `9196bcd` for `50bc13b` and `crewkit-0.16.0` for `crewkit-0.15.0`,
are in Build below.

## Release

This is 0.16.0, not 0.15.0: crewkit-usage-hook took 0.14.2 (`usage-report`) and 0.15.0
(`usage-hook`). The branch `agent-sdk` was cut from 0.14.2 at `67046e1` in the worktree
`~/Developer/crews/crewkit-agent-sdk`. That 0.14.2 was re-authored as `8b6837f`, so on the Lead's word
the commit was rebased onto 0.15.0 at `9196bcd` (`usage-hook`) the same day; the only conflict was the
`version` line, and `uv.lock` was regenerated with `uv lock` from 0.15.0's lock, not merged by hand.
Every gate, both suites and the control below ran on that head, `9746392`. 0.15.0 was then tagged and
pushed as `v0.15.0` at `423704f`, amended from `9196bcd` in `README.md` and `tests/test_spec.py` only,
and `agent-sdk` was rebased onto the tag: `258ef9b`, with no conflict and a `git range-diff` that finds
the patch unchanged. The lock check, `gates all`, test-layers, fails-on-base and both suites reran there
against `--base v0.15.0` (Build, last paragraph). `src/` did not change between the two bases, so the
live calls were not repeated and the mutation control stands as run on `9746392`. The parity review
(`parity-0.16.0.md`) asked for three changes, and `258ef9b` was amended to `6a480b4`: `anyio>=4.5` in
both extras, the commit body's limits, and this record's correction on the redaction mutation. Tag, push through `scripts/push.sh` and any install are
outbound acts that wait on the owner's word; none was done.

## Build, 2026-11-17 (darwin 27.2 arm64)

Commit `9746392`, `crewkit 0.16.0: one gated entry to the Claude Agent SDK, and a Databricks gateway
route`, authored and committed as `deliciousmonster <2762604+deliciousmonster@users.noreply.github.com>`
at +0000, staged by path, no session trailer; `git diff --numstat 9196bcd...HEAD`: 29 files.
New: `src/crewkit/agent_sdk.py`, `src/crewkit/databricks_gateway.py`, the five test files the front
matter names, `tests/agentsdkcase.py` and `tests/agentsdkprocess.py` (shared fixtures), the fake CLI
`tests/fakeclaude.py`, and fixtures. Changed: `llm.py` (`key_present` and `_pick`, shared by
`backend()` and `resolve()`), `pyproject.toml` (the two extras, 0.16.0), `uv.lock`, `README.md`
("The Agent SDK path": the design note and both README paragraphs above, verbatim in substance).

Fixtures, recorded this session with zero prompts against the bundled CLI 2.1.326:
`tests/fixtures/accounts/2.1.326/` holds eleven routes' `account` blocks (`email` and `organization`
replaced) and `initialize.json`, the initialize answer's key names; `tests/fixtures/databricks/2026-11-17/`
holds the provider service and models bodies from one REST GET each, every string value but model
names replaced by its key path. The token was never printed or written.

Catalog: `developer catalog build --profile python --symbols scan` over 9196bcd (613 symbols), then
`find` for environ, env, key, jwt, token, urlopen, backend, forbidden: only `plan_llm._env` (the
blocklist the plan keeps apart) and `llm.backend` (now sharing `_pick`) came back.

Where the build departs from the text above, measured or decided at the build:
- `plan` with the no-sign-in key shape refuses `api_key_present`, not `account_shape`: the rule reads
  `apiKeySource` before the key set. It still refuses.
- The empty-config-dir route measured `{apiProvider: firstParty, tokenSource: "none"}`, the same as a
  fresh `HOME`; both refuse `account_shape` in either backend.
- A key file that can't be read refuses `key_unreadable:<errno name>`, as step 3 says.
- `test_live_databricks` sits in `tests/test_agent_sdk_live.py`, the live layer's one file.
- The caller's `options.env` names, once past the forbidden list, are kept beside crewkit's entries.
- `_pick`'s shared answer is pinned by its own test, `test_pick_is_shared`, over every value of
  `CREW_LLM_BACKEND`, an absent, empty and set key, and a whitespace key file.
- The redaction mutation logs the request headers at DEBUG in crewkit's own GET; that is what the
  test guards. The plan's `api_client` mutation would not go red: at 0.167.0 `ApiClient` never
  passes `debug_headers` to `_BaseClient`, so `DATABRICKS_DEBUG_HEADERS` puts no header in its log or
  errors (parity 0.16.0, measured there). The Alternatives entry is corrected to match.
- `connect` has six keyword parameters, one over `PLR0913`'s five; the contract names all six.

| Check | Result |
|---|---|
| `developer gates all --profile python --base 9196bcd` | pass, rc 0 (comments, lengths, duplication) |
| `developer gates test-layers --base 9196bcd --plan plan.md` | pass: unit, process and live each added |
| `developer gates fails-on-base --base 9196bcd --head agent-sdk`, pytest with both SDKs | pass: all 5 files exit 2 on base (`ModuleNotFoundError: No module named 'crewkit.agent_sdk'`), 0 at head |
| `uv lock --check` | rc 0 |
| core suite, `uv run python -m unittest discover -s tests` (3.14t, all extras synced) | 266 run, OK, 24 skipped (CrewAI's) |
| full suite, `--all-extras --python 3.13` (CrewAI's tests included) | 266 run, OK, 3 skipped |
| core wheel without the extras imports `crewkit.agent_sdk` and `crewkit.databricks_gateway` | yes, with `claude_agent_sdk` absent |
| new tests against the built wheel in a scratch 3.12 venv | 25 passed, 2 skipped (live) |
| control: each mutation patched into the installed wheel, its named test file run, reverted | 45 of 45 turned their named test red |
| `CREWKIT_LIVE=1`, `test_live_account` (ten cold key probes) and `test_live_databricks`, wheel venv | 2 passed, zero prompts |

The control's patches and per-mutation red tests are in `targets/crewkit/evidence/2026-11-17/crewkit-agent-sdk-auth/`
(`mutations.log`, `mutations.json`, `mutations/*.patch`, `mutate.py`). Two first-round mutations
guarded nothing and were rewritten so they model the defect: writing the key into `os.environ` inside
the window is undone by the restore, so the mutation writes it after the window; and a preflight added
after the spawn left the original one in place, so the mutation moves it.

Live, two Haiku calls through `connect` from the built wheel, `CREW_LLM_BACKEND=plan`, no API key:
direct, verdict `ok`, connect 0.6 s, `success` in 1.18 s (API 1566 ms); `databricks-gateway` on
`workspace.default.claude_subscription`, verdict `ok` with the service named, connect 3.92 s with the
preflight, `success` in 1.57 s (API 2715 ms). Neither parent process held the gateway variables after.
That the gateway call reached the gateway is expected, not shown: its `system.ai_gateway.usage` row was
not read, since rows arrive up to an hour later and the SQL warehouse was off limits.

On `258ef9b` against `--base v0.15.0` (`evidence/2026-11-17/crewkit-agent-sdk-auth/v0.15.0/`):
`uv lock --check` rc 0; `gates all` pass; test-layers pass; fails-on-base pass, all 5 files exit 2 on
`423704f` and 0 at the head; the core suite on 3.14t ran 266 tests, OK, 24 skipped; the full suite on 3.13
with all extras ran 266, OK, 3 skipped.

On `6a480b4`, the parity amendment (`evidence/2026-11-17/crewkit-agent-sdk-auth/parity-0.16.0/`):
`anyio>=4.5` in `agent-sdk` and `databricks`, `uv lock` adding anyio to the `databricks` extra and
nothing else; `test_extras_carry_anyio` fails with the old `databricks` extra and passes with the new
(`extras-test-red.log`). The wheel installed as `crewkit[databricks]` alone on 3.11 carries anyio
4.16.0, and `preflight()` with an empty config refuses `databricks_gateway_token`, no
`ModuleNotFoundError` (`wheel-databricks-extra.log`). Against `--base v0.15.0`: `uv lock --check` rc 0;
`gates all` pass; test-layers pass; fails-on-base pass, all 5 files exit 2 on `423704f` and 0 at the
head; all extras on 3.13 ran 267, OK, 3 skipped; core only on 3.11, with no anyio, Agent SDK,
Databricks SDK or CrewAI installed, ran 267, OK, 39 skipped. `src/` is unchanged, so the control
and the live calls stand.

Left for the owner: the usage row for the gateway call (session `332a4138`); the tag and push of 0.16.0;
the weather-signal agent's pin to 0.16.0. Nothing was installed under `~/.claude` or at user scope.

## Design note for the product

`crewkit.agent_sdk.connect` is how a crew's program reaches Claude through the Agent SDK. It picks the
backend the crew is configured for, runs the Claude Code child in a minimal environment, gives an API
key to that child alone, and asks the child which account it is about to bill before any prompt
leaves. If the answer isn't the backend that was chosen, the call refuses with a reason the program
can log, and nothing is sent. The subscription is used only when the program names it. A separate
setting sends the session through a Databricks AI Gateway provider service, which crewkit checks is
relayed and serving before each session. The note that
ships cites only what ships: the recorded fixtures, the tests and the documentation pages it quotes,
not this workspace's probes or reviews.

## README paragraph, in Anthropic's terms

> crewkit runs the Agent SDK on one of two credentials. `CREW_LLM_BACKEND=api` uses an Anthropic API
> key, the authentication the Agent SDK documents for anything you deploy, and `auto` (the default)
> means `api` on this path: with no key, it refuses rather than fall back. `CREW_LLM_BACKEND=plan`,
> set by name, uses the Claude subscription Claude Code is signed in to, for your own use on your
> own machine and nothing you offer to others. Anthropic's Agent SDK overview says: "Unless previously
> approved, Anthropic does not allow third party developers to offer claude.ai login or rate limits
> for their products, including agents built on the Claude Agent SDK. Use the API key authentication
> methods described in the Quickstart instead." Either way, crewkit checks which account the CLI
> reports before sending a prompt, and refuses on a mismatch.

> `CREW_LLM_ROUTE=databricks-gateway`, with `CREW_LLM_BACKEND=plan`, sends that same sign-in through
> a Databricks Unity AI Gateway model provider service in relayed mode, so each call is logged in the
> workspace's `system.ai_gateway.usage`. It doesn't change what the sign-in is for: your own use on
> your own machine, under the note above. Set `CREW_DATABRICKS_PROFILE` to a `~/.databrickscfg`
> profile and `CREW_DATABRICKS_SERVICE` to the service's full name, and install
> `crewkit[agent-sdk,databricks]`. Before each session crewkit fetches a Databricks token through that
> profile, checks the service is relayed (so it can't bill an API key behind your back) and serves
> models, and hands the token to the Claude Code child alone, where other processes of your user can
> read it for the child's life. If any of that fails, `connect` raises `DatabricksGatewayUnavailable`
> before anything is sent; going direct is your program's choice. Databricks documents this mode for
> `ug claude` run by a developer; crewkit's SDK route is tested against it but is not that documented
> client. The route applies to `crewkit.agent_sdk` only; the CrewAI path ignores it.

## Item map

| Id | Source | Change | Test (mutation) |
|---|---|---|---|
| C1 | review, reproduced | `auto` kept, hazard recorded; caller pins `plan`; `_pick` shared by `backend()` and `resolve()` | `test_resolve` (ignore the pin) |
| C2 | review, reproduced | allowlist reduction of `os.environ` with `keep_env`; forbidden list including `CLAUDE_CONFIG_DIR`, `ANTHROPIC_BASE_URL`, proxies | `test_child_env` (today's blocklist); `test_keep_env_forbidden`; `test_child_sees_allowlist` (skip the reduction) |
| C3 | review, reproduced | `check()` returns a `Verdict`, exact key sets, both directions, total | `test_check_plan` (provider alone; subset match); `test_check_api` (subscription accepted in `api`) |
| M2 (r2) | review r2, reproduced | `api` admits `tokenSource: "none"`; the no-sign-in shapes recorded as fixtures; `plan` still refuses the no-sign-in shape on `account_shape` | `test_check_api` (round 2's `"claude.ai"`-only rule); `test_check_plan` (no-sign-in fixture) |
| r2 sf1 | review r2 | fake CLI reports `hook_on_failure_supported: true`; its initialize keys pinned to a recorded answer | `test_fake_contract` (drop the field) |
| r2 sf10 | review r2 | r4: not gated; it appears only where `apiKeySource` already refuses (see r3 must_fix 2) | none |
| r3 must_fix 2 | review r3, reproduced | `auth_conflict` dropped from `check` and its test: measured absent on every route the `plan` rule admits and present only beside `apiKeySource`; signature unchanged | `test_check_plan` (no `auth_conflict` leg) |
| repro r3 cold probe | repro r3 | the gate's answer to a key probe that reports the subscription, per backend: `api` refuses, `plan` relies on no key reaching the child | `test_gate_reverse`; `test_child_sees_allowlist` (skip the reduction); `test_live_account` (ten cold key probes) |
| owner 2026-11-17 | decisions.md | `plan` only by name: `auto` with no key refuses `plan_not_pinned`; README quotes the note and scopes `plan` | `test_resolve` (let `auto` reach `plan`) |
| framing 1 | crewkit framing | TS `AccountInfo` cited as the documented contract; `apiProvider` named undocumented; exact-key failure mode stated | `test_live_account` |
| framing 2 | crewkit framing | `Verdict.account_keys`, sorted names, no values | `test_check_plan` (values in `account_keys`); `test_errors_redacted` |
| framing 3 | crewkit framing | extra pins `claude-agent-sdk==0.2.183` and names `anyio`; widened only with re-recorded fixtures | install check |
| framing 4 | crewkit framing | `gate_timeout` removed; cached read; `None` refuses `account_missing` with a fixture | `test_gate_none` |
| framing 5 | crewkit framing | `settings` and `extra_args` refused; managed settings and profile files under "does not do"; profile shape not probed, said so | `test_options_refused` (drop either check) |
| framing 6 | crewkit framing | scoped reduction chosen over permanent, with the thread clause | `test_child_env` (skip the restore); `test_child_sees_allowlist` (restore early) |
| framing 7 | crewkit framing | empty env key and whitespace key file named in `test_resolve` | `test_resolve` |
| framing 8 | crewkit framing | `ModuleNotFoundError` skip on the process and live files; options tests moved to the process file | core-suite install check |
| framing 9 | crewkit framing | written name list replaces the recorded shell names | `test_child_env` |
| framing 10 | crewkit framing | install check installs `crewkit[agent-sdk]` from the wheel | Verification |
| framing 11 | crewkit framing | taken in the owner's form: `plan_not_pinned` in `resolve`, `backend()` unchanged | `test_resolve` |
| framing 12 | crewkit framing | decided by the owner ("Ship it, opt-in, with the note"); README quotes the note in full and scopes `plan` | none: text |
| framing 13 | crewkit framing | `CLAUDE_CODE_SKIP_PROMPT_HISTORY` cited to /env-vars | `test_child_sees_allowlist` (omit it) |
| framing parity 1 | crewkit framing | no `context.md` exists for this slug; the framing review's direct read of crewkit at 50bc13b stands in, and a context brief is the Lead's call | none |
| r2 sf4 | review r2 | the invariant's billing half marked expected: overage is off on the owner's sign-in, so what an over-limit hour bills is unmeasured | none: a claim corrected |
| C4 | review, reproduced | client yielded only after the gate; init frame named detect-only | `test_gate_before_prompt` (yield before `check`); `test_gate_reverse` |
| C5 | review, reproduced | key read at use, empty refused, removed from `os.environ`, handed through `options.env` | `test_key_handoff` (write into `os.environ`; drop empty check) |
| C6 | review, reproduced | SDK path exists as `connect`; crewkit owns the seven option refusals (r4: `settings`, `extra_args` added), the caller owns its options; every error an `Exception` | `test_options_refused`; `test_resolve_error` (`SystemExit`); `test_cli_exits` |
| C7 | review, reproduced | `cli_version` in every verdict, refusal when unknown; fixtures per version; live re-record test | `test_check_version`; `test_live_account` (loosen the shape rule) |
| must_fix 5 | agent review, reproduced | the `api` path is designed and gated; empty key refused | `test_check_api`; `test_key_handoff` |
| framing F-a | agent framing | invariant restated (r3: the measured account report; billing expected); `account` marked undocumented; full note quoted | `test_live_account` |
| framing F-b | agent framing | one narrow call; key child-only; secret scope named as the move path, not built; README paragraph; visibility named as a dependency | `test_key_handoff` |
| framing F-c | agent framing | `CLAUDE_CODE_SKIP_PROMPT_HISTORY` set in the child env | `test_child_sees_allowlist` (omit it) |
| framing F-d | agent framing | `max_budget_usd` required in `api` | `test_options_refused` (drop the check) |
| sf3 | agent review | not in crewkit: keychain and launchd stay with the caller | none here |
| owner gateway | decisions.md, "Gateway first, direct fallback" | r6: the gateway is a route, `databricks-gateway`, taken by name with a named backend; `route=` override for the caller's direct path | `test_resolve_route` (`auto` takes the gateway) |
| gateway token | brief r5 | fetched in-process per `connect` through the profile, `exp` checked, child-only through `ANTHROPIC_CUSTOM_HEADERS`, never in `os.environ`, argv, file, log or exception | `test_databricks_token` (no TTL check; chained `HTTPError`); `test_databricks_child_env` (headers in `os.environ`) |
| gateway billing gate | brief r5; `pre.py` | provider service read before any spawn: relayed present, direct absent; models non-empty for the service; account report under `plan`'s rule (measured identical on both routes) | `test_databricks_preflight` (`direct` not tested); `test_databricks_before_spawn` (preflight after spawn); `test_databricks_key_shape` |
| gateway record | brief r5 | `Verdict.route` and `Verdict.databricks_service` beside `Verdict.backend`; the agent writes all three | `test_databricks_child_env` asserts the verdict's fields |
| r5 must_fix 2 | review r5, repro r5 (reproduced: 503, 502, 504 returned at 178.9 to 183.6 s) | `gateway_failure()` and its status list dropped; crewkit classifies nothing after the prompt; `CLAUDE_CODE_MAX_RETRIES` measured and weighed, not set | none: code removed (`test_gateway_failure` goes with it) |
| owner, fallback | decisions.md, "Fall back only before the prompt" | `DatabricksGatewayUnavailable` is raised only by the three pre-checks (token, relayed, models); plain `Unavailable` and `Refused` are not gateway failures | `test_databricks_before_spawn` (`Refused` as `DatabricksGatewayUnavailable`) |
| owner, route | decisions.md, "Separate route setting" | `CREW_LLM_BACKEND` stays `auto|api|plan`; `CREW_LLM_ROUTE=direct|databricks-gateway`, valid only with a named backend; `api` on the gateway refused as not built | `test_resolve_route` |
| r5 sf1 | review r5 | `ps -E` claim corrected: the token is readable from the child's environment by the same user, measured; README says so | none: a claim corrected |
| r5 sf2 | review r5 | canary JWT in every Databricks test; redaction test with `DATABRICKS_DEBUG_HEADERS` on; the whole-worker scan is the agent's `test_token_scan.py` | `test_databricks_redaction` (crewkit's GET logs its headers at DEBUG; the `api_client` mutation stays green at 0.167.0, parity 0.16.0) |
| framing r2 K1 | crewkit framing r2 | route split weighed against a fourth backend value, with the two-domain clause and the API-key-mode service; split chosen | `test_resolve_route` (add a value to `llm.BACKENDS`) |
| framing r2 K2 | crewkit framing r2 | `crewkit[databricks]`, `CREW_DATABRICKS_PROFILE`, `CREW_DATABRICKS_SERVICE`, `DatabricksGatewayUnavailable`, `databricks_gateway_*` codes; preflight in `crewkit.databricks_gateway` | `test_databricks_*` |
| framing r2 K3 | crewkit framing r2 | `api_client` weighed on the redaction clause and rejected, on the retry budget and the gateway header once parity 0.16.0 found `debug_headers` never reaches `ApiClient` at 0.167.0; endpoint and `relayed` named undocumented with dated fixtures; `databricks-sdk==0.167.0` pinned, which databricks-connect 19.3.0 (`>=0.122.0,<1`) and mlflow-skinny 3.18.0 (`>=0.20.0,<1`) admit (PyPI, read) | `test_databricks_redaction`; `test_live_databricks` (fixture key paths) |
| framing r2 K4 | crewkit framing r2 | gateway README paragraph carries the `plan` scope, the note, the same-user exposure and `ug claude` as the documented client; "one of two credentials" is true again | none: text |
