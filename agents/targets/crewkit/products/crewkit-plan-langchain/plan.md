---
slug: crewkit-plan-langchain
target: crewkit
base: v0.14.1 (50bc13b)
stage: design
round: 2
written: 2026-11-17
revises: scratch/plan-r0.md, against review-design.md (rd1 to rd8), framing.md (fr1 to fr12) and repro-round1.md
owner_decisions: "2026-11-17: the weather-signal agent keeps full tool calling; the crewkit change ships as one release"
context: none yet (no product_intake or context_brief output; upstream APIs cited by package version as read in scratch/.venv)
layers:
  - name: unit
    path: ["tests/test_plan.py", "tests/test_plan_llm.py", "tests/test_plan_chat.py"]
  - name: integration
    path: "tests/test_plan_chat_graph.py"
tests:
  - path: tests/test_plan.py
    ci: [macos]
  - path: tests/test_plan_llm.py
    ci: [macos]
  - path: tests/test_plan_chat.py
    ci: [macos]
  - path: tests/test_plan_chat_graph.py
    ci: [macos]
  - path: tests/test_crewkit.py
    ci: [macos]
---

# crewkit-plan-langchain: the plan backend for LangChain and LangGraph

crewkit has no CI workflow at `v0.14.1`, so every leg here is local darwin. `ci: [macos]` names
where a test runs, not a CI system that collects it.

## Why

The weather-signal demo runs an hourly LangGraph agent with tools on the owner's Mac. It has to
bill the signed-in Claude plan (`targets/weather-signal/PLAN.md`, "Where the agent runs").
crewkit's plan backend reaches the plan through `claude -p`, but only as a CrewAI `BaseLLM`
(`src/crewkit/plan_llm.py`, `ClaudePlanLLM`, at `50bc13b`). That module imports
`crewai.llms.base_llm` at its top, so a LangChain adapter can use none of it without CrewAI. The
change splits the module, adds a LangChain chat model, and fixes four defects in the CrewAI path
that the round-1 review reproduced (fr1, rd6, rd7). It ships as one release, 0.15.0, in two
commits.

## Invariants

1. **A `claude -p` process gets a delta only when its context equals, turn for turn, the history
   the caller is extending, and it serves one call at a time.** A Session that answered a retry,
   or whose reply the caller won't hold verbatim, is closed instead of pooled. Otherwise a call
   goes to a fresh process with the full transcript.

   At `50bc13b` the CrewAI path breaks this: after the `_unread` retry, `plan_llm.py:212` pools a
   process that holds the bad reply and `UNREAD_ASK`, and the next call reuses it (fr1, reproduced
   by `repro-round1.md` rd2: one process start, the retry turns in its log). This release fixes it.
2. **A reply that carries tool-call markup the parser can't fully read never reaches the caller as
   content.** "Carries markup" is a loose check, not a regex match (rd1).
3. **Every call has one deadline, and every process crewkit starts is closed on every way out**:
   return, exception, `BaseException`, cancellation, and interpreter exit (rd6).
4. **A child bills the plan or the call fails.** The child gets no variable that routes it to an
   API key or another provider (rd7).

## The design

### `crewkit.plan` (new, standard library only)

This module holds the framework-neutral parts of `plan_llm.py`, each taking its inputs as
arguments.

**Session.** The stream-json process, with these changes from `50bc13b`:

- It starts with `start_new_session=True`, so the child leads its own process group.
- Stderr goes to `stderr.log` in the Session's scratch dir instead of an unread pipe; the first
  line is read on exit (should_fix 2).
- `ask(text, deadline)` takes an absolute `time.monotonic()` deadline, not a duration. The stdin
  write runs on a short-lived writer thread joined against that deadline, so a hung child can't
  block it past the bound (should_fix 2).
- Each `ask` reads the `system`/`init` event's `apiKeySource` when one arrives (the field
  `claude_agent_sdk.types.SystemInitData` documents, 0.2.183).
- `close()` closes stdin and waits up to 5 s. If the child is still running, it calls `os.killpg`
  on the child's process group, but only while `proc.poll()` is None. A live leader guarantees the
  group id is still the one crewkit created. Once the leader has exited, `close()` signals
  nothing, records the orphan in the debug log, and removes only its own `TemporaryDirectory`.

**Registry and pool.** `_LIVE` is a set of every Session not yet closed, idle or in use, held
under `_POOL_LOCK`. `_POOL` is the idle subset.

- `take(key, match) -> (Session, delta) | None` removes the first idle Session with an equal key
  whose `match(session)` returns a delta.
- `put(session)` pools a Session and pops the oldest past `POOL_MAX`. The lock covers only the pop;
  the evicted Session closes outside it (should_fix 1).
- `discard(session)` closes a Session without pooling it.
- `close_all()` is public and closes every Session in `_LIVE`. `atexit` runs it.

The key is a tuple of `(adapter, binary, model, system, stops, tool_choice)`. The full argv
follows from those, so two calls that would start different processes never share one
(should_fix 7).

**Child environment.** `env()` starts from `os.environ` and removes:

- every `ANTHROPIC_*` variable,
- `CLAUDE_CODE_USE_BEDROCK`, `CLAUDE_CODE_USE_VERTEX` and `CLAUDE_CODE_USE_FOUNDRY`,
- `AWS_BEARER_TOKEN_BEDROCK`.

It keeps `CLAUDE_CODE_OAUTH_TOKEN`, `HOME`, `PATH` and the rest (rd7). It's a denylist, not an
allowlist, because the CLI needs an open-ended set of variables (keychain access, proxies,
`CLAUDE_CONFIG_DIR`) and an allowlist that missed one would fail in ways no test here would catch.
The `apiKeySource` probe catches a key source the denylist missed: see the failure table.

**The rest of the module:**

- `argv(binary, model, system_path, extra)`, `system_file`, `PERSIST_ARGS`, and
  `cut_at_stops(text, stops)`.
- `debug_log(record)`, which writes one line under a module lock to a file created with mode 0600
  (should_fix 3). The README says what the log holds.
- `oneshot` stays in `plan_llm` (simplify 2). The chat model has no one-shot path, and
  `CREW_PLAN_PERSIST=0` there means "discard after each call".

**Markup.** `has_markup(text)` is true when any of `<function_calls`, `<invoke`, `<parameter` or
`antml:` appears outside fenced code blocks. A fenced block (between lines that open with three
backticks) is markup the model quotes, not a call (should_fix 4).

`parse_invokes(text, schemas)` returns `Parsed(prefix, calls, rest, ok)`:

- An invoke's name may be in single or double quotes.
- `ok` is false on any unclosed `<function_calls>`, `<invoke>` or `<parameter>`, on markup that
  holds no complete invoke, or on a name `schemas` lacks.
- Each parameter is decoded by its property's JSON-schema `type`: `"string"` keeps the raw text,
  and other types go through `json.loads`. When that fails, or the property is unknown, the raw
  string is kept and the tool's own validation reports it (rd1, fr4).
- `rest` is the text after the last `</function_calls>`, or after the last `</invoke>` when there's
  no wrapper.

Two renderers write transcripts back in Claude's markup. `render_calls(calls)` writes earlier
calls. `render_results(results)` writes results, and a result with `status="error"` goes inside an
`<error>` element instead of `<output>` (fr5).

### `crewkit.plan_llm.ClaudePlanLLM` (thin CrewAI adapter)

The adapter keeps `call`, `_ask`/`oneshot`, `_unread`, `UNREAD*`, the cwd note, its text delta
(moved from `Session.delta` into a matcher here) and the `returned`/kept rule.

`_as_action`, `INVOKE` and `PARAM` stay in `plan_llm` unchanged, not rebuilt on `parse_invokes`.
CrewAI re-reads `Action Input` as JSON, and the lenient behavior (an unterminated invoke becomes an
action) is what the CrewAI path has run on since 2026-10-15. A golden-output test now pins it (rd8).

Four behavior changes, each with a test that is red on `50bc13b`:

- After the `_unread` retry, the Session is discarded, not pooled (fr1).
- One deadline covers the first ask and the retry (rd6). At `50bc13b` a 2 s `timeout_s` let a
  3.4 s call through (`repro-round1.md` rd6).
- `except BaseException` discards the Session (rd6). At `50bc13b`, `except Exception` let a
  `KeyboardInterrupt` leave the child running and unpooled.
- The child environment is the new `env()` (rd7).

Compatibility with `tests/test_crewkit.py`, which stays unchanged:

- `plan_llm.CLAUDE` stays a module constant read at import and passed to `plan.argv`.
- `plan_llm._close_pool` is `plan.close_all`.
- `plan_llm` still imports `subprocess` at module level for `oneshot`.

### `crewkit.plan_chat.ClaudePlanChatModel` (new, `crewkit[langchain]`)

A `BaseChatModel` (langchain-core 1.8.1).

**Fields.** `model`, `timeout_s=1800`, `stop`, and
`binary: str = Field(default_factory=lambda: os.environ.get("CREW_CLAUDE_BIN", "claude"))`, which
reads the variable once, at construction (fr7). `_llm_type` is `"claude-plan"`.

**`bind_tools(tools, *, tool_choice=None, **kwargs)`.** This is the base signature, and it returns
`self.bind(tools=[convert_to_openai_tool(t) ...], tool_choice=<normalized>, **kwargs)`, so
`ls_structured_output_format` and `create_agent`'s `**request.model_settings` pass through (fr2,
reproduced as a `TypeError` in `repro-round1.md`). Model settings the CLI can't honor
(`temperature`, `max_tokens`) are accepted and ignored, and the README says so; `stop` is applied.

**`tool_choice`.** It's normalized at bind time (fr3). `None` and `"auto"` mean optional;
`"any"`, `"required"` and `True` mean at least one call; `"none"` means no call; a bound tool's
name, or `{"type": "function", "function": {"name": n}}`, means that tool. Anything else raises
`ValueError` at bind. The normalized choice is enforced on the reply: a reply that breaks it gets
one retry, then `PlanReplyError`.

`with_structured_output` is inherited, not overridden. The base class binds the schema with
`tool_choice="any"` and parses `tool_calls`, which works once the choice is enforced.

**`_generate`.**

- It renders the bound schemas into the system prompt and asks for Claude's
  `<function_calls><invoke>` markup, with built-in tools off (`--tools ""`), as today.
- It builds one deadline, `now + timeout_s`, for the whole call, retries included.
- A reply with no markup becomes an `AIMessage(content=text)`.
- A reply that parses `ok` becomes `AIMessage(content=prefix, tool_calls=[{name, args, id}])`.
  Ids are `plan_<uuid4 hex>`, and Claude never sees them.
- A reply with markup that isn't `ok`, or one that breaks `tool_choice`, gets one retry in the same
  Session naming the problem. The Session is then discarded whatever the retry returns
  (invariant 1). A second failure raises `PlanReplyError`.

**`_agenerate`.** Overridden to run `_generate` in the default executor with a per-call
`threading.Event`. On `CancelledError`, it sets the event before re-raising. The worker thread
checks the event when `ask` returns and discards the Session instead of pooling it (rd6,
`repro-round1.md` rd6 showed the orphaned thread pooling a Session 1.2 s after the cancel). The
thread itself still runs until the reply lands or the deadline passes. A Python thread can't be
interrupted.

**History and the matcher** (rd3, fr6).

- A Session's `seen` is the normalized history it has answered, the returned `AIMessage`
  included. Normalization works on fields, never on object identity, so a checkpointer round trip
  still matches: type, text, `tool_calls` as name/args/id, `tool_call_id`, `status`.
- A pooled Session matches an incoming history when the first `len(seen)` normalized messages
  equal `seen` and the rest are either one `HumanMessage` or exactly the `ToolMessage`s answering
  the last `AIMessage`'s `tool_calls`, with the id sets equal and each id once.
- The delta renders those trailing messages, results in the order of the `AIMessage`'s
  `tool_calls`.
- A reply the caller won't hold verbatim (text after `</function_calls>`, a stop word that cut
  text) discards the Session; there's no `returned` field on this side.
- A fresh process gets the whole history as one transcript, with earlier calls through
  `render_calls` and results through `render_results`.
- Any history where a `ToolMessage` answers no call, or an `AIMessage`'s calls lack results,
  raises `ValueError` before any process starts. The Messages API rejects the same shape. A
  partial result set authorizes nothing.

**What carries over to LangGraph:**

| Graph shape | Pool behavior | Process starts |
|---|---|---|
| `create_agent` loop, one thread | Each model call extends the last; the delta is the new results | 1 per run (expected from the CrewAI figure, not measured on LangGraph) |
| A warm pool, then two branches extending the same history | The first `take` gets the Session; the second starts fresh | 1 reused, 1 new |
| Branches join | The joined history extends neither Session | +1 |
| Resume from a checkpointer in a new process (hourly cron) | Empty pool, so the full transcript goes to a new process | 1 |
| A cancelled branch | Its Session is discarded when the reply lands | that process ends at reply or deadline |

## Failure semantics

| Probe or act | Yes | No | Unknown |
|---|---|---|---|
| `proc.poll()` on crewkit's own child | Alive: candidate for reuse | Exited: discarded | Exact on our own child; a live but silent child is the deadline row |
| Matcher | Send the delta | Fresh process, full transcript | Content the normalizer can't compare (an image block) counts as no; a partial delta is never sent |
| History well-formed (every call answered, every result matched) | Proceed | `ValueError`, no process started | n/a |
| `ask` gets a `result` before the call's deadline | Reply | Child exited: raise with the first line of `stderr.log` | Deadline passed: discard (killpg while the leader lives), raise `TimeoutError`; no automatic respawn |
| Stdin write finishes before the deadline | Wait for events | n/a | Deadline passed mid-write: same as above |
| `apiKeySource` in the `init` event | `"none"`: proceed | Any key source: discard, raise `PlanBillingError`; the reply isn't returned | No `init` event: proceed and log `key_source: null`. The denylist is the guard; this probe detects only after the fact, so it isn't a precondition |
| `has_markup` | Parse | Text reply | n/a, it's a substring check |
| `parse_invokes(...).ok` | `tool_calls` | n/a | Not ok: one retry, discard, then `PlanReplyError`; never content |
| `tool_choice` honored | Return | One retry, discard, then `PlanReplyError` | Same as no |
| Cancellation event set when `ask` returns | Discard | Pool if kept | n/a |
| Eviction past `POOL_MAX` | Pop under the lock, close outside it | n/a | In-use Sessions aren't in the pool |
| `Session.close` | stdin EOF, 5 s, killpg while the leader lives, remove its own scratch | n/a | Leader gone, group may hold orphans: signal nothing, log it |
| Interpreter exit | `atexit` runs `close_all()` over `_LIVE` | n/a | SIGTERM skips `atexit` under Python's default handler. The README tells a scheduled caller to install `signal.signal(SIGTERM, lambda *_: sys.exit(143))`; crewkit installs no handler |
| `debug_log` | One line under the lock, file 0600 | n/a | `OSError` propagates, as today |

## Alternatives

**Reuse an upstream primitive.** No LangChain or Anthropic package offers a `claude -p` chat
model. The community packages were read from their PyPI JSON on 2026-11-17 and not run:

- `langchain-claude-agent-sdk` 0.2.0 is an alpha: four releases, all on 2026-05-23. It pins
  `claude-agent-sdk<0.3`, which bundles a 337 MB `claude` (measured in scratch). Its resume needs
  on-disk transcripts, and it keeps Claude Code's preset prompt. Its README doesn't establish
  whether custom tools run in the graph or inside Claude. Rejected, kept as the fallback.
- `langchain-claude-code` 0.1.0 and `langchain-claude-code-cli` 0.1.0, rejected. The first stashes
  tool calls in metadata, per the other package's comparison; the second spawns a process per call.
- `claude-agent-sdk` as the transport: rejected. Its loop runs tools inside Claude Code.

**Reuse an upstream test harness** (fr11). `langchain-tests` 1.1.9's `ChatModelUnitTests` checks
construction, `bind_tools` and `with_structured_output` against LangChain's contract. Adopted as a
verification command, not part of the unittest suite, because it's pytest-based and crewkit runs
`unittest discover`. It lives at `tests/standard_langchain.py`, which `discover`'s `test*.py`
pattern skips, with `has_tool_calling`, `has_tool_choice` and `has_structured_output` set true. It
would have caught the round-0 `bind_tools` signature (the `m-bind-signature` mutation below,
expected red).

**Do less: structured output only.** Dropped by the owner's decision of 2026-11-17; the agent
keeps tools.

**Do less: no extraction.** A copy splits the pool and the log lock, and an import pulls in
CrewAI. Rejected.

**Native tools through an MCP config.** Claude would run the tools itself, outside the graph.
Rejected.

**Overriding `with_structured_output`.** Rejected. Enforcing `tool_choice` makes the base path work.

## What this does not do

- No streaming, no `usage_metadata`, no images.
- Model settings the CLI can't take, such as `temperature` and `max_tokens`, are accepted and
  ignored.
- No cap on concurrent processes. `POOL_MAX` bounds idle ones.
- No idle timeout for a long-lived process's pool.
- A cancelled branch's thread runs until its reply or deadline. Its process isn't killed at
  cancel time, only discarded when `ask` returns. Killing it from the event loop would race the
  reader thread.
- No signal handler installed by crewkit.
- `crewkit.llm.llm()` still returns only CrewAI models.
- No LlamaIndex adapter.
- No billing guarantee beyond invariant 4: secondary sources report a separate `claude -p` credit
  since 2026-06-15, and one says it was withdrawn (unverified).

## Packaging and README

- `langchain = ["langchain-core>=1.8,<2"]`. The floor is the highest any declared consumer
  requires (langchain 1.5.0 needs `>=1.8.0`; langgraph 1.2.22 needs `>=1.4.7`), and
  `--resolution lowest-direct` tests it (fr9).
- The `test-langchain` dependency group is `langgraph>=1.2,<2`, `langchain>=1.5,<2`.
  `--extra run` together with `--extra langchain` and this group resolved and installed together
  (`repro-round1.md`, Environment notes, Python 3.13), which settles should_fix 6.
- README:
  - module rows for `crewkit.plan` and `crewkit.plan_chat`,
  - a `langchain` extra paragraph beside "The `run` extra",
  - `crewkit.plan` added to the sentence listing what never imports CrewAI,
  - a line that `crewkit.llm.llm()` is unchanged,
  - the stripped variables,
  - the SIGTERM line,
  - the debug log's contents and mode (fr12).

## Size

Expected, not measured:

- `plan.py` about 300 lines, nearly half moved.
- `plan_chat.py` about 320 new.
- `plan_llm.py` shrinks to about 150.

Each stays under 400. If `plan_chat.py` passes 380 at build, the transcript renderers move to
`plan.py`. That's two commits in one release:

1. Extraction plus the CrewAI fixes (fr1, rd6, rd7).
2. The chat model, the extra and the README.

## Tests

Every test that runs a process uses `tests/fakeclaude.py` (fr10). It's one helper that writes a
scripted fake `claude` to a temp dir. The fake:

- logs pid, argv, the child's env names and every message it receives to `$FAKE_LOG`;
- picks replies from a JSON script by substring;
- can sleep, write to stderr, spawn a sleeping grandchild, refuse to read stdin, or emit an `init`
  event with an `apiKeySource` from `$FAKE_KEY_SOURCE`.

`tests/test_crewkit.py` and its `FAKE_CLAUDE` stay unchanged.

Skip guards follow the `test_crewkit.py` form (fr8): an import in `try`, a re-raise of any
`ModuleNotFoundError` not named for the expected package, and a `skipIf` decorator.

| Guard | Import | File | Skipped on |
|---|---|---|---|
| none | stdlib | `tests/test_plan.py` | nothing |
| `needs_run` | `crewai` | `tests/test_plan_llm.py` | core and langchain legs |
| `needs_langchain` | `langchain_core` | `tests/test_plan_chat.py` | core and run legs |
| `needs_langgraph` | `langgraph`, `langchain` | `tests/test_plan_chat_graph.py` | every leg without `--group test-langchain` |

The legs below are: **core** is `uv run python -m unittest discover -s tests`; **run** adds
`--extra run --python 3.13`; **lc** adds `--extra langchain --group test-langchain`.

Each test names the mutation that turns it red. A mutation is a hand edit saved as a patch, run,
and reverted with `git apply -R`. "Red on base" means the test fails on `50bc13b` with only the
test applied.

| Id | Test | Layer | File | Mechanism | Legs | Mutation that turns it red |
|---|---|---|---|---|---|---|
| P1 | An unclosed `<parameter>` inside a closed invoke gives `ok` false | unit | `test_plan.py` | parser | core | `m-parse-unclosed`: drop the unclosed-tag check |
| P2 | `<invoke name='x'>` parses | unit | `test_plan.py` | parser | core | `m-parse-quote`: double quotes only |
| P3 | `<function_calls>` with no complete invoke: `has_markup` true, `ok` false | unit | `test_plan.py` | markup sniff | core | `m-sniff-regex`: `has_markup` = `INVOKE.search` |
| P4 | `<invoke>` inside a fenced block: `has_markup` false | unit | `test_plan.py` | fence | core | `m-fence`: no fence stripping |
| P5 | String property `"123"` stays `"123"`, integer property `"5"` becomes `5`, unknown property keeps the string | unit | `test_plan.py` | schema decode | core | `m-json-loads-all`: `json.loads` every value |
| P6 | Each `ANTHROPIC_*`, `CLAUDE_CODE_USE_*` and `AWS_BEARER_TOKEN_BEDROCK` is absent from `env()`; `HOME`, `PATH` and `CLAUDE_CODE_OAUTH_TOKEN` stay | unit | `test_plan.py` | env | core | `m-env-two`: strip only the two keys of `50bc13b` |
| P7 | A second `take` returns None while the first holds the Session | unit | `test_plan.py` | exclusivity | core | `m1-pool-shares`: `take` leaves it pooled |
| P8 | Eviction whose `close` blocks 1 s: a concurrent `take` returns in under 0.2 s | unit | `test_plan.py` | lock scope | core | `m-evict-in-lock` |
| P9 | Two threads, 200 lines each: every line parses, file mode 0600 | unit | `test_plan.py` | log | core | `m-log-nolock`, `m-log-mode` |
| P10 | Fake refuses stdin, 2 MB message, 1 s deadline: raises in under 2 s | unit | `test_plan.py` | bounded write | core | `m-write-unbounded`: write on the caller's thread |
| P11 | Fake writes 1 MB to stderr then answers: the call completes | unit | `test_plan.py` | stderr | core | `m-stderr-pipe` |
| P12 | `close_all()` with a Session in use whose fake spawned a grandchild: both processes gone | unit | `test_plan.py` | registry, process group | core | `m-no-registry`, `m-no-pgroup` |
| P13 | Leader already exited: `close` calls no `os.killpg` (patched to record) | unit | `test_plan.py` | identity at the act | core | `m-killpg-dead-leader` |
| P14 | `init` with `apiKeySource: "ANTHROPIC_API_KEY"`: `PlanBillingError`, Session not pooled | unit | `test_plan.py` | key-source probe | core | `m-no-keysource` |
| C1 | Worker's first reply is `Final Answer:`, then the retry, then the next call: two process starts (fr1; **red on base**) | unit | `test_plan_llm.py` | retry discards | run | `m-pool-after-retry`: pool after the retry |
| C2 | `timeout_s=2`, fake replies take 1.5 s, the retry fires: `RuntimeError` (**red on base**) | unit | `test_plan_llm.py` | one deadline | run | `m-deadline-per-ask` |
| C3 | `KeyboardInterrupt` raised from `ask`: the child has exited and isn't pooled (**red on base**) | unit | `test_plan_llm.py` | `BaseException` | run | `m-except-exception` |
| C4 | Child env in a real call lacks `ANTHROPIC_BASE_URL` (**red on base**) | unit | `test_plan_llm.py` | env wired in | run | `m-env-two` |
| C5 | Golden `_as_action` outputs over closed, unterminated, wrapper-less, several-invoke, text-after and single-quoted replies, as `50bc13b` produces them (rd8) | unit | `test_plan_llm.py` | identity | run | `m-asaction-strict`: unterminated returns text (`repro-round1.md` rd8 showed the old suite green under it) |
| C6 | `m6-claude-const` check: `PlanSession` tests with a stub `claude` that exits 1 first on `PATH` | unit | `test_crewkit.py` (unchanged) | constant wiring | run | `m6-claude-const`: `plan.argv` ignores `binary` (the stub turns it red, so a mistake can't reach the real CLI) |
| L1 | `with_structured_output(Pydantic)` returns the model; `bind_tools(t, temperature=0)` is accepted | unit | `test_plan_chat.py` | bind signature | lc | `m-bind-signature`: round-0 signature |
| L2 | Each `tool_choice` form normalizes; `"bogus"` raises `ValueError` at bind | unit | `test_plan_chat.py` | normalization | lc | `m-choice-passthrough` |
| L3 | `"any"` with a text reply, and `"none"` with a call: retry, then `PlanReplyError` | unit | `test_plan_chat.py` | enforcement | lc | `m-no-choice-check` |
| L4 | Malformed markup twice: `PlanReplyError`, never an `AIMessage` whose content holds markup | unit | `test_plan_chat.py` | invariant 2 | lc | `m-markup-as-text` |
| L5 | After any retry, the next call starts a new process | unit | `test_plan_chat.py` | invariant 1 | lc | `m-pool-after-retry-lc` |
| L6 | `ToolMessage(status="error")` reaches the fake inside `<error>` | unit | `test_plan_chat.py` | error render | lc | `m-status-dropped` |
| L7 | Two calls, one result: `ValueError` and no process start | unit | `test_plan_chat.py` | partial results | lc | `m-partial-accepted` |
| L8 | Pooled Session, then a history of equal length with an earlier `ToolMessage` edited: new process (rd4) | unit | `test_plan_chat.py` | prefix check | lc | `m5-prefix-unchecked` (`repro-round1.md` rd4 showed this shape red under m5) |
| L9 | Text after `</function_calls>`: next call starts a new process | unit | `test_plan_chat.py` | kept rule | lc | `m-kept-ignored` |
| L10 | `binary=` is used; default read from `CREW_CLAUDE_BIN` at construction, not at call | unit | `test_plan_chat.py` | binary field | lc | `m-binary-at-call` |
| L11 | Same history, different `stop` or `tool_choice`: new process | unit | `test_plan_chat.py` | key | lc | `m-key-model-system-only` |
| L12 | `asyncio.wait_for(ainvoke, 0.1)` on a 1 s fake: 1.5 s later the pool is empty and the child has exited | unit | `test_plan_chat.py` | cancellation | lc | `m-cancel-pools` (`repro-round1.md` rd6 shape) |
| L13 | `CREW_PLAN_PERSIST=0`: one process per call | unit | `test_plan_chat.py` | opt-out | lc | `m-persist-ignored` |
| G1 | `create_agent`, two tool rounds: one start, and messages two and three hold only results | integration | `test_plan_chat_graph.py` | real subprocess | lc | `m-delta-full`: always send the transcript |
| G2 | Warm pool with one call, then a `StateGraph` fans out two branches extending it, fake replies sleep 0.5 s: exactly one branch reuses the pooled pid, and no pid receives the other branch's messages (rd5) | integration | `test_plan_chat_graph.py` | concurrency | lc | `m1-pool-shares` (`repro-round1.md` rd5: warm variant red, cold green) |
| G3 | `MemorySaver` resume after `close_all()`: the fresh transcript holds the earlier invoke and results, and the run completes | integration | `test_plan_chat_graph.py` | checkpoint | lc | `m-transcript-drops-calls` |
| G4 | A `str`-typed tool given `123` through `ToolNode` receives `"123"` | integration | `test_plan_chat_graph.py` | schema decode end to end | lc | `m-json-loads-all` |
| G5 | `create_agent` with middleware that sets `model_settings={"temperature": 0}` runs | integration | `test_plan_chat_graph.py` | settings pass-through | lc | `m-bind-signature` (`repro-round1.md` fr2 shape) |
| G6 | `create_react_agent` with a pre-bound model runs one round | integration | `test_plan_chat_graph.py` | `_should_bind_tools` | lc | `m-bind-raw-tools`: bind the tools unconverted |
| S1 | `ChatModelUnitTests` subclass | contract | `tests/standard_langchain.py` (pytest only) | LangChain contract | by command | `m-bind-signature` (expected red, not yet run) |

Live smoke, by hand on the plan after the owner's go, never in a suite:

- `scripts/smoke_plan.py crewai` makes one `ClaudePlanLLM` call.
- `scripts/smoke_plan.py langgraph` runs `create_agent` with an `add(a, b)` tool and asserts a
  `ToolMessage` and a final answer.

Both print the `apiKeySource` the CLI reported, which settles whether the probe sees `"none"` on a
plan sign-in.

## Verification

```sh
cd <worktree>
uv run python -m unittest discover -s tests
uv run --extra run --python 3.13 python -m unittest discover -s tests
uv run --extra langchain --group test-langchain python -m unittest discover -s tests
uv run --isolated --resolution lowest-direct --extra langchain --group test-langchain python -m unittest tests.test_plan_chat tests.test_plan_chat_graph
uv run --extra langchain --with pytest --with 'langchain-tests>=1.1,<2' pytest -q tests/standard_langchain.py
uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir <worktree> --base v0.14.1
uv run --project ~/Developer/crews/developercrew developer gates test-layers --repo <worktree> --base v0.14.1 --plan <this plan>
uv run --project ~/Developer/crews/developercrew developer gates fails-on-base --repo <worktree> --base v0.14.1 --head <branch> --test-cmd "uv run --extra run --extra langchain --group test-langchain --python 3.13 python -m unittest {file}"
# mutations: each saved as evidence/<date>/crewkit-plan-langchain/<name>.patch, run, then git apply -R
# by hand, on the plan, after the owner's go
uv run --extra run --extra langchain --group test-langchain --python 3.13 python scripts/smoke_plan.py langgraph
```

## Upstream APIs called (for context.md)

All read from installed source in `scratch/.venv` on 2026-11-17:

- langchain-core 1.8.1: `BaseChatModel._generate`, `_agenerate`, `_llm_type`, `bind`,
  `bind_tools` (base signature `tools, *, tool_choice=None, **kwargs`), `with_structured_output`
  (base binds with `tool_choice="any"` and `ls_structured_output_format`), `AIMessage.tool_calls`,
  `ToolMessage.tool_call_id` and `.status`, `convert_to_openai_tool`.
- langgraph 1.2.22 and langgraph-prebuilt 1.1.2: `StateGraph`, `ToolNode`, `MemorySaver`, and
  `create_react_agent`, deprecated since 1.0, with `_should_bind_tools`.
- langchain 1.5.0: `langchain.agents.create_agent` (`factory.py`, `bind_tools(..., **request.model_settings)`).
- langchain-tests 1.1.9: `ChatModelUnitTests`.
- claude-agent-sdk 0.2.183, read for the wire format only: `SystemInitData.apiKeySource`.

## Item map

| Id | Source | Plan change |
|---|---|---|
| rd1 | review-design must_fix 1 | `has_markup` sniff, both quote styles, `ok` false on any unclosed tag, schema decode; tests P1 to P5 |
| rd2 | must_fix 2 | Invariant 1: a Session is discarded after any retry, in both adapters; C1, L5 |
| rd3 | must_fix 3 | `seen` includes the reply; trailing results must equal the call ids exactly; partial results raise; L7, L8 |
| rd4 | must_fix 4 | Edited-history negative test L8 carries `m5-prefix-unchecked`; the checkpoint test G3 now carries `m-transcript-drops-calls` |
| rd5 | must_fix 5 | G2 warms the pool before the fan-out and asserts one reuse; `m1-pool-shares` on G2 and P7 |
| rd6 | must_fix 6 | One deadline per call, bounded stdin write, `_LIVE` registry with `close_all`, process group with killpg gated on the leader, `BaseException` discard, cancellation event; SIGTERM documented; P10, P12, P13, C2, C3, L12 |
| rd7 | must_fix 7 | Denylist of all `ANTHROPIC_*`, `CLAUDE_CODE_USE_*` and `AWS_BEARER_TOKEN_BEDROCK`, plus the `apiKeySource` probe; P6, P14, C4 |
| rd8 | must_fix 8 (unterminated half binds) | `_as_action` is left unchanged, not rebuilt; golden test C5 with `m-asaction-strict` |
| fr1 | framing 1 | CrewAI retry discards its Session, fixed in this release; C1 is red on `50bc13b` |
| fr2 | framing 2 | Base `bind_tools` signature passing `**kwargs`; L1, G5, S1 |
| fr3 | framing 3 | `tool_choice` normalized over the full set, `ValueError` otherwise; L2, L3 |
| fr4 | framing 4 | Decode by schema type; P5, G4 |
| fr5 | framing 5 | `<error>` render; L6 |
| fr6 | framing 6 | `seen` includes the reply; a reply not kept discards the Session; L9 |
| fr7 | framing 7 | `binary` field read at construction; `plan_llm.CLAUDE` kept for the CrewAI tests; L10 |
| fr8 | framing 8 | Guard table and legs column |
| fr9 | framing 9 | `langchain-core>=1.8,<2`, group floors, lowest-direct over the lc files |
| fr10 | framing 10 | `tests/fakeclaude.py` |
| fr11 | framing 11 | `langchain-tests` adopted as S1 by command; three test gaps filled by L5, G4/P5, L6 and L2 |
| fr12 | framing 12 | README sentence and lines; cancellation handled, with its residue in "What this does not do" |
| should_fix 1 | review | Evict outside the lock; P8 |
| should_fix 2 | review | Bounded write, stderr to a file; P10, P11 |
| should_fix 3 | review | Log mode 0600 and README; P9 |
| should_fix 4 | review | Fenced markup isn't a call; P4 |
| should_fix 5 | review | `m6-claude-const` run with a stub `claude` on `PATH`; C6 |
| should_fix 6 | review | Extras resolved together, per `repro-round1.md` |
| should_fix 7 | review | Pool key covers adapter, binary, model, system, stops, `tool_choice`; L11 |
| simplify 1 | review | Not taken: the owner kept tools |
| simplify 2 | review | Taken: `oneshot` stays in `plan_llm` |

## Open questions for the owner

1. Does his Claude account show a separate `claude -p` credit? It affects the demo's cost line,
   not this design.
