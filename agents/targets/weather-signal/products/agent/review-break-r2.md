---
slug: agent
task: break_change
round: 2
read_against: d31fb03 (branch agent), diff base e3cbd47; merge of ui c00ab98 into a scratch copy
written: 2026-11-18
---

# agent, break_change round 2

## Ran

- Detached scratch worktree at `d31fb03`, `uv sync --frozen --extra agent`, `uv run --frozen --extra agent pytest tests/unit tests/contract tests/process tests/spark tests/app tests/ui -q`: 788 passed. Measured on darwin.
- Second scratch worktree, `d31fb03` plus `git merge c00ab98`: merges with no conflict; the same command gives 823 passed, 1 failed (M1 below). Measured.
- Not run: `tests/integration` (Databricks), launchd, any LLM call.

## Must-fix

### M1. After the WMT merge the agent still explains and prices CDW

`src/weather_signal/agent/store.py:18@d31fb03` sets `TICKER = "CDW"` and `store.py:103` binds it to `fn_prices(:t, :d)`; `src/weather_signal/agent/prompt.md:1@d31fb03` tells the model "a deterministic trading signal for CDW stock"; `src/weather_signal/agent/tools.py:158@d31fb03` describes `get_prices` as CDW closes. On `ui` c00ab98 `config.PRIMARY` is `WMT`, so the tool returns no rows (read from source, not run against Databricks) and the model is told the wrong stock. A wrong agent call, in the bar. The merge is textually clean, so git does not flag it.

```
git worktree add --detach <wt> d31fb03 && cd <wt> && git merge --no-edit c00ab98
uv sync --frozen --extra agent && uv run --frozen --extra agent pytest tests/unit/test_retired_tickers.py -q
```

Output: `1 failed`; hits include `src/weather_signal/agent/prompt.md:1`, `store.py:18`, `tools.py:158`. Fix: take the ticker from `config.PRIMARY` in `store.py`, `tools.py` and the prompt; `tests/integration/agent/test_agent_identity.py:36` also names `'CDW'`.

## M1 of round 1: holds on every path (read from source and the unit test, not a live call)

- Unset or `direct`: crewkit `resolve_route` returns `direct` (`crewkit/agent_sdk.py:88`); `route.py:142@d31fb03` writes `direct`, `fallback_reason` NULL. `test_first_attempt_keeps_the_route_crewkit_took` passes.
- `databricks-gateway`: written as `databricks-gateway`.
- Gateway pre-check failure: only `DatabricksGatewayUnavailable` falls back (`route.py:55`); the second session runs with `route="direct"` and `as_fallback` labels `direct_fallback` with the reason (`route.py:50`). Refused or unavailable on the retry, or no budget: `none` with the reason kept.
- Mid-turn failure: `run_turn` returns a `Turn` with status `error`, `bound` or `process`; the route stays as taken, no fallback. 
- `direct_fallback` is written in one place (`route.py:51`) and always with a reason, so `fallback_has_reason` accepts every row the code writes. Crewkit yields only `direct` and `databricks-gateway`; `LLM_ROUTES` covers both.

## Checks and reconcile

- `route_valid` and `llm_route_valid` are supersets of the old list, so rows kept by a guard repair pass; `reconcile_plan` replaces a changed constraint (`test_reconcile_adds_missing_replaces_changed_leaves_matching` passes). `fallback_has_reason` fails on an existing table only for a row that has `direct_fallback` with NULL reason: that is exactly what `ee139d9` wrote for an unset manual run. A table that took such a row stops `setup` at the ALTER. Not run on Databricks; expected.
- Reconcile: a refused row stays in `runs.jsonl` with its deadline file, the others insert and their lines drop; `has_row` filters on the next hour, so a row is not inserted twice and none is lost. `test_reconcile_guard.py` passes. This hour's own row is outside the new try.

## Should-fix

- S1. A row the table rejects permanently (the `ee139d9` case above, or an unknown column) is retried and warned every hour, and its line never leaves `runs.jsonl`. Needs a count or an age cap; `hour.py:204-211@d31fb03`.
- S2. The r1 should-fixes S1, S2, S3 and S6 are unchanged; S4 and S5 are addressed.

## Review checks

`UPSTREAM-PRACTICE.md` is not recorded for this target; none applied.
