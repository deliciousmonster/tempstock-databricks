---
slug: crewkit-plan-langchain
target: crewkit
base: v0.14.1 (50bc13b)
stage: design
written: 2026-11-17
context: none yet (no product_intake or context_brief output exists; upstream APIs are cited below by package version as read in scratch/.venv)
layers:
  - name: unit
    path: ["tests/test_plan.py", "tests/test_plan_chat.py"]
  - name: integration
    path: "tests/test_plan_chat_graph.py"
tests:
  - path: tests/test_plan.py
    ci: [macos]
  - path: tests/test_plan_chat.py
    ci: [macos]
  - path: tests/test_plan_chat_graph.py
    ci: [macos]
  - path: tests/test_crewkit.py
    ci: [macos]
---

# crewkit-plan-langchain: the plan backend for LangChain and LangGraph

crewkit has no CI workflow at `v0.14.1`, so every leg named here is local darwin. `ci: [macos]` in
the front matter says where the tests run, not that a CI system collects them.

## Why

The weather-signal demo runs an hourly LangGraph agent on the owner's Mac that has to bill the
signed-in Claude plan (`targets/weather-signal/PLAN.md`, "Where the agent runs"). crewkit's plan
backend reaches the plan through `claude -p`, but only as a CrewAI `BaseLLM`
(`src/crewkit/plan_llm.py`, `ClaudePlanLLM`, at `50bc13b`). `plan_llm.py` imports
`crewai.llms.base_llm` at module top, so a LangChain adapter can't import any of it without pulling
in CrewAI. The change has to split the module, or it duplicates it.

## Invariant

**A `claude -p` process is sent a delta only when its context equals, turn for turn, the history
the caller is extending, and it serves one call at a time.** When either half fails, the call goes
to a fresh process with the full transcript.

The CrewAI path already keeps the first half with a text-prefix match (`Session.delta`), and keeps
the second because `_session` takes the Session out of `_POOL` under `_POOL_LOCK` and puts it back
only after the reply. The LangChain adapter has to keep the same invariant over a message list
whose AI turns carry structured `tool_calls`, and LangGraph runs graph branches concurrently, so
the second half gets tested for the first time.

A second rule follows from the 2026-10-15 incident recorded in `_as_action`'s docstring, where
`<invoke>` markup passed through as a final answer: **a reply whose tool-call markup can't be
parsed never reaches the caller as plain content.** It gets one retry and then an error.

## The design

### `crewkit.plan` (new, standard library only)

This module takes over the framework-neutral parts of `plan_llm.py`, each taking its inputs as
arguments:

- `Session` (the pooled stream-json process, its reader thread, `ask`, `alive`, `close`), less its
  `delta` method. `seen` and `returned` stay on it as opaque state its adapter owns.
- The pool: `_POOL`, `_POOL_LOCK`, `POOL_MAX`, the `atexit` close, and
  `take(match) -> (Session, delta) | None`, which walks the pool under the lock, removes the first
  Session whose `match(session)` returns a delta, and returns it. `put(session)` returns a Session
  and evicts the oldest idle one past `POOL_MAX`. Each framework supplies its own matcher.
- `argv(binary, model, system_path, extra)`, `env()` (which strips `ANTHROPIC_API_KEY` and
  `ANTHROPIC_AUTH_TOKEN`), `system_file`, `PERSIST_ARGS`, `oneshot(...)` (today's `_ask` without
  CrewAI), `cut_at_stops(text, stops)`, and `debug_log(record)`, which now writes under a module
  lock so concurrent branches can't interleave lines.
- `parse_invokes(text) -> Parsed(prefix, calls, rest, ok)`, where `calls` is a list of
  `(name, args)` for every `<invoke>` in the first `<function_calls>` block, `rest` is whatever the
  model wrote after `</function_calls>`, and `ok` is false for an unterminated invoke or an empty
  block. Each parameter is parsed with `json.loads` and falls back to the string, as `_as_action`
  does now.
- `render_results(results)` and `render_calls(calls)`, which write tool results and earlier calls
  back in Claude's own markup for a transcript.

### `crewkit.plan_llm.ClaudePlanLLM` (thin CrewAI adapter)

The adapter keeps `call`, `_as_action`, `_unread`, `UNREAD*`, the cwd note, the CrewAI text delta
(moved from `Session.delta` into a matcher function here) and the "kept" rule for stop words.
`_as_action` is rebuilt on `parse_invokes` and still uses only the first invoke, so its output
doesn't change. The existing tests stay byte-for-byte unchanged, which pins three compatibility
constraints:

- `tests/test_crewkit.py` patches `crewkit.plan_llm.CLAUDE`. That only takes effect if
  `plan_llm` keeps the module constant and passes it to `plan.argv` as the `binary` argument. An
  argv built inside `crewkit.plan` from its own constant would leave the patch dead and spawn the
  real `claude` from the test suite. This constraint has its own mutation below.
- The tests call `plan_llm._close_pool`, which stays as a re-export of `plan._close_pool` (the
  same pool, not a copy).
- They also patch `crewkit.plan_llm.subprocess.run`. That patches the shared `subprocess` module,
  so it reaches `plan.oneshot` as long as `plan_llm` still imports `subprocess` at module level.

### `crewkit.plan_chat.ClaudePlanChatModel` (new, `crewkit[langchain]`)

A `BaseChatModel` (langchain-core 1.8.1) with:

- `_llm_type = "claude-plan"`, `model`, `timeout_s`, `stop`, and `_generate`. `_agenerate` is left
  to the base class, which runs `_generate` in an executor; the Session's reader thread already
  makes that safe. No `_stream` in this change, so `stream()` yields the one whole message.
- `bind_tools(tools, *, tool_choice=None)`, which returns `self.bind(tools=[convert_to_openai_tool(t)...],
  tool_choice=...)`. `create_react_agent`'s `_should_bind_tools` reads `kwargs["tools"]` from the
  binding and accepts OpenAI-style entries (langgraph-prebuilt 1.1.2, `chat_agent_executor.py`).
  `_generate` renders the bound schemas into the system prompt and asks for Claude's own
  `<function_calls><invoke>` markup, with Claude Code's built-in tools off (`--tools ""`), as
  today.
- `tool_choice` is enforced, not just requested. When it's `"any"`, `"required"` or a tool name and
  the reply carries no matching call, the adapter retries once in the same session and then raises
  `PlanReplyError`. With that in place, the base class's `with_structured_output` (bind the schema
  as a tool with `tool_choice="any"`, then parse `tool_calls`) works without an override, so the
  change doesn't write one. `langchain.agents.create_agent` (langchain 1.5.0, `factory.py`) falls
  back to `ToolStrategy` for a model with no provider strategy, which takes the same path.
- The reply comes back as `AIMessage(content=prefix, tool_calls=[{name, args, id}])`, with ids
  generated as `plan_<uuid4 hex>`. Claude never sees the ids. On the next call, the `ToolMessage`s
  after that `AIMessage` are rendered in the order of its `tool_calls` and joined by
  `tool_call_id`. A `ToolMessage` whose id matches nothing raises `ValueError` rather than being
  guessed into place.
- The matcher is the LangChain history delta. A Session is a candidate when `(model, system with
  rendered tools)` match, the normalized incoming history's first `n` messages equal `seen` (type,
  text, `tool_calls` as name/args/id, `tool_call_id`), and the messages after `n` are non-empty and
  hold no `AIMessage`. The delta is those trailing messages rendered. Normalization runs on fields,
  never on object identity, because a checkpointer round-trips messages. Content the normalizer
  doesn't know (an image block, say) counts as no match.
- A reply is kept for reuse only when the process holds what the caller will hold. For a call
  reply that means `rest` is empty; for a text reply, no stop word cut anything. Otherwise
  `returned` is cleared and the next call starts fresh. This is the CrewAI kept rule, applied to
  `</function_calls>`: a model with no real tools sometimes writes its own `<function_results>`
  after the call.

### How this maps onto LangGraph's message history

The two ways of calling the model sit differently against the pool:

| Graph shape | What the pool does | Process starts |
|---|---|---|
| `create_agent` or `create_react_agent` loop, one thread | Each model call extends the last; the delta is the new `ToolMessage`s | 1 per run (expected, from the CrewAI measurement; not measured on LangGraph) |
| Two branches fan out from one state and both call the model | The first `take` gets the pooled Session; the second finds none (it's out of the pool) and starts fresh with the full transcript | 2. Correct, at the cost of one start (1.1 to 1.9 s, `Session` docstring, measured 2026-10-27) |
| Branches later join | The joined history extends neither Session's `seen`, so the next call starts fresh | +1 |
| A run resumed from a checkpointer in a new process (the hourly cron) | The pool is empty, so the first call sends the full transcript | 1 |

Reuse depends on how the graph calls the model, not on its type. Concurrency costs process starts,
never correctness, because no Session is ever reachable from two calls at once.

## Failure semantics

| Probe or act | Yes | No | Unknown |
|---|---|---|---|
| `Session.alive()` (`proc.poll()` on the handle crewkit spawned) | Candidate for reuse | Not reused; `put` refuses it and closes it | `poll` is exact on our own child. A live process that doesn't answer is handled by the `ask` deadline row |
| Matcher (history equals `seen`) | Send the delta | Fresh process, full transcript | Content the normalizer can't compare counts as no. A partial delta is never sent |
| `ask` reads a `result` event before `timeout_s` | Reply | Process exited: raise with the first stderr line, no automatic respawn | Deadline passed: close (kill) this Session's own child by its `Popen` handle, raise. The caller's `with_retry` decides any retry |
| A stream line parses as JSON | Next event | n/a | A non-JSON line raises; the adapter's `except` closes the Session (current behavior, kept) |
| `parse_invokes` | `ok` with every name bound: return `tool_calls` | No markup: return text | Unterminated invoke, empty block, or an unbound name: one retry in the session naming the problem, then `PlanReplyError`. Never returned as content |
| `tool_choice` required | Call present: return | No call: one retry, then `PlanReplyError` | Same as no |
| Pool eviction past `POOL_MAX` | Closes the oldest idle Session | n/a | In-use Sessions aren't in the pool and can't be evicted |
| `Session.close` | Closes stdin, waits 5 s, kills by handle, cleans its own `TemporaryDirectory` | n/a | Never looks up a pid or removes a path it didn't create |
| `env()` strips API keys | `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN` are gone, so the plan's sign-in bills | n/a | Other routing variables (`ANTHROPIC_BASE_URL`, `CLAUDE_CODE_USE_BEDROCK`, `CLAUDE_CODE_USE_VERTEX`) still pass through. Not fixed here; see below |
| `debug_log` append | One whole line per call under the lock | n/a | An `OSError` opening the log propagates, as it does today |

## Alternatives

**Reuse an upstream primitive.** No LangChain or Anthropic package provides a `claude -p` chat
model. There are community packages, read from their PyPI JSON on 2026-11-17 and not run:

- `langchain-claude-agent-sdk` 0.2.0, MIT, built on Anthropic's `claude-agent-sdk`. Its four
  releases all date from 2026-05-23 and none since. It calls itself alpha. Its README claims
  `AIMessage.tool_calls`, a JSON-prompting `with_structured_output`, and multi-turn through
  `resume=<session_id>`. Rejected for the demo's model client, for these reasons:
  - It pins `claude-agent-sdk<0.3`, which bundles its own `claude` binary: 337 MB at 0.2.183,
    measured with `du` in scratch. That binary isn't the one the owner signs in and updates.
  - Resume needs session transcripts on disk, the opposite of crewkit's
    `--no-session-persistence` in an empty scratch cwd.
  - By default it keeps Claude Code's preset system prompt (`append_system_prompt=True`).
  - It runs custom tools through in-process MCP. The README doesn't establish whether LangGraph or
    Claude executes them.
  - Whether it strips `ANTHROPIC_API_KEY` is unknown.

  It's the right fallback if the owner wants no crewkit code. An hour's spike against a fake tool
  would settle the open points.
- `langchain-claude-code` 0.1.0 (2025-12-02) and `langchain-claude-code-cli` 0.1.0 (2026-02-10),
  one maintainer each. The second spawns a process per call. The first package's README, as quoted
  by `langchain-claude-agent-sdk`, stashes tool calls in `response_metadata`, which breaks LangGraph
  loops. Rejected.
- Using `claude-agent-sdk` directly as crewkit's transport instead of raw `Popen`. Rejected for the
  same reasons as above: the bundled binary, and an agent loop that runs tools inside Claude Code
  rather than handing them to the graph. The stream-json protocol crewkit already drives is the
  primitive the SDK wraps.

**Do less, version 1: no tool calling.** If the hourly agent's graph is fixed (deterministic nodes
read Unity Catalog, and the model only writes the recommendation), it needs just `invoke` and
`with_structured_output`. That still needs the split and a chat model, but no `<invoke>` round
trip, no `ToolMessage` rendering and no tool-call delta. It's roughly half of `plan_chat.py`. The
weather-signal plan names a prebuilt agent, so this plan keeps tools. The owner can pick this
instead (open question 2).

**Do less, version 2: no extraction.** Have `plan_chat` import `plan_llm`, or copy it. The import
isn't possible without CrewAI. A copy duplicates the pool, so two pools would cap processes
separately and two debug logs would race. Rejected.

**Native tools through an MCP config handed to `claude -p`.** Claude would then execute the tools
inside its own loop, and the graph's `ToolNode` would never see them. Rejected; it inverts
LangGraph's control.

**Override `with_structured_output`** with JSON prompting, as `langchain-claude-agent-sdk` does.
Rejected, because enforcing `tool_choice` makes the base class's path work and leaves one
mechanism to test. Its premise, that `tool_choice` is unenforceable, holds for the Agent SDK but
not here, since this adapter parses every reply itself.

## What this does not do

- No streaming (`_stream`), no token usage (`usage_metadata` stays empty; `claude -p` result
  events carry usage, so this is a later change), and no images.
- No cap on concurrent processes. `POOL_MAX` bounds idle ones only, so a graph fanning out to
  twelve branches runs twelve `claude -p` at once. That's existing behavior.
- No idle timeout. A long-lived scheduler process keeps up to eight idle `claude` processes between
  hourly runs. A cron that starts a fresh Python each hour doesn't.
- Routing variables other than the two API keys aren't stripped (failure table).
- No LlamaIndex adapter.
- No billing guarantee. Secondary sources report that, from 2026-06-15, `claude -p` and Agent SDK
  use draws on a separate monthly credit at API rates, and one source says the change was withdrawn
  (WebSearch 2026-11-17, unverified against Anthropic's help center). Every alternative above bills
  the same way, so this doesn't choose between them.

## Size

Expected, not measured: the extraction moves about 180 lines from `plan_llm.py` to `plan.py` and
adds about 40, and `plan_chat.py` is about 230 new lines. That's past the profile's 200-line diff,
so it ships as two commits on one branch, each gated alone:

1. Extraction with no behavior change, proved by `tests/test_crewkit.py` passing unchanged plus
   `tests/test_plan.py`.
2. The chat model and the extra.

Each new module stays under 400 lines.

## Packaging

- `[project.optional-dependencies] langchain = ["langchain-core>=1.4"]`. The floor matches what
  `create_agent` in langchain 1.5.0 expects; it gets checked with `--resolution lowest-direct`.
  There's no Python cap, unlike `run`.
- `[dependency-groups] test-langchain = ["langchain-core", "langgraph", "langchain"]` for the
  integration test. `create_react_agent` has been deprecated since langgraph 1.0 in favor of
  `langchain.agents.create_agent`, so the demo and the tests use `create_agent`, and one test keeps
  `create_react_agent` because the brief names it.
- The README gets two module table rows (`crewkit.plan`, `crewkit.plan_chat`) and a `langchain`
  extra paragraph beside "The `run` extra". That's the product's design note.

## Tests

Every test runs against a fake `claude` written to a temp dir and named through `CREW_CLAUDE_BIN`
(the LangChain adapter reads it at call time) or the patched `plan_llm.CLAUDE` (the CrewAI
adapter). Each fake logs its pid, argv and every message it receives.

| Test | Layer | Path | Mechanism | Legs |
|---|---|---|---|---|
| `parse_invokes` handles several invokes, unterminated markup and JSON or string parameters, and `rest` captures text after `</function_calls>` | unit | `tests/test_plan.py` | parser | macos, core (no extras) |
| `env()` drops both API keys and keeps the rest (negative: a key set in the parent is absent in the child env) | unit | `tests/test_plan.py` | env | macos, core |
| `take` removes the Session; a second `take` with the same matcher returns None while the first is out | unit | `tests/test_plan.py` | pool exclusivity | macos, core |
| Two threads call `debug_log` 200 times; every line parses | unit | `tests/test_plan.py` | log lock | macos, core |
| `bind_tools` then invoke: markup becomes `tool_calls` with ids; a `ToolMessage` round trip sends only the rendered result | unit | `tests/test_plan_chat.py` | adapter, delta | macos, `--extra langchain` |
| Malformed markup gets one retry, then `PlanReplyError`; the content is never the markup (negative) | unit | `tests/test_plan_chat.py` | parse unknown | macos, langchain |
| `tool_choice="any"` with a text reply gets a retry, then an error; `with_structured_output(Pydantic)` returns the model | unit | `tests/test_plan_chat.py` | enforcement | macos, langchain |
| A reply with text after `</function_calls>` is not kept: the next call starts a new process with the full transcript | unit | `tests/test_plan_chat.py` | kept rule | macos, langchain |
| `create_agent` with two tool rounds against the fake binary: one process start, and the second and third messages hold only results | integration | `tests/test_plan_chat_graph.py` | real subprocess, stream-json | macos, `--group test-langchain` |
| A hand-built `StateGraph` fans out to two branches whose fake replies sleep 0.5 s, so both are in flight: two pids, and each pid's log is one coherent transcript (negative: no pid receives the other branch's messages) | integration | `tests/test_plan_chat_graph.py` | concurrency | macos, test-langchain |
| Resume from a `MemorySaver` checkpoint after `_close_pool()`: the full transcript goes to a new process and the answer completes | integration | `tests/test_plan_chat_graph.py` | checkpoint round trip | macos, test-langchain |
| The existing suite, unchanged | unit + subprocess | `tests/test_crewkit.py` | regression | macos, `--extra run --python 3.13` |

The live smoke runs on the plan, by hand only, never in a suite, and is recorded in the evidence
folder: `scripts/smoke_plan.py crewai` (one `ClaudePlanLLM` call) and
`scripts/smoke_plan.py langgraph` (`create_agent` with one `add(a, b)` tool, asserting a
`ToolMessage` and a final answer).

Fails on base: the new test files fail on `50bc13b` at import, which is a weak red, so the
mutations carry the proof. Each is saved as a patch, and each must turn a named test red:

- `m1-pool-shares`: `take` leaves the Session in the pool. Expected red: the concurrency
  integration test and the exclusivity unit test.
- `m2-keys-kept`: `env()` returns `os.environ` whole. Expected red: the env test.
- `m3-markup-as-text`: an unknown parse returns the content. Expected red: the malformed-markup test.
- `m4-no-choice-check`: drop `tool_choice` enforcement. Expected red: the enforcement test.
- `m5-prefix-unchecked`: the matcher skips the `seen` comparison. Expected red: the kept-rule test
  and the checkpoint test.
- `m6-claude-const`: `plan.argv` ignores `binary`. Expected red: `tests/test_crewkit.py`
  `PlanSession` (it would spawn the real binary; run with `PATH` stripped of `claude`).

## Verification

```sh
cd <worktree>
uv run python -m unittest discover -s tests
uv run --extra run --python 3.13 python -m unittest discover -s tests
uv run --extra langchain --group test-langchain python -m unittest discover -s tests
uv run --isolated --resolution lowest-direct --extra langchain --group test-langchain python -m unittest tests.test_plan_chat
uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir <worktree> --base v0.14.1
uv run --project ~/Developer/crews/developercrew developer gates test-layers --repo <worktree> --base v0.14.1 --plan <this plan>
uv run --project ~/Developer/crews/developercrew developer gates fails-on-base --repo <worktree> --base v0.14.1 --head <branch> --test-cmd "uv run --extra langchain --group test-langchain python -m unittest {file}"
# by hand, on the plan, after the owner's go
uv run --extra run --extra langchain --group test-langchain --python 3.13 python scripts/smoke_plan.py langgraph
```

## Upstream APIs called (for context.md)

All read from installed source in `scratch/.venv` on 2026-11-17:

- langchain-core 1.8.1: `BaseChatModel._generate`, `_llm_type`, `bind`, `bind_tools` (base
  raises `NotImplementedError`), `with_structured_output` (base binds the schema with
  `tool_choice="any"`), `AIMessage.tool_calls`, `ToolMessage.tool_call_id`, and
  `utils.function_calling.convert_to_openai_tool`.
- langgraph 1.2.22 and langgraph-prebuilt 1.1.2: `StateGraph`, `ToolNode`, `MemorySaver`, and
  `create_react_agent` (deprecated since 1.0).
- langchain 1.5.0: `langchain.agents.create_agent`.

## Open questions for the owner

1. Does his Claude account show a separate Agent SDK / `claude -p` credit? It changes the demo's
   cost line, not this design.
2. Should the agent keep tools (this plan), or move to the fixed-graph "do less" shape that needs
   only structured output?
3. Should the work ship as one release, or as 0.15.0 (extraction) followed by 0.16.0 (chat model)?
