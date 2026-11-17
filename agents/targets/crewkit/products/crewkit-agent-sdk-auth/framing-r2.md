---
slug: crewkit-agent-sdk-auth
target: crewkit
task: framing_review
round: 2
reviewed: 2026-11-17
plan: products/crewkit-agent-sdk-auth/plan.md, round 5 (57,800 bytes, read whole 2026-11-17)
previous: framing.md (round 1, Verdict: revise, changes 1 to 13)
base: crewkit 50bc13b (tag v0.14.1, main), read-only: src/crewkit/llm.py, pyproject.toml, README.md, src/crewkit and tests listings
reviewer: maintainer proxy, Claude Opus 5.5; the plan's author is also Claude, same model family; no second opinion ran (nothing outbound)
scope: closure of round 1, then how a third backend fits `crewkit.llm.backend()` and the 0.15.0 release; break-it work is the parallel design review's and is not repeated here
---

# Framing review, round 2: crewkit-agent-sdk-auth

All thirteen round-1 changes are in the plan and each closes. The `api` and `plan` halves now read
as a crewkit maintainer would want them: one pure `_pick` under both callers, `backend()` unchanged
for the crews, the SDK imported only inside the extra. The `gateway` backend is where a maintainer
would push back. It adds a value to a public environment variable that `llm.backend()` still
rejects, so one name has two domains depending on which function reads it; it is a Databricks route
under generic names; and its preflight hand-rolls REST calls against an undocumented endpoint
beside the Databricks SDK it already imports.

Verdict words follow the brief (`sound` or `revise`); in `maintainer-parity.md` terms this is
`better-alternative` for K1. No `check.json` exists in the folder, so `designVerdict` was not set.

## Read for this round

- `plan.md` round 5, whole; `framing.md` round 1; `state/decisions.md` through "Gateway first,
  direct fallback"; `targets/weather-signal/products/gateway-probe/findings.md`.
- crewkit at `50bc13b`: `llm.py` (`BACKENDS = ("auto", "api", "plan")`, `backend()` raising
  `SystemExit("CREW_LLM_BACKEND must be auto, api or plan")`), `pyproject.toml` (one extra, `run`,
  pinned `crewai[anthropic]==1.15.28`), README lines naming `CREW_LLM_BACKEND`.
- Fetched 2026-11-17: `docs.databricks.com/aws/en/ai-gateway/coding-agent-claude` and
  `.../ai-gateway/claude-max-anthropic-enterprise-support`.

## Round 1, change by change

| # | Round-1 change | State | Plan line |
|---|---|---|---|
| 1 | TS `AccountInfo` as the documented contract; `apiProvider` undocumented; exact-key failure stated | closed | 323 to 335 |
| 2 | Key names and `cli_version` in an `account_shape` refusal, no values | closed | `Verdict.account_keys` (195); 319 to 321; `test_check_plan`, `test_errors_redacted` |
| 3 | Pin `claude-agent-sdk==0.2.183`, name `anyio` | closed | front matter `python` (13) |
| 4 | `gate_timeout` removed; cached read; `None` is `account_missing` | closed | step 7 (295 to 302); K6; `test_gate_none` |
| 5 | `settings`, `extra_args` refused; managed settings and profiles named; profile probe or said not probed | closed | step 2 (240 to 248); 444 to 448 |
| 6 | Scoped reduction weighed with the thread clause | closed, and chosen | step 4 (273 to 282); Alternatives (388 to 395) |
| 7 | Empty env key and whitespace key file in `test_resolve` | closed | step 1 (228 to 230); `test_resolve` |
| 8 | `ModuleNotFoundError` skip; unit file without the SDK | closed | Tests (455 to 461) |
| 9 | Written name list, not a recorded shell | closed | `test_child_env` |
| 10 | Install check from the wheel with the extra | closed | Verification (516 to 517) |
| 11 | Refuse an unpinned backend in `connect` | closed in the owner's form | `plan_not_pinned` (231 to 234) |
| 12 | Publication of `plan` mode to the owner | closed: owner, "Ship it, opt-in, with the note" | 61 to 64; README (548 to 556) |
| 13 | Skip-history variable cited to /env-vars | closed | step 5 (288 to 290) |

Parity item 1 is still unmet: no `context.md` exists, and the plan says the framing review's direct
read stands in for it (item map, "framing parity 1"). That is the Lead's call, as round 1 left it.

## The third backend against `llm.backend()`

**K1. `gateway` is a route, and the plan files it as a backend.** `CREW_LLM_BACKEND` is crewkit's
public setting for who pays: `api` bills a key, `plan` bills the sign-in. `gateway` bills the same
sign-in as `plan`, admitted by the same `check` rule (step 7, "`gateway` uses the `plan` rule
unchanged"); what differs is where the request goes. Filing it as a fourth value leaves the
variable with two domains: `resolve()` accepts `auto|api|plan|gateway`, while `llm.BACKENDS` stays
three values and `backend()` exits on `gateway` (step 1, and `test_resolve_gateway` pins the exit).
A crew process that sets `CREW_LLM_BACKEND=gateway` for its SDK path and builds any CrewAI agent
through `llm()` now dies with `SystemExit` naming three values, which reads as a crewkit bug. Once
0.15.0 ships, both readings are public contract.

The alternative the plan doesn't weigh keeps `CREW_LLM_BACKEND` at `auto|api|plan` on both paths
and adds the route as its own setting read only by `connect` (for example
`CREW_AGENT_SDK_ROUTE=direct|gateway`, or `gateway` taken whenever the `Gateway` config is set and
the backend is `plan`). Then `Verdict.backend` keeps meaning who pays and a new `Verdict.route` says
where the turn went, which is the split the weather-signal agent already records (`agent_runs.backend`
beside `agent_runs.route`); the fallback becomes `connect(..., route="direct")`, a route change on
an unchanged backend; and `llm.BACKENDS` needs no exception. It also leaves room for a provider
service in API-key mode later (gateway route, `api`-like billing, the move path the agent's framing
names), which a fourth backend value can't express without a fifth. Its clause against: two
variables where the user sets one today. The plan should weigh it and say which; this review
expects the split.

**K2. A Databricks route under generic names.** The extra is `gateway`, the variables
`CREW_GATEWAY_PROFILE` and `CREW_GATEWAY_SERVICE`, the exception `GatewayUnavailable`, the codes
`gateway_*`. Each is Databricks-only: the profile is a `~/.databrickscfg` profile, the service a
Unity Catalog name, the headers Databricks headers. A crewkit user reading `crewkit[gateway]` can't
tell what it installs, and a second gateway (a corporate proxy, LiteLLM, Bedrock's) would collide
with every name. Name them for Databricks (`crewkit[databricks]`, `CREW_DATABRICKS_PROFILE`,
`CREW_DATABRICKS_SERVICE`, `DatabricksGatewayUnavailable` or a `route` value of `databricks`), and
keep the preflight in its own module so `crewkit.agent_sdk` reads as provider-neutral. Codes in the
weather-signal record follow the rename.

**K3. Upstream's REST client is not weighed, and the endpoint it would call is undocumented.**
Step 3g fetches the token with `databricks.sdk.core.Config(profile=...).authenticate()`, then calls
two endpoints with `urllib` and a hand-built header. The same SDK's `WorkspaceClient(profile=...)`
`.api_client.do("GET", path, headers=...)` resolves the host, refreshes the token and maps statuses
to typed errors. The plan's reason for `urllib` is redaction: an `HTTPError` re-raised as the code
alone keeps headers out of a traceback. Whether the SDK's errors carry request headers was not read
here; weigh it on that clause (parity item 4) and record the answer. Separately,
`/api/2.1/unity-catalog/model-provider-services` and `config.anthropic.relayed` came from the API's
error messages, not the docs (gateway findings, step 1), and the relayed read is the billing gate.
That is the same position `apiProvider` is in, and the plan should give it the same treatment in
words: name it undocumented, keep the recorded `pre.py` bodies as dated fixtures, and say a changed
shape refuses `gateway_not_relayed`, which the rule already does. The `gateway` extra's
`databricks-sdk>=0.167.0` floor sits beside an exact pin on the other two dependencies; the token
path depends on `authenticate()` returning an `Authorization` key and on `databricks-cli` auth, so
pin it or say why a floor is safe.

**K4. The README presents `gateway` without its scope or its documented client.** The `plan`
paragraph scopes the sign-in to "your own use on your own machine" and quotes Anthropic's note; the
`gateway` paragraph (539 to 546) bills the same sign-in and carries neither. Databricks documents the
relayed mode for an interactive developer through `ug claude` ("`--provider` for a Claude
Max/Enterprise model provider service is only supported with `ug claude`"; "each caller signs in
with their own Claude subscription"). crewkit's route, an SDK child with `ANTHROPIC_BASE_URL` and
`ANTHROPIC_CUSTOM_HEADERS`, is measured to work and is not that path. The paragraph should carry the
`plan` scope, the note, and one sentence that the relayed mode's documented client is `ug claude`.
The second paragraph still opens "crewkit runs the Agent SDK on one of two credentials", which K1's
split would make true again and a fourth backend makes false.

## The release shape

0.15.0 now carries two extras and the `_pick` refactor of `llm.py`. That fits "One release" as the
owner ruled it, and the crews pin `v0.14.1` by tag, so nothing moves for them until each bumps. Two
things for the Lead, not the plan: `targets/crewkit/AGENTS.md` still names the shelved
`crewkit-plan-langchain` as the 0.15.0 design, and `uv sync --locked --all-extras` in Verification
will resolve `run`, `agent-sdk` and the Databricks extra together, a joint lock nobody has resolved
yet (expected to resolve, not run).

## Parity items a plan can meet

| Item | State | Source |
|---|---|---|
| 1 context.md | not met; direct read stands in | plan front matter |
| 2 invariant and its test | met, gateway included (`test_gateway_before_spawn`, `test_gateway_key_shape`) | Tests |
| 3 unknown authorizes nothing | met: `gateway_failure` returns `None` on anything unlisted, and `None` never licenses a second call | "Gateway failure after the prompt" |
| 4 upstream primitive weighed | partly: the Databricks SDK's API client not weighed (K3); the route as its own axis not weighed (K1) | `llm.py` at `50bc13b` |
| 5 layers fit | met | Tests |
| 6 legs named | met: local darwin, no CI | `targets/crewkit/AGENTS.md` |
| 7 design note | present; ships only what ships | Design note |
| 8 alternatives and limits | met for `api` and `plan`; K1 and K3 missing for `gateway` | Alternatives |

Verdict: revise

1. Weigh `gateway` as a route beside an unchanged `CREW_LLM_BACKEND` against a fourth backend value,
   with the shared-variable clause (`llm.backend()` exits on a value `resolve()` accepts) and the
   API-key-mode service it would leave room for; this review expects the split, with
   `Verdict.route` beside `Verdict.backend` (K1).
2. Name the extra, the variables, the exception and the codes for Databricks, and keep the
   preflight in its own module (K2).
3. Weigh `WorkspaceClient.api_client` against `urllib` on the redaction clause; mark the
   model-provider-services endpoint and `config.anthropic.relayed` undocumented with dated fixtures;
   pin `databricks-sdk` or say why a floor is safe (K3).
4. Give the gateway README paragraph the `plan` scope and the note, say the relayed mode's
   documented client is `ug claude`, and fix "one of two credentials" (K4).
