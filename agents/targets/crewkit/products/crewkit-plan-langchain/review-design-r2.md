# Design review, round 2: crewkit-plan-langchain

Read `plan.md` (round 2) against `~/Developer/crews/crewkit` at v0.14.1 (50bc13b), read only; no worktree made. Four small experiments ran in `scratch/review2/` (python3, stdlib, darwin; plus the round-1 venv for the schema check). No real `claude` ran. No plan code exists, so each claim about the planned code is read from the plan, not run.

## verdict

Rework before build, narrowly. Round 1's eight must-fix items are closed on paper, but the new exit and kill paths do not do what the plan says, and invariant 4 is untested on the new adapter.

## must_fix

1. **`atexit` does not run `close_all()` while a worker thread is in `ask`, so the exit guarantee (invariant 3, failure table "Interpreter exit") is false for the in-use Sessions it exists for.** `_agenerate` runs `_generate` in the default executor (plan "`_agenerate`"), and LangGraph's sync parallel branches also use executor threads. CPython joins those threads before `atexit` callbacks. Measured: a pool thread blocked 3 s, main returns, `atexit` fires at 3.0 s. Here the thread would be in `ask` for up to `timeout_s` (1800), so the child keeps billing the plan until then; the README's `signal.signal(SIGTERM, ... sys.exit(143))` only starts the same wait. A cancelled branch has the same shape (plan "What this does not do", "its process isn't killed at cancel time"). Fix: run the worker on a crewkit-owned daemon thread, and on cancel or exit kill the live leader's group directly (killpg while `poll()` is None is safe from any thread). Test: a fake that hangs, `asyncio.run` with `wait_for(ainvoke, 0.1)` in a subprocess, assert the child pid is gone before the parent exits.
   Command: `python3 scratch/review2/exit.py` prints `atexit at 3.0 s`.
2. **`close()` as specified can block forever on the hang case it is built for.** Plan "Session": close stdin, wait 5 s, then killpg. The stdin write runs on a writer thread against a child that does not read (P10). `stdin.close()` from another thread blocks on the buffer lock the stuck write holds, so the killpg is never reached. Measured: a 2 MB write to a sleeping child, `stdin.close()` from a second thread did not return in 4 s. Fix: killpg first when the deadline has passed, or close stdin only when no write is outstanding; P10 needs an assertion that the child is gone, not only that `ask` raised.
   Command: `python3 scratch/review2/stdin.py` prints `returned: False after 4.0 s`.
3. **Invariant 4 has no test on the new adapter.** P6 tests `plan.env()` and C4 tests the CrewAI wiring only; `plan_chat` could pass `os.environ` to `Session` and every test stays green. Add an L-row: a real call through `ClaudePlanChatModel` with `ANTHROPIC_BASE_URL` set, asserting the fake's logged env names; mutation `m-chat-env-inherits`. The same gap holds for the single deadline (C2 is CrewAI only), `BaseException` and `PlanBillingError` on the chat path: the plan states them for `_generate` and no L or G row has a mutation for them.
4. **The `apiKeySource` probe cannot catch what the plan says it catches.** Plan "Child environment" and failure table: the probe "catches a key source the denylist missed". The SDK's own documentation of the field (`claude_agent_sdk/types.py:1517`) lists `"ANTHROPIC_API_KEY"`, `"apiKeyHelper"`, `"/login managed key"` and `"none"`, and says `"none"` covers a claude.ai login "or a third-party cloud provider". A missed Bedrock, Vertex or Foundry variant reports `"none"` and proceeds. The denylist names three `CLAUDE_CODE_USE_*` variables; strip by prefix (`CLAUDE_CODE_USE_`, `AWS_`-bearer, `ANTHROPIC_`) or invert to an allowlist, and reword the table: the probe detects API keys only. Also unmeasured: what a plan sign-in reports. If it is anything but `"none"` every call raises `PlanBillingError`; the smoke test settles it only after the owner's go, so gate the probe behind that result.
5. **Schema decode (P5, G4) misses `anyOf`.** Plan "Markup": decode by the property's `type`. For `Optional[str]`, `convert_to_openai_tool` emits `{"anyOf": [{"type": "string"}, {"type": "null"}]}` with no `type` key (measured in the round-1 venv, langchain-core 1.8.1). A `type`-only lookup treats it as "other" and `json.loads("123")` returns `123` for a string argument, which is rd1's defect again on the commonest signature. Specify `anyOf`/`oneOf`/type lists (string wins when present, else `json.loads`) and add a P5 case for `Optional[str]`; `m-json-loads-all` already covers it.
6. **P9's `m-log-nolock` does not turn red.** Two threads, 200 small lines each, `open(..., "a")` per write, no lock: 0 bad lines (measured, `scratch/review2/log.py`). Lines near or over the 8 KB text buffer, or a held-open handle, are needed for the lock to matter. State the line size in the row.
7. **P13's mutation does not reach its code.** `m-killpg-dead-leader` removes the `poll()` check, but that check sits after `wait(5)` times out; a leader that has already exited returns from `wait` at once and never gets there, so the test with "leader already exited" is green with or without the mutation. The test must patch `proc.wait` to raise `TimeoutExpired` and `poll` to return a code, or the mutation must be "killpg unconditionally".

## should_fix

- `close_all` under `_POOL_LOCK`: if each `close` removes itself from `_LIVE` under the same non-reentrant lock, `close_all` deadlocks. Say it snapshots under the lock and closes outside; `close` must be idempotent (stdin closed twice, `cleanup` twice) because `close_all` and the worker's discard race.
- `has_markup` treats an inline code span `` `<invoke>` `` as markup, so a final answer about tool syntax goes retry, then `PlanReplyError`. An unclosed fence hides a real call and returns it as content (breaks invariant 2); `~~~` fences are not recognized. Treat an unclosed fence as not a fence, and a call that is the whole reply inside a fence as markup.
- The key's `system` must be the rendered system prompt (with the bound schemas). L11 covers `stop` and `tool_choice` only; two bound tool sets over one history must not share a Session. Add `m-key-no-tools`.
- The failure table says `TimeoutError`; C2 and `50bc13b` raise `RuntimeError`. Pick one and name it in C2.
- P10's mutation hangs the suite instead of failing; run it under a hard test timeout.
- S1 (`ChatModelUnitTests`) stays "expected red, not yet run"; run it against the round-0 signature before build so the claim is measured.
- `parse_invokes` leaves several `<function_calls>` blocks, or text between invokes, unspecified.

## simplify

- P5 and G4 share `m-json-loads-all`; keep P5 and keep G4 only for the `ToolNode` path. P9's two mutations are one row's worth.
- `m-cancel-pools` (L12) and the cancel event can go if finding 1's direct kill on cancel is taken: the discard-at-reply rule then has nothing left to do.

## Round-1 items

| Id | Status | Where |
|---|---|---|
| rd1 | not closed | "Markup": sniff and quotes closed; the `type` decode misses `anyOf` (must_fix 5) |
| rd2 | closed | Invariant 1; C1 (red on base), L5 |
| rd3 | closed | "History and the matcher"; L7 |
| rd4 | closed | L8 with `m5-prefix-unchecked`, G3 |
| rd5 | closed | G2 warms the pool; P7 |
| rd6 | not closed | deadline and registry in; exit and cancel paths fail (must_fix 1, 2, 7) |
| rd7 | not closed | denylist in; probe overclaimed, chat path untested (must_fix 3, 4) |
| rd8 | closed | `_as_action` unchanged; C5 golden |
| fr1 | closed | C1 |
| fr2 | closed | base `bind_tools` signature; L1, G5 |
| fr3 | closed | L2, L3 |
| fr4 | not closed | same as rd1 (must_fix 5) |
| fr5 | closed | L6 |
| fr6 | closed | L9 |
| fr7 | closed | L10 |
| fr8 | closed | guard table |
| fr9 | closed | floors, lowest-direct |
| fr10 | closed | `tests/fakeclaude.py` |
| fr11 | closed | S1, unrun (should_fix) |
| fr12 | not closed | cancellation residue is now a documented hang to `timeout_s` (must_fix 1) |
| should_fix 1 to 7 | closed, except 3 (P9 mutation, must_fix 6) | |
| simplify 1, 2 | closed | owner decision; `oneshot` stays |

Measured: findings 1, 2, 5, 6 (scratch scripts above), 4 (SDK source text). Read from the plan, not run: 3, 7 and the should_fix items.
