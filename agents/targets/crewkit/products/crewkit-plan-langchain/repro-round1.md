# Reproduction, round 1: crewkit-plan-langchain

Round 1 (`reviewRounds` 1). Base crewkit v0.14.1 (50bc13b) in a detached worktree (removed after); venv `scratch/repro/.venv`
(Python 3.13, crewai 1.15.28, langchain-core 1.8.1, langchain 1.5.0, langgraph 1.2.22; the five installed together without a
resolver conflict). Fake binaries and scripts: `scratch/repro/` (`fake_claude`, `fake2`, `fake3`, `r*.py`, `sketch.py`).
Everything ran on darwin. No real `claude` ran. No code from the plan exists, so items about the planned adapter run a
minimal reading of the plan's pool and matcher (`scratch/repro/sketch.py`, built on the real `crewkit.plan_llm.Session`);
a different reading of an ambiguous sentence would change those results, and each says so.

Ids: `rd1`..`rd8` are the eight must_fix items of `review-design.md`; `fr1`, `fr2` are items 1 and 2 of `framing.md`.

## rd1 reproduced (`r1.py`)
    1a unclosed param: [('path', '/a')]            <- the half-written "content" parameter is silently absent
    1b single quote  : None                         <- INVOKE does not match <invoke name='x'>, so it would be returned as text
    1c json.loads 1e5: 100000.0 null: None         <- a string argument changes type
    1e _as_action unclosed: Action Input: {"path": "/a"}
The plan's "No markup: return text" is undefined, so 1b is text under the plan as written. The coercion of 1c is the plan's
own stated rule ("each parameter is parsed with json.loads", plan.md, `crewkit.plan`).

## rd2 reproduced (`r2.py`, `fake_claude`)
A worker agent's first reply is `Final Answer:` with no tool call, which triggers the `UNREAD` retry; then the caller's next
call extends its history with the returned action.
    call1 returned to caller: 'Action: read\nAction Input: {}'
    pid 24029 got: "read the file" / "You have called no tool ... Call a tool first" / "Observation: 42"
    process starts: 1
The one process holds the bad reply and the correction, which the caller's history lacks, and was reused as if equal
(`plan_llm.py:204-212`). This is the existing CrewAI path; the plan copies it to the LangChain adapter.

## rd3 reproduced against the matcher as written (`r3b.py`)
The AIMessage carries two `tool_calls` (c1, c2); the incoming history holds one ToolMessage (c1).
    1 of 2 ToolMessages -> matcher accepted delta: ['3']
The plan's matcher text is "trailing messages, non-empty, no AIMessage", so it accepts. Caveat: the plan does not say whether
`seen` includes the AIMessage; I took `seen` = input + reply. If `seen` excluded it, the delta would contain an AIMessage and
the plan's own rule would reject every tool round, so no reading removes the partial-result case.

## rd4 reproduced (`r45.py`)
The two tests plan.md names for m5, written as the plan's rows 8 and 11 describe them (checkpoint test calls `_close_pool()`
first; kept-rule test clears `returned`):
    base : checkpoint PASS, kept-rule PASS
    m5   : checkpoint PASS, kept-rule PASS      <- both stay green with the prefix check removed
    edited-history negative (not in the plan): base PASS (new process); m5 FAIL (stale process reused)
The reviewer's added test is the one that goes red under m5.

## rd5 reproduced (`r5.py`)
    mutations none | plan row-10 (cold fan-out): (True, ['new','new'])  | warm fan-out: (True, ['reused','new'])
    mutations m1   | plan row-10 (cold fan-out): (True, ['new','new'])  | warm fan-out: (False, ['reused','reused'])
With `take` leaving the Session in the pool (m1), the planned cold-pool test is still green; only the warm-pool variant
turns red.

## rd6 reproduced, three parts (`r6a.py`, `r6b.py`, `r6c.py`)
- Retry against `timeout_s` (the existing UNREAD retry, `ClaudePlanLLM(timeout_s=2)`, fake replies of 1.5 s):
  `call took 3.4 s and did not time out`. The deadline restarts per `ask`, so a retry doubles the bound.
- Cancellation (planned shape, `run_in_executor` + `asyncio.wait_for(0.1)`): after the cancel the pool holds 0; 1.2 s later
  the orphaned thread has put its Session in: `pool size: 1`.
- SIGTERM to a parent with a call in flight (`plan_llm.ClaudePlanLLM.call`, fake that hangs, with a grandchild):
  `after SIGTERM to parent: fake claude alive: True | grandchild alive: True`. In-use Sessions are in no registry and the
  child is not in its own process group. Not tested: SIGTERM with an idle pooled Session.

## rd7 reproduced (`grep -n ANTHROPIC src/crewkit/plan_llm.py` at 50bc13b)
    226:  return {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
Only the two names; `ANTHROPIC_BASE_URL`, `CLAUDE_CODE_USE_BEDROCK` and `CLAUDE_CODE_USE_VERTEX` pass. The plan's failure
table says so itself.

## rd8 reproduced in part
`grep -n invoke tests/test_crewkit.py` returns one case (line 84-85), which has no `<function_calls>` wrapper and a closed
invoke. Mutating `_as_action` to return text for an unterminated invoke (`if not call or "</invoke>" not in text`):
    base: Ran 23 tests, OK        mutated: Ran 23 tests, OK
The unterminated-invoke change goes unseen. Not reproduced: the "invoke outside `<function_calls>` would now be rejected"
half; the one existing case is wrapper-less and a mutation requiring the wrapper fails it (`FAIL: test_a_reply_in_tool_call_
markup_becomes_an_action`), so that half is pinned today, if the plan's parser keeps accepting wrapper-less text.

## fr1 reproduced
Same run as rd2 (`r2.py`): the session returned to the pool at `plan_llm.py:212` holds the retry turns.

## fr2 reproduced for `with_structured_output`; `create_agent` only conditionally (`r3.py`)
A `BaseChatModel` subclass with the plan's `bind_tools(tools, *, tool_choice=None)`:
    with_structured_output: TypeError M.bind_tools() got an unexpected keyword argument 'ls_structured_output_format'
    create_agent(response_format=S) and create_agent(ToolStrategy(S)): ran OK
    create_agent with middleware setting model_settings={"temperature": 0}: TypeError ... unexpected keyword argument 'temperature'
`create_agent` passes `**request.model_settings` (`factory.py:1481,1490`), empty by default, so it fails only when a
setting or middleware sets one. The finding's `create_agent` half holds only under that condition.

## Environment notes
- First `uv pip install` lacked `crewai-tools`; six `Builder` tests errored until it was added (`ModuleNotFoundError`), so the
  baseline of 23 tests OK above is with the `run` extra complete.
- A grandchild holding the fake's stdout pipe made `Session.close` hang in my first rd6 attempt; the pkill'd run is not
  reported, and the final scripts give the grandchild `/dev/null` stdout. Not examined further.
