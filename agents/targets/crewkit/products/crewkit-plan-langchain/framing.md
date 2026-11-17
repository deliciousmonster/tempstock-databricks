---
slug: crewkit-plan-langchain
task: framing_review
plan: plan.md as of 2026-11-17
base: crewkit v0.14.1 (50bc13b)
upstream_read: langchain-core 1.8.1, langchain 1.5.0, langgraph 1.2.22, langgraph-prebuilt 1.1.2, from the installed source in scratch/.venv
reviewer: maintainer proxy, Claude Opus (the author's model family); no second opinion ran, since no key file exists under ~/.config/developercrew/
written: 2026-11-17
---

# Framing review: crewkit-plan-langchain

Everything below was read, not run. crewkit was read at `50bc13b` in the clone (`git describe`
prints `v0.14.1`, working tree clean); LangChain was read from the installed packages the plan
names. No code was built and no test ran.

## What this review could not check

No `UPSTREAM-PRACTICE.md` exists for crewkit and no `context.md` exists for this slug, so three
things went unreviewed against a record. Parity item 1 (the notes of the touched directories and of
any directory guarding the same invariant) has nothing to check against; crewkit keeps no notes
beyond its README and docstrings, and this review read `plan_llm.py`, `llm.py`, `pyproject.toml`,
`README.md` and `tests/test_crewkit.py` in their place. Item 9 (published review checks) has none
recorded, so the commit-subject form (`crewkit 0.x.0: ...` on a release, `<area>: ...` otherwise,
from `git log`), the release path through `scripts/push.sh`, and any rule the owner holds for
crewkit but has not written down are unchecked. The plan's own "Upstream APIs called" list is the
only context brief, and it was written by the author; this review re-read each API it cites rather
than trusting it. `check.json` does not exist in the folder, so `designVerdict` was not set; the
brief allows only this file.

## Premise

The premise holds. `plan_llm.py:17` imports `crewai.llms.base_llm` at module top, so a LangChain
adapter cannot reuse the Session or the pool without CrewAI, and a copy would split the pool and
race the debug log. Extracting a standard-library `crewkit.plan` keeps the core free of framework
imports, which the README's "The `run` extra" section promises.

One clause of the stated invariant is not true of the code today. The plan says the CrewAI path
"already keeps" the rule that a process is sent a delta only when its context equals the caller's
history turn for turn. After the `_unread` retry (`plan_llm.py:204-205`, `ClaudePlanLLM.call`), the
process holds the first reply and `UNREAD_ASK`, which CrewAI's history never holds, yet
`session.seen, session.returned = turns, text` (`plan_llm.py:212`) pools it as reusable. The next
call's delta goes to a process whose context has two turns the caller lacks. The plan then adds two
more retries "in the same session" (malformed markup, `tool_choice`) to the LangChain adapter, so
the same divergence would be designed in.

## Code path and the LangChain contract

`bind_tools` as planned breaks `with_structured_output`. The plan gives
`bind_tools(tools, *, tool_choice=None)`. The base `with_structured_output`
(`langchain_core/language_models/chat_models.py`, `BaseChatModel.with_structured_output`, 1.8.1)
calls `self.bind_tools([schema], tool_choice="any", ls_structured_output_format={...})`, and
`create_agent` (`langchain/agents/factory.py`, 1.5.0) calls
`bind_tools(final_tools, tool_choice=..., **request.model_settings)`. Both pass keywords the planned
signature rejects with `TypeError`. The base signature is
`bind_tools(self, tools, *, tool_choice=None, **kwargs)`, and the kwargs must reach `self.bind`, since
`BaseChatModel` pops `ls_structured_output_format` from the call kwargs for tracing. The planned
`with_structured_output` test would catch it at build time, but the plan as written routes the
structured path through a call that cannot succeed.

`tool_choice` covers only part of LangChain's vocabulary. The plan enforces `"any"`, `"required"`
and a tool name. LangChain integrations also accept `None` and `"auto"` (optional), `True`, `"none"`
(no tool call), and the OpenAI dict form `{"type": "function", "function": {"name": ...}}`. A value
outside the set should raise `ValueError` at bind time, not pass silently as "auto".

Parameter typing loses the bound schema. `parse_invokes` runs `json.loads` on each parameter and
falls back to the string, as `_as_action` does. For CrewAI that was harmless, since `Action Input`
is re-read as JSON anyway. For LangChain the args go straight to `ToolNode`, which validates them
against the tool's pydantic schema; a `str` field whose value reads `123`, `true` or `null` arrives
as an int, a bool or `None`, and pydantic v2 rejects an int for a `str` field. The adapter holds the
bound schemas, so it can decode each parameter by its declared type and keep strings as strings.

`ToolMessage.status` is dropped. A `ToolMessage` carries `status: "success" | "error"`
(`langchain_core/messages/tool.py`), which `ToolNode` sets when a tool raises and errors are
handled. `render_results` should render an error result as one, in Claude's own markup, or the model
reads a traceback as a successful result.

The matcher's `seen` is underspecified. The CrewAI matcher keeps the history without the reply and
checks the next assistant turn's text against `returned`. The LangChain matcher compares the first
`n` incoming messages with `seen`, so `seen` has to be the normalized input plus the returned
`AIMessage`, and "returned is cleared" has no effect on a matcher that never reads `returned`. The
plan should say that `seen` includes the reply, and that a reply not kept closes the Session rather
than pooling it, which is simpler than a cleared field no one checks.

Streaming, callbacks and async are handled as LangChain expects. With `_stream` not overridden,
`BaseChatModel._should_stream` returns false and `stream()` yields the one message;
`_agenerate` falls back to `_generate` in an executor; `_get_ls_params` reads `self.model` for
`ls_model_name`. `create_react_agent`'s `_should_bind_tools`
(`langgraph/prebuilt/chat_agent_executor.py`, 1.1.2) reads names from OpenAI-style entries, as the
plan says. A cancelled `ainvoke` leaves its executor thread holding the Session until the reply
lands; that costs a process, not correctness, and belongs in "What this does not do".

`CREW_CLAUDE_BIN` gets two meanings. `plan_llm` reads it at import (`plan_llm.py:19`, patched by the
tests through `plan_llm.CLAUDE`); the plan has `plan_chat` read it at call time. One variable with two
timings will surprise someone; a `binary` field on `ClaudePlanChatModel` whose default reads the
variable at construction keeps one rule and gives the tests a field to set.

## crewkit's conventions

The skip guards are missing. `tests/test_crewkit.py` imports `ClaudePlanLLM` in a `try`, re-raises
any `ModuleNotFoundError` not named `crewai*`, and marks its classes `needs_run`. The plan's first
two verification commands run `unittest discover` over every file without the `langchain` extra, so
`tests/test_plan_chat.py` and `tests/test_plan_chat_graph.py` would fail to import on the core leg
and on the `run` leg. Each needs the same guard, keyed on `langchain_core` for the unit file and on
`langgraph` and `langchain` for the graph file, and the test table's legs column should say where
each file is skipped.

The packaging floor is not what the plan says it is. langchain 1.5.0 requires
`langchain-core>=1.8.0,<2.0.0` and langgraph 1.2.22 requires `langchain-core>=1.4.7,<2`
(their `METADATA`), so ">=1.4 matches what `create_agent` in langchain 1.5.0 expects" is wrong. The
lowest-direct command also lists the `test-langchain` group, whose entries carry no floor, so
`--resolution lowest-direct` would resolve the oldest `langchain` and `langgraph` on the index rather
than the floor the extra claims. The `run` extra pins exact versions; a looser `langchain` extra is
defensible for a library others install, but it should carry an upper bound (`<2`) and a floor that
a command actually tests.

The fake binary is written a second time. `FAKE_CLAUDE` in `tests/test_crewkit.py` already logs
starts and messages to `$FAKE_LOG`. The plan keeps that file unchanged, which rules out moving it,
but a new fake for the LangChain side belongs in a helper module the way `tests/installcase.py`
serves the install tests, so the graph tests and the unit tests share one.

The README plan matches its register: two module rows and a paragraph beside "The `run` extra".
That paragraph should also extend the sentence listing what never imports CrewAI to name
`crewkit.plan`, and say that `crewkit.llm.llm()` still returns only CrewAI models, since the plan
leaves it alone.

## Alternatives

The community packages and the Agent SDK are weighed with sources and reasons; their rejection is
argued, not assumed. One upstream primitive is missing. LangChain publishes `langchain-tests`, whose
`ChatModelUnitTests` checks a chat model's construction, `bind_tools` and `with_structured_output`
against the contract (named from knowledge, not read at a pinned version in this review). It would
have caught the `bind_tools` signature. It is pytest-based and crewkit's suite is `unittest`, so the
plan should weigh it as a row: run once from the verification commands with `uv run --with pytest
--with langchain-tests`, or say why not.

## Tests

The mutations carry the proof, as the plan says, and each names the test it turns red. Three gaps:

- No test holds the retry rule. A retry in the same session (malformed markup or `tool_choice`)
  must not leave the Session reusable, and a mutation that pools it after a retry should turn a
  named test red.
- No test passes a string parameter that reads as JSON (`"123"`) through a `str`-typed tool into
  `ToolNode`.
- No test covers a `ToolMessage` with `status="error"`, nor `tool_choice` values outside the three
  enforced ones.

The integration rows run a real subprocess against a fake binary and LangGraph's own `StateGraph`,
`MemorySaver` and `create_agent`, which is the layer the concurrency and checkpoint claims need.

## Changes

1. Restate the invariant's history: the CrewAI path does not keep it after the `_unread` retry.
   Either fix that in the extraction commit (close the Session after a retry, with a test) or record
   it as a known divergence; in the LangChain adapter, close the Session after any retry rather than
   pool it.
2. Give `bind_tools` the base signature, `bind_tools(tools, *, tool_choice=None, **kwargs)`, and pass
   the kwargs through to `self.bind`.
3. Normalize `tool_choice` over LangChain's full set (`None`, `"auto"`, `"any"`, `"required"`,
   `True`, `"none"`, a name, the OpenAI dict) and raise `ValueError` on anything else.
4. Decode invoke parameters by the bound tool's JSON schema, keeping string-typed values as strings.
5. Render `ToolMessage(status="error")` as an error result.
6. Define `seen` as the normalized input plus the returned `AIMessage`, and close a Session whose
   reply was not kept instead of clearing `returned`.
7. Read `CREW_CLAUDE_BIN` once, into a `binary` field at construction.
8. Add `needs_langchain` and `needs_langgraph` skip guards in the `test_crewkit.py` form, and fill
   the legs column with where each file is skipped.
9. Fix the extra's floor (`langchain-core>=1.8,<2` unless a command proves a lower one), give the
   test group floors, and correct the lowest-direct command so it tests the floor the extra states.
10. Put the LangChain fake binary in a shared helper module under `tests/`.
11. Add `langchain-tests`' `ChatModelUnitTests` to the alternatives with a decision, and the three
    test gaps above, each with a mutation.
12. Name `crewkit.plan` in the README's never-imports-CrewAI sentence, and add async cancellation to
    "What this does not do".

Verdict: revise
