# Design review: crewkit-plan-langchain

Reviewed `plan.md` against `~/Developer/crews/crewkit` at `v0.14.1` (50bc13b), read only. Nothing in the clone was run; the three regex reproductions below ran as a standalone `python3` script over copies of the `INVOKE` and `PARAM` patterns. `context.md` and `UPSTREAM-PRACTICE.md` do not exist, so this review checked neither the plan's claims about LangChain, LangGraph and langchain-core against a context brief, nor its fit with the maintainers' practice. Those upstream citations (langchain-core 1.8.1, langgraph-prebuilt 1.1.2, langchain 1.5.0) were not re-read; they stay the plan's own claims. Dependency resolution of `--extra run` with `--extra langchain` (the smoke command) was not tried.

## verdict

Rework before build. The pool's take/put exclusivity is sound as read (`plan_llm.py:240-245` removes under the lock). The holes are in what the plan leaves unspecified around it: markup detection, the in-session retry, partial tool results, cancellation, and tests that cannot go red for the mutations they are assigned.

## must_fix

1. **"No markup: return text" has no definition, and the parser's own patterns are narrower than what Claude can emit.** Rule 2 (markup never reaches the caller as content) holds only if "markup present" is a loose sniff and not "the regex matched". Measured with the plan's patterns (`plan_llm.py:22-23`, carried into `parse_invokes`):
   - `<invoke name='x'>` (single quotes) does not match `INVOKE`, so it would be returned as text.
   - An unclosed `<parameter>` inside an otherwise closed invoke is dropped by `PARAM.findall`, so `ok` is true and the tool runs with a missing argument.
   - `json.loads` fallback turns the string `1e5` into `100000.0` and `null` into `None` for a string-typed argument (`plan_llm.py:38`).
   Fix: define markup presence as any of `<function_calls`, `<invoke`, `<parameter`, `antml:` in the reply; set `ok` false on any unclosed tag; coerce a parameter against the bound tool's schema, not by `json.loads`.
   Command: `python3 - <<'E'` with `INVOKE`/`PARAM` copied from `src/crewkit/plan_llm.py:22-23` at 50bc13b, applied to `<function_calls><invoke name="w"><parameter name="path">/a</parameter><parameter name="content">half` (prints `[('path','/a')]`), to the single-quoted form (prints `None`), and to `json.loads("1e5")`.

2. **The in-session retry breaks the plan's own invariant.** The process then holds the bad reply plus the correction turn, which the caller never will; "context equals, turn for turn" no longer holds, and the plan does not say `returned` is cleared after a retry. The CrewAI path already has this defect (`plan_llm.py:204-212`, the `UNREAD` retry sets `seen` from the retried turn), so the plan copies a divergence it states it forbids. Fix: clear `returned` after any retry, or retry in a fresh process, and add a test that a call after a retried one starts a new process.
   Command: read `plan_llm.py:204-212`; no run reproduces it without a fake that returns bad markup first.

3. **The matcher accepts partial tool results and says nothing about where the reply is compared.** The delta is "trailing messages, non-empty, no AIMessage". If the last AIMessage carried two `tool_calls` and one `ToolMessage` is present, that delta is accepted and the model answers on half its results. The plan also never says whether `seen` includes the AI reply; the CrewAI matcher compares the reply separately through `returned` (`plan_llm.py:119-121`), and the LangChain matcher has no stated equivalent, nor does it say where the pending calls come from when the AIMessage is in the prefix and not the delta. Fix: require the delta's `ToolMessage` ids to equal the last AIMessage's `tool_calls` ids exactly, with the rendered reply compared against the process's stored raw text.
   Command: read `plan.md` section "`plan_chat.ClaudePlanChatModel`", matcher bullet, against `plan_llm.py:114-128`.

4. **The matcher has no negative test, and m5's named reds do not exist.** The checkpoint test calls `_close_pool()` first, so the pool is empty and nothing is matched, with or without `m5-prefix-unchecked`. The kept-rule test clears `returned`, so it starts fresh under m5 too. Add: pool a Session, then call with a history that shares length n but differs in an earlier message (an edited `ToolMessage`, a forked checkpoint), and assert a new process.
   Command: read `plan.md` "Tests", rows 8 and 11, and the m5 line.

5. **The concurrency test cannot see the race it names, and m1's red on it is false.** Two branches fanned out from a cold pool both start fresh whether or not `take` removes the Session, so `m1-pool-shares` leaves it green. Warm the pool with one call, then fan out two branches that both extend that history, and assert exactly one reuses the pooled pid. Only the unit exclusivity test is a real red for m1 today.
   Command: read `plan.md` "Tests", row 9, and the m1 line.

6. **Cancellation and orphans.** `_agenerate` runs `_generate` in an executor; a cancelled branch (a LangGraph sibling failure, `asyncio.wait_for`) leaves that thread blocked in `ask` for up to `timeout_s` (default 1800), and it then calls `put` and returns a Session to the pool. `except Exception` at `plan_llm.py:206` does not run for `BaseException`. In-use Sessions are in no registry, so `atexit` (`plan_llm.py:153-157`) closes only the idle pool, and SIGTERM from a cron wrapper skips `atexit` entirely. `close` kills the direct child by handle only (`plan_llm.py:139`). One retry makes the worst case 2 x `timeout_s`, longer than the hourly period. Fix: track live Sessions, close them on exit and cancellation (`BaseException`), make `timeout_s` a single deadline across retries, and start the child in its own process group.
   Command: read `plan_llm.py:97-146,153-157,201-208`; the cancellation path is read, not run.

7. **Routing variables defeat the plan's only purpose.** `env()` strips two keys (`plan_llm.py:226`); `ANTHROPIC_BASE_URL`, `CLAUDE_CODE_USE_BEDROCK`, `CLAUDE_CODE_USE_VERTEX` and the like still pass, so an unknown routing state silently bills somewhere other than the plan. The demo runs on a machine that plausibly sets some of them. "Not fixed here" is a choice to ship without the guarantee the Why section is written around. Fix: build the child env from an allowlist, or strip these too and test it.
   Command: `grep -n "ANTHROPIC" src/crewkit/plan_llm.py` at 50bc13b shows only the two names.

8. **CrewAI identity is asserted, not tested.** `_as_action` rebuilt on `parse_invokes` changes behaviour exactly where the old code was lenient: an unterminated invoke (`INVOKE` ends with `|$`, `plan_llm.py:22`) became an Action and would now be `ok` false; an invoke outside a `<function_calls>` block was accepted and would now not be. The suite holds one `_as_action` case (`tests/test_crewkit.py:84`), so "existing tests unchanged" does not pin these. Fix: keep the old `_as_action` as an oracle in a test and compare outputs over a corpus (closed, unclosed, no wrapper, several invokes, text after).
   Command: `grep -n "invoke" tests/test_crewkit.py` at 50bc13b returns the one case.

## should_fix

- `put` closes the evicted Session inside `_POOL_LOCK` (`plan_llm.py:213-216`), up to 5 s while every other branch's `take` waits. Pop under the lock, close outside it. `_close_pool` does the same at exit.
- `ask` writes to stdin before the deadline starts (`plan_llm.py:98-100`); a large transcript to a hung child blocks with no bound. Stderr is a pipe nobody reads, so a chatty `--verbose` child can fill it and stall.
- `debug_log` records system prompt, tool results and replies in cleartext with default file mode; create it 0600 and say so in the README.
- A text reply that quotes `<invoke>` markup in a final answer is parsed as a call; say how a final answer about tool syntax is told apart from a call.
- `m6-claude-const` red spawns the real `claude` unless `PATH` is stripped; run it in a worktree with a stub `claude` that exits 1, so a mistake cannot make a `claude -p` call.
- The smoke command combines `--extra run` and `--extra langchain`; the plan never resolves them together.
- `stop` given at invoke time and the unread `tool_choice` string form are not stated as matcher inputs; the matcher compares model and system only, not argv or binary.

## simplify

- Do-less version 1 (structured output only) removes `render_calls`, the `ToolMessage` join, the delta and findings 3 and 4. The weather-signal agent's graph is deterministic by the plan's own description; ask the owner before building the tool path.
- Two commits at about 230 lines each is fine; `plan.py`'s `oneshot` has no LangChain caller and can stay in `plan_llm` until one exists.
