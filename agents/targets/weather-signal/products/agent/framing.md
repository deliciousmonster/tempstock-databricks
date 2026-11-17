---
slug: agent
target: weather-signal
task: framing_review
reviewed: 2026-11-17
plan: products/agent/plan.md (29,931 bytes, read 2026-11-17)
reviewer: maintainer proxy, Claude Opus 5.5 (the plan's author is also Claude; same model family, no second opinion run)
upstream: Anthropic's Claude Agent SDK (Python 0.2.183) and Databricks MLflow 3, read as an Anthropic applied-AI engineer and a Databricks field engineer would
owner decisions applied: state/decisions.md through "crewkit should manage the key or subscription choice/config" (2026-11-17)
---

# Framing review: weather-signal agent

The plan uses the Agent SDK the way the SDK's own pages describe a locked-down headless agent:
in-process `@tool` functions on `create_sdk_mcp_server`, `tools=[]` to drop the built-ins,
`strict_mcp_config` and `setting_sources=[]` to keep the owner's Claude Code setup out,
`permission_mode="dontAsk"` with `allowed_tools` naming the four tools, and one `ClaudeSDKClient`,
which is also the only client MLflow's autolog traces. Its invariant (the model can't name an
action) holds by construction, and the spike measured isolation, billing shapes and child cleanup
instead of assuming them. Three things keep it from reading as enterprise-grade to the panel. The
auth story stands on the opposite side of the SDK's documented path and on an undocumented field.
Evaluation, the half of the Databricks agent story a field engineer asks about first, is deferred
out of the slice that stage 5 exits on. And the SDK writes a transcript of every hourly run into
the owner's own Claude Code session store, which the plan doesn't mention. The owner's newer
decision moves auth into crewkit; that split reads well if crewkit exposes one narrow, public,
tested call and badly if it is a private import doing environment surgery (F-b).

## What this review could not check

- No `targets/weather-signal/UPSTREAM-PRACTICE.md` and no `products/agent/context.md` exist, so no
  recorded review checklist from Anthropic or Databricks was applied (parity item 9) and no context
  brief inventories the APIs the plan calls (parity item 1). Findings come from the pages listed
  below, read today.
- Nothing ran that calls Claude or spends compute. Every SDK behaviour below is read from the docs
  or from the plan's own spike logs, not re-run.
- No `check.json` exists in this folder (nor in `products/foundation/`), so `designVerdict` was not
  set; the verdict line below is the record.

## Read for this review (2026-11-17)

Claude Agent SDK, `code.claude.com/docs/en/agent-sdk/`:

- `overview` (capabilities, the claude.ai-login note, "governed by Anthropic's Commercial Terms")
- `quickstart` (authentication: `ANTHROPIC_API_KEY`, Bedrock, Claude Platform on AWS, Vertex, Foundry)
- `custom-tools` (`@tool`, JSON Schema for enums, `ToolAnnotations`, `is_error`, tool search, Python forwards only `content` and `is_error`)
- `permissions` (evaluation order; `dontAsk` with `allowed_tools` as the locked-down pattern)
- `hooks` (Python events, `PreToolUse` deny, `on_failure="block"` from Python SDK 0.2.177)
- `sessions` (transcripts under `~/.claude/projects/<encoded-cwd>/`; Python suppresses them with `CLAUDE_CODE_SKIP_PROMPT_HISTORY`)
- `python` (`ClaudeAgentOptions`: `env` merged over the parent, `max_budget_usd`, `fallback_model`, `CLAUDE_AGENT_SDK_CLIENT_APP`; `get_server_info()`; `ResultMessage` subtypes)
- `structured-outputs` (re-prompting on schema mismatch; the injected `StructuredOutput` tool)
- `observability` (OpenTelemetry from the CLI, content off by default)
- `secure-deployment` (credential proxy pattern, least privilege)

Databricks and MLflow:

- `docs.databricks.com/aws/en/mlflow3/genai/tracing/integrations/claude-code` (Agent SDK tracing: `mlflow[databricks]>=3.14.0`, `mlflow.anthropic.autolog()`, `set_tracking_uri("databricks")`, optional `trace_location=UnityCatalog(...)`, "MLflow does not support tracing direct calls to `query`", evaluation with `mlflow.genai.evaluate`)
- `mlflow.org/docs/latest/genai/tracing/integrations/listing/claude_agent_sdk_python/` (spans captured, token and cost tracking, `make_judge` example)
- `docs.databricks.com/aws/en/mlflow3/genai/eval-monitor/` and `.../eval-monitor/production-monitoring` (scorers on traces; `register()`/`start()` with a sample rate; Beta; custom `@scorer` registered from a notebook)

Local, read-only:

- `~/Developer/crews/crewkit/src/crewkit/llm.py` (`backend()`, `llm()`)
- `databricks serving-endpoints list --profile weather-signal`, measured today: 11 endpoints, all
  `READY`, open-weight only (`databricks-gpt-oss-120b`, `databricks-qwen35-122b-a10b`,
  `databricks-llama-4-maverick` among them), no Claude. `databricks experiments list-experiments`:
  none yet.

## Premise

The premise holds and is the owner's: Claude Haiku explains a deterministic signal and may only
soften it, on the owner's Mac under launchd, through the Agent SDK. The plan states why the SDK
beats `claude -p` with measurements, and why one process an hour beats a daemon. A field engineer
will still ask why the agent isn't a Databricks job; the answer (no Claude endpoint on this
workspace, measured again today) is recorded, and F-b shows the job path becomes one backend
setting once crewkit carries the API-key route.

## Does it use the SDK's and MLflow's primitives

| Primitive | Plan | Finding |
|---|---|---|
| In-process tools, `create_sdk_mcp_server`, `mcp__ws__*` names | yes | matches `custom-tools`. Python's dict schema has no enums, so `reason` and the 40 to 600 character `rationale` need the full JSON Schema form; the handler's checks stay (F-f) |
| Tool annotations | no | `readOnlyHint=True` on the three read tools "controls whether the tool can be called in parallel"; leave `submit_recommendation` unannotated (F-f) |
| `tools=[]`, `strict_mcp_config`, `setting_sources=[]` | yes, measured | matches `custom-tools` ("All built-ins are removed") and the `python` reference for `strict_mcp_config` |
| `permission_mode="dontAsk"` with `allowed_tools` | yes | the `permissions` page's own pattern "for a locked-down agent" |
| Hooks | none | a `PreToolUse` guard is the documented layer that runs even for allow-listed calls; worth one hook (F-e) |
| `ClaudeSDKClient`, one turn, `interrupt()`, `disconnect()` | yes | right client, and the only one MLflow traces |
| Sessions | not mentioned | transcripts persist by default into the owner's store (F-c) |
| `max_turns`, wall-clock bound | yes | no `max_budget_usd`; needed once the API-key backend exists (F-d) |
| Auth | subscription only, gated on `get_server_info()["account"]` | opposite of the documented path; undocumented field (F-a, F-b) |
| Structured output | weighed and set aside | the stated reason is inaccurate (F-g) |
| `mlflow.anthropic.autolog()` before the client, tracking URI `databricks` | yes | matches the Databricks page; cite it rather than a docstring. Traces go through MLflow's REST client and the profile, not Databricks Connect (F-h) |
| MLflow experiment | created by a `setup` job | the bundle has an `experiments` resource (foundation framing, bundle schema) (F-h) |
| Trace location in Unity Catalog | not weighed | `trace_location=UnityCatalog(...)` puts traces in governed tables beside `gold.recommendations` (F-h) |
| `mlflow.genai.evaluate`, scorers, production monitoring | deferred | the slice's stage 5 exit needs them (F-i) |

## Findings

**F-a. The auth gate rests on an undocumented field and inverts the documented path.** The
overview and quickstart carry the same note, and the plan quotes only its first sentence: "Unless
previously approved, Anthropic does not allow third party developers to offer claude.ai login or
rate limits for their products, including agents built on the Claude Agent SDK. Use the API key
authentication methods described in this document instead." The overview adds that SDK use "is
governed by Anthropic's Commercial Terms of Service". An Anthropic engineer reading a demo built to
win a Head of Anthropic FDE role will see a gate whose job is to *refuse* the documented
credential, and an invariant ("no Claude call billed to anything but the subscription") that
treats the API key as the failure case. The owner's decisions settle the runtime ("Both,
subscription here"), so this review doesn't reopen it; what changes is the framing. The invariant
should read: the run bills exactly the backend that was resolved for it, and refuses on any
mismatch. Separately, the `python` reference documents `get_server_info()` as "the server's
initialization info, including available commands and output styles"; the `account` block the gate
reads is not in that contract. The gate already fails closed on a missing block, which is right;
the plan should say the field is undocumented, pin the bundled CLI version, and keep the recorded
frames as a contract test that a CLI bump must re-record. The plan's Terms section should quote the
whole note and the Commercial Terms line.

**F-b. The crewkit split: what the agent should call, and how it reads.** The owner's decision of
2026-11-17 moves the key-or-subscription choice into crewkit: `crewkit.llm.backend()`
(`CREW_LLM_BACKEND` `auto|api|plan`, `llm.py:12`), with the environment clearing, the subscription
gate and the key handoff moving there too. Read against today's `llm.py`:

- `backend()` in `auto` returns `api` whenever `ANTHROPIC_API_KEY` is set or the key file exists.
  For an hourly job that is a silent switch of who pays: one stray variable or a key file created
  for another purpose flips the run from the subscription to the API. The plist should pin
  `CREW_LLM_BACKEND=plan` and `test_launchd_plist.py` should assert it; `auto` is for people
  cloning the repo, where the README's API-key path is the right default.
- The order matters. The scrub removes `ANTHROPIC_API_KEY`, so `backend()` must be resolved before
  it, and the gate must then compare the resolved backend with what the CLI reports: `plan` admits
  only the subscription account, `api` admits only `apiKeySource: ANTHROPIC_API_KEY`. Both
  directions need a test (today's `test_auth_gate.py` covers only one).
- `llm()` hands the key over by writing it into `os.environ` (`llm.py`, the api branch). For the
  SDK the narrower route is `ClaudeAgentOptions.env={"ANTHROPIC_API_KEY": ...}`, which the
  `python` reference documents as merged over the parent environment for the CLI child only, so
  Databricks Connect, MLflow and every other library in the process never hold it.

So the agent should make one call, of roughly this shape, and own none of the auth logic itself:

    auth = crewkit.agent_sdk.prepare(key_file=...)   # resolves backend, scrubs os.environ
    options = ClaudeAgentOptions(env=auth.child_env, ...)
    auth.check(client.get_server_info(), init_frame)  # raises on a backend/account mismatch

How it reads. To an Anthropic reviewer, a separate module that owns credential policy, with the
API key as a first-class backend and the subscription as a local-development mode, reads as the
secure-deployment page's "credentials stored in one secure location" applied at small scale, and
fixes most of F-a. It reads badly in two cases: if the import is crewkit's own vocabulary ("plan
backend") with no sentence in the agent's README saying "Claude subscription for local runs, API key
otherwise" in Anthropic's terms, and if crewkit stays private, since a reviewer who clones the repo
then can't import the agent at all. The owner has decided to make crewkit public; until that act
happens, the agent's README and stage 9 depend on it, and the plan should say so. To a Databricks
reviewer the split reads well if the `api` backend can also take the key from a Databricks secret
scope (the Databricks tracing page: "use AI Gateway or Databricks secrets for secure API key
management"). That is the route by which the same package becomes a Lakeflow job task; the plan
should name it as the move path, not build it. The undocumented-`account` contract test (F-a) moves
into crewkit's suite with the gate.

**F-c. Every hourly run leaves a transcript in the owner's Claude Code store.** The `sessions` page:
"The SDK writes it to disk automatically", under `~/.claude/projects/<encoded-cwd>/*.jsonl`. At 720
runs a month that is 720 transcripts holding the run's inputs and the model's text, in the same
store as the owner's interactive sessions, and they show up in his resume pickers. TypeScript has
`persistSession: false`; for Python the page says to set `CLAUDE_CODE_SKIP_PROMPT_HISTORY` in the
`env` option. The plan's scrub removes every inherited `CLAUDE_CODE_*`, so the variable must be set
through `options.env` after the scrub, not inherited. The MLflow trace is the run's record; the
transcript adds nothing. Add a unit assertion in `test_options.py` and a check in
`test_isolation_live.py` that no new file appears under the encoded working directory.

**F-d. No spend bound beyond turns and wall clock.** `max_budget_usd` "stop[s] the query when the
client-side cost estimate reaches this USD value". On the subscription the figure is notional, but
with an `api` backend now first class (F-b) it is the one documented cap on a runaway turn. Set it
from the backend (a few cents an hour covers eight dates on Haiku; expected, not measured) and map
`error_max_budget_usd` to `llm_incomplete` in A7. Setting `CLAUDE_AGENT_SDK_CLIENT_APP` to
`weather-signal/<version>` in `options.env` identifies the app in the User-Agent, which costs one
line and is the sort of detail an applied-AI reviewer notices.

**F-e. One `PreToolUse` hook as the second wall.** Today isolation rests on option values the spike
measured on one CLI version. The `permissions` page says a hook runs before deny rules, modes and
allow rules, and "a hook deny applies even in `bypassPermissions` mode"; the `hooks` page adds
`on_failure="block"` (Python SDK 0.2.177 or later; the plan pins 0.2.183). A matcherless
`PreToolUse` hook that denies any tool name outside the four, with `on_failure="block"`, holds the
tool boundary even if a future CLI reintroduces a built-in under `tools=[]`. It also puts hooks in
the demo, which the panel will look for. One unit test (a fake input for `Bash` is denied) and one
assertion in `test_isolation_live.py` cover it.

**F-f. Tool schemas and annotations.** The `custom-tools` page: "In Python, the dict schema doesn't
support enums, so the full JSON Schema dict is required." The plan's `reason` enum, the `days`
range and the rationale length belong in that schema, so the model sees them before it calls; the
handler keeps its own checks, since validation in the schema is advice to the model and the handler
is the gate. Mark `get_signal`, `get_forecast` and `get_prices` `readOnlyHint=True` so the model can
batch them; with eight dates and three reads each, that is the plan's largest latency lever
(expected, not measured). Note also that the Python `@tool` decorator "forwards only `content` and
`is_error`", so a `structuredContent` return would be dropped; the plan doesn't use it, and
shouldn't start.

**F-g. The structured-output alternative is set aside on a wrong premise.** The plan says "a
validation failure fails the run where a tool error lets the model correct one date". The
`structured-outputs` page says the SDK "validates the output against it, re-prompting on mismatch",
and fails only after the retry limit (`error_max_structured_output_retries`). The submit tool may
still be the better choice: it keeps one proposal per date as it arrives, so a timeout leaves the
dates already submitted (A7's partial path), and `output_format` injects a `StructuredOutput` tool
that would break the "exactly four tools" isolation assertion. Those are the reasons to write.
Parity item 4: the SDK's own primitive for validated output must be weighed on its actual clauses.

**F-h. MLflow wiring: right call, wrong citation, two choices unweighed.** `mlflow.anthropic.autolog()`
before `ClaudeSDKClient` with tracking URI `databricks` is what the Databricks page documents, and
"MLflow does not support tracing direct calls to `query`" confirms the client choice. Three
corrections:

- Cite the Databricks and MLflow pages, not a docstring, and state `mlflow[databricks]>=3.14.0`.
- "Whether Free Edition accepts traces from a Connect client" conflates two paths. Traces go
  through MLflow's REST client authenticated by the `weather-signal` profile; Databricks Connect is
  only the data path. The stage 5 probe is "an MLflow trace from the Mac lands in the experiment".
- The experiment belongs in the bundle's `experiments` resource, not a `setup` job; the foundation
  framing read that resource in the bundle schema.

Unweighed: `set_experiment(..., trace_location=UnityCatalog(catalog_name, schema_name,
table_prefix))`, which writes traces to Unity Catalog tables a reviewer can join to
`gold.recommendations` on `trace_id`, with UC grants. That is the governance story a Databricks
reviewer looks for. Its availability on Free Edition is not stated on the page; weigh it, and probe
it in stage 5.

**F-i. Evaluation is out of the slice that has to pass it.** "No evaluation set or judges yet;
stage 5's exit (`PLAN.md`) still needs them." The agent slice is the only design stage 5 has, so
its exit has no design. For a Databricks reviewer evaluation is half the agent story. The plan
already holds everything an evaluation needs, and it costs nothing on the subscription:

- an evaluation dataset of fixture hours, each with one injected fault or none (stale
  `forecast_known_at`, out-of-range `index_c`, signal and forecast that disagree, a clean hour),
  kept as a UC-backed MLflow dataset;
- code scorers that need no model: action is `signal_action` or `hold`; a downgrade's reason matches
  the injected fault; the rationale cites at least one number it read; no downgrade on a clean hour;
- one guidelines-style judge on the rationale ("explains, doesn't advise; names the input it
  relied on"), run on an open-weight endpoint the workspace serves (measured today:
  `databricks-gpt-oss-120b` and others are `READY`), so judging never draws on the Claude plan; the
  judge model URI form for a Databricks endpoint is expected, not verified;
- the same code scorers registered for production monitoring on the hourly traces (Beta; custom
  `@scorer` must be registered from a notebook, per the page), so the 48-hour soak in stage 6 is
  also a quality record.

`mlflow.genai.evaluate` with a `predict_fn` that runs one fixture hour through the real client is
what the Databricks page shows. Each fixture hour is one Haiku turn on the subscription. Add an
`evals/` row to the test table and the bar to the stage 5 exit.

## Failure semantics

The table is the strongest part of the plan: every wait bounded, unknown authorizing no Claude call
and no write beyond insert-only MERGEs, auth failures read from `ResultMessage.is_error` as measured.
Rows to add from the findings: A2 becomes "resolved backend matches the account" both ways (F-b);
A7 gains `error_max_budget_usd` (F-d); a hook denial is logged and counted, never retried (F-e).

## Tests

The layers fit: pure logic in `unit`, recorded SDK frames in `contract`, a fake `claude` passed as
`cli_path` for the process layer so the bound and the kill paths run in CI, and the real CLI and
Delta only on `macos-local`, named as not run in CI. Each row names its mutation, which meets parity
item 10's shape. Additions:

- `test_auth_gate.py`: both directions of the backend/account match, and `auto` with a key present
  resolving to `api` (so the plist pin is shown to matter); the gate tests move into crewkit with
  the code, with one agent-side test that the agent refuses when `check` raises (F-a, F-b);
- `test_launchd_plist.py`: `CREW_LLM_BACKEND=plan` present (F-b);
- `test_options.py`: `CLAUDE_CODE_SKIP_PROMPT_HISTORY` in `env`, `max_budget_usd` set, a
  `PreToolUse` hook with `on_failure="block"`, read tools annotated read-only (F-c to F-f);
- `test_isolation_live.py`: no new transcript under the encoded working directory (F-c);
- an `evals/` run with its bar, macos-local (F-i).

## Enterprise read

To the panel, the isolation work (532 tools down to four, 13 MCP servers down to one, measured), the
invariant held three ways, and the failure table read as someone who has run agents in production.
What reads as a personal project is the auth story as written: a gate that exists to keep the
documented credential out. Recast as "crewkit resolves the backend, the run bills exactly that and
refuses on mismatch, subscription for the owner's machine, API key or a Databricks secret for anyone
else", it reads as the opposite. The missing evaluation is the other gap a Databricks reviewer
names first.

Verdict: revise

1. Restate the second invariant as "the run bills exactly the resolved backend and refuses on a
   mismatch"; quote the overview's note in full with its Commercial Terms line; mark
   `get_server_info()["account"]` as undocumented, pinned to the bundled CLI, with its contract test
   re-recorded on each bump (F-a).
2. Replace the agent's own scrub and gate with one crewkit call that resolves the backend before
   scrubbing, returns a child-only `env` for `ClaudeAgentOptions`, and checks the account against
   the backend both ways; pin `CREW_LLM_BACKEND=plan` in the plist; write the README's auth
   paragraph in Anthropic's terms; name crewkit's visibility as a dependency of stage 9; name the
   secret-scope key as the move path to a Lakeflow job (F-b).
3. Set `CLAUDE_CODE_SKIP_PROMPT_HISTORY` through `options.env` after the scrub, and test that no
   transcript is written (F-c).
4. Set `max_budget_usd` per backend, map `error_max_budget_usd` in A7, and set
   `CLAUDE_AGENT_SDK_CLIENT_APP` (F-d).
5. Add a matcherless `PreToolUse` hook with `on_failure="block"` that denies any tool outside the
   four, with its tests (F-e).
6. Write the tool schemas in full JSON Schema with the enum and ranges, and mark the three read
   tools `readOnlyHint=True` (F-f).
7. Rewrite the structured-output alternative on its documented clauses (re-prompting, the injected
   `StructuredOutput` tool, partial results on timeout) (F-g).
8. Cite the Databricks Agent SDK tracing page and its version floor, correct the Connect wording,
   move the experiment into the bundle's `experiments` resource, and weigh `trace_location` in Unity
   Catalog with a stage 5 probe (F-h).
9. Bring evaluation into this plan: the fixture-hour dataset, the code scorers, an open-weight judge
   on a workspace endpoint, production monitoring on the hourly traces, the bar in stage 5's exit
   and its row in the test table (F-i).
