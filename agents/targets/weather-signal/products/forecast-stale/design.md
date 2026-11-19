# forecast-stale: the agent's 6 h bound holds a daily input, 2026-11-19

Branch `forecast-stale` from `ui` 0e87f7d, worktree `.worktrees/forecast-stale`. Not merged.
Evidence: `agents/evidence/2026-11-19/forecast-stale/` (`dev-sql.txt`, `fails-on-base.txt`,
`suite.txt`, `gates.txt`).

## Invariant

On a healthy decision day the agent does not call `stale_inputs` on the forecast the signal used;
it does once the signal's forecast is a daily step or more behind. `known_at` and visibility are
untouched, so live and backtest still see exactly the rows known at `as_of`.

## Cause

The bound is wrong for the input; `known_at` is not under-stated.

- Measured on dev (`dev-sql.txt` Q3, Q4): every `forecast_index.known_at` since 11-01 is a day's
  05:00Z, and at 13:30Z every target's newest row (lead `k+2` for horizon `k`) is 11-19 05:00Z.
- Read from the source: a daily row's `known_at` is the max over its 24 hourly values of
  `v - 24N h + P` (`transform.forecast_known_at`, `forecast_daily`). For the fitted lead `k+2` of
  target `d + k` that is `d 23:00 - 48 h + P = d + (P - 25) h`, the same instant for every horizon,
  and it moves one day per day. With `P = 30` it is 05:00Z. Nothing fresher exists at the fitted
  lead: lead `k+1` for the same target is known at `d+1 05:00`. A different `P` moves the hour of
  the step, never its cadence; the cadence comes from aggregating a fixed lead over a UTC day.
- Not under-stated: `P = 30` is provisional and sits above the measured boundaries (12.4 to 16.7 h,
  expected peak about 22.7 h, foundation plan R3-1), so if anything the label is later than true
  availability. The hourly ingest does land new hourly values each hour, but they complete the next
  day's row; a daily mean over a partial day would change the feature and is out of scope.
- The 6 h rule (`scorers.STALE`, `prompt.md`) was chosen in the agent plan on the premise that
  "the signal model already holds past 7 h". Read from `model.freshness`: no such rule exists; the
  signal holds only when the fitted-lead row is not visible at all. So the signal trades all day
  while the agent's band covers 11:30Z to 04:30Z, 18 of the 24 hourly runs at `P = 30`.

## The 11:30Z run

The brief's premise is partly off. Measured (`dev-sql.txt` Q1, Q5): at 11:30Z five of six `buy`
dates were downgraded `stale_inputs`, correctly under the 6 h rule (05:00 < 05:30). Only
2026-11-24 kept `buy`: its rationale is the 2026-11-25 text word for word ("hold with reason
horizon_unavailable at horizon_days 6 ... forecast_known_at null"). The model attached the next
date's reading to it, so it saw no forecast and did not downgrade. That is a date-attribution slip
by the model, not a different threshold. The 10:30Z run wrote `buy` because 04:30 < 05:00 is not
stale. This change does not fix the attribution slip; with the new bound that date's `buy` would be
right, but its rationale would still describe the wrong date. It belongs in its own slug (a check
that a rationale's horizon matches its row, or per-date tool scoping).

## Fix

`scorers.STALE` from 6 h to 30 h, the prompt's sentence to match, and the eval's planted stale
fault from `6 h 5 min` to `STALE + 5 min` so it tracks the constant.

Why 30 h: the age of the fitted-lead `known_at` at an `:30` `as_of` on its decision day is below
24 h for `P >= 25` and below `48.5 h - P` for smaller `P`. The recorded boundary samples put
`P >= ceil(16.7 + 2) = 19`, so a healthy age stays under 29.5 h; 30 h keeps every healthy hour clean
for any `P` the measurement can produce, and an age past it means a daily step was missed.

Alternatives weighed:

- 24 h: exact for `P >= 25`, but holds the 23:30Z run for any measured `P <= 24` (the plan expects
  about 25). Rejected as tied to an unmeasured value.
- A bound from `P` (`24 h + max(0, 25 - P)` and slack): exact, but puts `P` into the agent process
  and templates the prompt. Larger than the defect needs.
- Per-row age from the decision day (stale when `forecast_known_at` precedes this decision day's
  step): the right rule if a stale check ever matters beyond consistency, but no tool returns the
  decision day, and `model.freshness` already holds when the step is missing.
- Re-labelling `known_at` hourly: would put a lookahead into the backtest. Rejected.

Failure semantics: the bound only gates a downgrade the model proposes. A missing or late daily
step makes the fitted-lead row invisible, so the signal holds `stale_forecast` and the agent has
nothing to downgrade; this rule now catches only an inconsistent row older than a day and a half.

## Tests

`tests/unit/agent/test_scorers.py` (unit, linux):

- `test_daily_forecast_is_not_stale_at_any_hour[P]` for `P` 19, 25, 30, 36: every `:30` `as_of`
  over 48 h, every horizon, `forecast_known_at` built from `asof.decision_day`, `fitted_lead` and
  `known_at_forecast`; asserts the row is visible and not `stale_inputs`. Fails on base for all four
  `P` (`fails-on-base.txt`: first miss at 06:30Z for `P = 19`, 11:30Z at `P = 30`).
- `test_expected_fault` boundary rows moved to 30 h exactly (not stale) and 30 h + 1 s (stale);
  the 30 h row fails on base.
- `test_a_missed_daily_step_is_stale`: the step one day back at 12:30Z is stale. Passes on base
  too; it guards against widening the bound past a day and a half.
- `test_prompt_states_the_scorer_bound`: the prompt names the same hour count as `STALE`. Passes on
  base (both say 6); it fails if one changes without the other.

Run: `uv run --extra agent pytest -q tests/unit tests/contract tests/spark tests/app tests/ui
tests/process` (`suite.txt`), ruff check and format (`gates.txt`).

## Not covered

- Not run live: no agent hour has run on this branch, and the eval (`evals/agent/run_eval.py`) was
  not run; it calls the model. The prompt's sha changes, so the next eval records a new prompt.
- The 11-24 attribution slip above.
- `P` is still provisional; if the measured `P` comes out below 19 h the 30 h bound needs the same
  arithmetic again (`test_daily_forecast_is_not_stale_at_any_hour` will say so once `P` is added).
- `agents/targets/weather-signal/products/agent/plan.md` still states the 6 h band and the 7 h
  signal premise; the agent slug's owner should correct it when this merges.
