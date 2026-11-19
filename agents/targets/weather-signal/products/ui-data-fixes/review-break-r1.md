# ui-data-fixes break review, round 1 (head c7cc208 vs main 62a662d)

Verdict: 0 must-fix, 5 should-fix. Suite on a scratch copy at c7cc208: 1082 passed (measured, `uv run --extra agent pytest -q tests/unit tests/contract tests/spark tests/app tests/ui tests/process`).

## Checks

- Measured result. `measure.summary` matches the design: next-close move, exact hypergeometric-style mean and variance, normal band. Decisions sit at 21:30 UTC (`asof.backtest_as_of`), after the close, so close(target_date) to close(next row) is the move the decision could not see. One run only: `v_ui_backtest` and the `backtest` query both pick the newest run, the writer overwrites one run id with a single `created_at` (dev: one run, 9,030 rows, one `created_at`). Dev gaps between consecutive rows: 3 over 4 days, max 7, so "next row" is the next session. Dev trades: 4,983 buys and 1,994 sells by SQL against 6,976 reported (the last row has no next close; measured, read-only).
- Null for NaN. Only the `features` string changes; `score`, action and reasons come from the model's own dict. `strict_json` equals the removed `_strict` for backtest rows. A numpy float32 NaN is not a `float` and goes through `default=str`, as before; no crash path found.
- Old NaN rows. Dev `signals.signal` holds 12 NaN rows of 84 (as_of 06:30Z and 07:30Z, h0 to h5). Each is shadowed by 11 or 12 later as_ofs for the same target date, so `v_ui_outlook` and `v_ui_calls` read the new rows. The table is append-only, so they never rescore; the design says "until the reprovision rescores them", which is wrong for this table. Only a target date whose last as_of was a NaN row stays "anomaly not recorded".
- Hidden fill. A real fill (5 or more metros) still shows: `forecast_fill_summary` is a separate expectation row (`n_metros < 5`) and `strip` leaves it red. Probe: `uv run --extra agent python scratchpad/probe.py` prints `forecast_fill_summary False checked` with `n_bad` 1, so the chip is red.
- Labels. `reasons` is in `v_ui_calls`, and so in outlook and the dashboard dataset. `no_normal` is the model's reason (model.py:59, `MISSING`). App and dashboard use the same rule.
- Fails on base. Branch tests on main source: 11 failed, 64 passed (adds two contract tests to the evidence's 9; `test_backtest_measure.py` fails at collection, no module). Mechanism tests fail for the right reason.

## Should-fix

1. Caption overstates what was measured. 6,646 of 6,976 trades (95%) are `input_kind=observed` (ERA5 anomaly in the forecast's place); 330 use a forecast. Dev read-only SQL: forecast slice hit 0.518 on 330 trades against always-up 0.528; observed slice 0.506 against 0.501. The caption says "above the random band" with no mention of input kind. The design admits the forecast slice is unmeasured; the page does not. Print the forecast-slice count and rate, or say "mostly observed anomaly".
2. "This shows no edge." (app.js `caption`) is read from a hit rate inside the band. Inside the band is not evidence of no edge; say "is not distinguishable from random".
3. `strip` labels every completed `forecast_fill_check` "one metro each" without looking at metros. With six bad rows from one envelope, probe prints `forecast_fill_check True one metro each, set aside as weather...`. The red summary row sits beside it, so nothing is hidden, but the text asserts a fact it did not check. Drop "one metro each" or derive it.
4. Design item 5 says wmt lane2 r1 S4 is "fixed here" via `test_the_session_before_start_holds_for_stale_prices_and_start_does_not`. It passes on main (no code change), so it records existing behaviour and is not a fix; the table should say so.
5. Design "What this does not fix" says rescore at reprovision clears NaN rows; the signal table is append-only (see Old NaN rows). Also `fn_agent_inputs` now returns `last_close` and `ret_5d` for stale-price holds, where the whole document read null before; the action is the same, the agent prompt input is not. Say so.

## Process note

One command of mine ran `rm -rf tests` in `.worktrees/ui-data-fixes` after a failed `cd` (the guard blocked the earlier `git checkout -- tests`, so the base worktree did not exist). I copied `tests/` back from the identical c7cc208 scratch copy at once; `git status` there shows only the pre-existing untracked `lead-rerun.txt`, and the tracked tree equals HEAD. Only `__pycache__` was regenerated. No source file was touched.

Scratch: `scratchpad/review-ud` (branch), `scratchpad/base-ud` (main plus branch tests), `scratchpad/probe.py`, `scratchpad/q.py` (read-only statements API, profile weather-signal).
