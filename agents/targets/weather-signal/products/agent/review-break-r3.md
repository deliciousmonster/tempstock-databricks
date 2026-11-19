---
slug: agent
task: break_change
round: 3
read_against: f6e957a (branch agent, based on ui c00ab98)
written: 2026-11-18
---

# agent, break_change round 3

## Ran

- Detached scratch worktree at `f6e957a`; `c00ab98` is an ancestor, so no merge step. `uv sync --frozen --extra agent`, then `uv run --frozen --extra agent pytest tests/unit tests/contract tests/process tests/spark tests/app tests/ui -q`: 826 passed. Measured on darwin.
- Mutation: `git diff f6e957a~1 f6e957a -- src` applied in reverse on the scratch copy. `tests/unit/agent/test_primary_ticker.py` (2 tests) and `tests/unit/test_retired_tickers.py` fail; with the change back, all pass. Measured.
- Not run: `tests/integration` (Databricks), launchd, any LLM or vendor call.

## Must-fix

None reproduced.

## WMT end to end (read from source on c00ab98/f6e957a, not run against Databricks)

- `fn_prices(ticker STRING, days INT)` returns `trade_date, close, known_at` (`src/weather_signal/setup.py:96-99`). `SparkStore.prices` (`store.py:98-101`) does `SELECT *`, binds `:t` to `config.PRIMARY` (`WMT`) and adds `ticker`. Every column it reads exists; `ticker` is not a function column, so the added key cannot collide.
- `fn_agent_inputs` (`setup.py:100-113`) reads `forecast_anomaly_c`, `forecast_known_at`, `last_close` and `{STOCK_RET_5D}` (`stock_ret_5d`) from `gold.signal.features`. `features.py:78-85` writes `last_close` and `{key(t)}_ret_5d` for the primary only, with `key(PRIMARY)` = `stock`, so the same names reach `get_inputs` and the prompt's `ret_5d`. The ui views read the same keys (`ui/views.py:55-58`).
- No `CDW` remains under `src/`; the only hits are price-payload fixtures and their tests.

## Prompt filling

`options.prompt_text` uses `str.replace("{ticker}", PRIMARY)` (`options.py:27@f6e957a`), not `format`, so a literal brace anywhere else in `prompt.md` cannot raise or be eaten. The file holds one brace pair, the placeholder. `prompt_sha` hashes the rendered text, so it changes with the stock, as intended. Probe: the rendered line 1 is "...signal for WMT stock...", no `{` or `}` left. Measured.

## Round 1 route fixes after the rebase

`test_route.py`, `test_run_log.py`, `test_reconcile_guard.py` and `test_setup_ddl.py` pass in the 826. The r2 reading of the unset, `direct`, gateway, fallback and mid-turn paths is unchanged: `route.py` and `hour.py` are untouched by `f6e957a` (`git show --stat f6e957a`).

## Should-fix

- S1. `test_prompt_and_tool_name_the_primary` asserts no brace only on line 1 (`tests/unit/agent/test_primary_ticker.py:41@f6e957a`). A second placeholder added later passes unfilled. Assert `"{ticker}" not in text`.
- S2. r2 S1 (a permanently rejected row is retried every hour, `hour.py:204-211`) and r1 S1, S2, S3, S6 stay open.

## Review checks

`UPSTREAM-PRACTICE.md` is not recorded for this target; none applied.
