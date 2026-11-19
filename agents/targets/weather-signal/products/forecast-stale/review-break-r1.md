# forecast-stale: break review, round 1

Read against `278b617` (branch `forecast-stale`, base `ui` 0e87f7d), on a detached scratch copy.

## Verdict

0 must-fix. 4 should-fix. The change does what the design says for `P >= 19`; the suite passes.

## Measured

- Suite `uv run --extra agent pytest -q tests/unit tests/contract tests/spark tests/app tests/ui tests/process`: 1048 passed (darwin).
- Fails on base: the branch's `test_scorers.py` run against `ui` source gives 5 failed, 23 passed. Failing:
  `test_expected_fault[kw1-None]` (30 h exactly) and `test_daily_forecast_is_not_stale_at_any_hour` for P 19, 25, 30, 36. The 30 h + 1 s row,
  `test_a_missed_daily_step_is_stale` and `test_prompt_states_the_scorer_bound` pass on base, as the design says.
- Sweep (scratch script, `asof.decision_day`, `horizons`, `fitted_lead`, `known_at_forecast`, every `:30` hour over 48 h, visible rows only):
  false `stale_inputs` for every P from 0 to 18 (P = 18 at 23:30Z, age 30.5 h; P = 12 from 17:30Z); none for P 19 to 40, 48, 72.
- No lookahead: the diff touches no `known_at`, `visible` or feature code. `scorers.STALE` is read only by `scorers.py`, `run_eval.py` and the test.
- Prompt and scorer agree: prompt says 30 h and "exactly 30 hours is not stale"; no prompt sha is pinned anywhere (`prompt_sha()` is computed and stored per run).
  The eval's stale fixture is now `STALE + 5 min` (30 h 5 min), and its other faults carry `forecast_known_at` 2 h before `as_of`; consistent.

## Missed daily ingest (read from source, not run live)

The agent cannot catch it, with either bound. `forecast_known_at` is the known_at of the fitted-lead row for the current decision day, so a visible
row's age is a function of the hour (under 24 h for P >= 25, under `48.5 h - P` below). A missing daily step leaves that row invisible, and
`model.freshness` holds the date as `stale_forecast` at the first run after the step hour (05:30Z at P = 30), before any agent call; the agent sees
`signal_action = hold`, and `expected_fault` returns `None` for hold. So the 30 h rule is unreachable on real rows for P >= 19; it fires only on a
planted row. Detection lag of a missed ingest is zero runs, owned by the model hold, not by this bound. The design's closing line ("catches only an
inconsistent row older than a day and a half") is true but overstates what can occur.

## Should-fix

1. **S1, the bound is a constant tied to an unguarded P.** `--p-hours` (`jobs.py:51`, `ingest/job.py:186`) accepts any int; P <= 18 makes the rule false-stale
   on healthy hours (sweep above). `check_report.forecast_timing` flags `boundary + 2 h > P`, and the fill signature tolerates a mistype down to 11 h
   (`docs/design.md:94`). Cheap guard: a test asserting `config.P_PROVISIONAL_H >= 19`, or derive the bound from P (`24 h + max(0, 25 - P) h + slack`).
2. **S2, `products/agent/plan.md` still says 6 h.** Lines 400 (rule and the "signal holds past 7 h" premise, which the design shows is false) and 943
   ("6 h exactly is not stale"). The design leaves it to the agent slug's owner; it should be fixed on this branch, since the premise is now refuted.
3. **S3, `test_a_missed_daily_step_is_stale` models a state that cannot occur.** It builds a row one day behind the decision day at 12:30Z; no code path
   yields it. It still guards the bound against widening past 36 h, but the test name claims a missed-ingest detection the system does not do. Rename, or
   say in the docstring that it checks the scorer only.
4. **S4, comment and prompt cite P >= 19 as a fact.** The `scorers.py` comment ("at P >= 19 ... under 29.5 h") rests on the measured 16.7 h plus 2 h margin; say
   "while P >= 19" and point at S1's guard.

## Not reproduced / out of scope

- Eval not run (calls the model); the prompt text changed, so the next eval records a new `prompt_sha`.
- No live Databricks query was made in this round.

Scratch script: `scratchpad/sweep.py` (imports only `weather_signal.asof` and `agent.scorers`).
