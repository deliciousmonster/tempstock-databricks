# backtest-stale: an observed input past 14 days holds, 2026-11-20

Branch `backtest-stale` from `main` c5ec961, worktree `.worktrees/backtest-stale`. Not merged.
Owner's word: "address the known/open issues" (2026-11-20). Evidence:
`agents/evidence/2026-11-20/backtest-stale/` (`control-on-main.txt`, `suite.txt`, `gates.txt`);
the defect's measurement is `agents/evidence/2026-11-20/presentation/wmt-backtest-staleness.txt`.

## Invariant

A backtest session trades on an observed ERA5 anomaly only when the observed day is at most
`asof.MAX_OBSERVED_AGE` (14 days) before the session. Past it, the row holds with reason
`stale_input`, and that session gives the yearly refit no example.

## Cause

Measured on dev (read-only): from 2008-01-28 to 2013-07-03 all 1,369 sessions bought on the
2007-12-27 anomaly, up to 2,015 days old, because ERA5 for 2008 to 2013 is not loaded.
`_Index.use_observed` took the latest observed day known at the decision with no bound on its age.
Of 8,641 observed calls, 7,258 lag 8 days (the ERA5 backfill delay) and a handful 11 to 14 over
holidays, so 14 days holds none of the healthy ones.

## Design

- `asof.MAX_OBSERVED_AGE` sits beside `ERA5_BACKFILL_DELAY`, with `asof.observed_stale(target,
  observed)` the one comparison (whole days, strictly greater than 14).
- `signal_backtest._row` checks it before the missing-input rule, so a stale day with no normal
  reads `stale_input`. The row keeps `input_kind = 'observed'`, its anomaly and `observed_date`, so
  `v_ui_backtest` still shows what the session would have read.
- `_feature` gives the fit NaN for a stale session, in both `rows` and `examples`. Without it, each
  refit from 2009 to 2014 learned from hundreds of copies of one anomaly.
- `summary` logs `stale_input` and `newest_stale`. The 1% missing-input share does not count
  `stale_input`, since that would fail the job on dev today (about 15% of sessions) over a gap that
  sits in the past. `check_missing` fails the run when the newest session holds on `stale_input`
  (break r1 S1): the observed feed has stopped, which a run of holds must not hide.
- The App's measure needs no change: it counts any `hold` as a day and never as a trade, and the
  caption's input-kind counts are trades, so they drop by the held sessions. `app.js` `REASONS`
  reads `stale_input` as "observed weather over 14 days old" (break r1 S3). Only a live call's
  hold reason renders there, and live never writes `stale_input`; History reads no `reasons`.
- `docs/design.md` keeps its 2013 WMT counts, marked as counted before this rule, and drops the
  retired stock's name, which `test_retired_tickers` flags on main as well (break r1 S4).

## Training

Changed. `train.fit` fits on `signal_backtest.examples`, which now drops stale sessions, so the
champion's training set loses any frozen copies in its window and the next `train` run will
likely register a new model version, which then changes live scores (break r1 S2; expected, not
run).

## Live scoring

Unchanged, read from the source: `features.build` reads only the fitted-lead forecast row for
its own target, through `asof.visible`, and has no observed fallback; `score.frame` calls only it.
A live forecast's age is the agent scorer's 30 h bound (`agent/scorers.STALE`), which this change
leaves alone.

## Tests (each fails on main; `control-on-main.txt`)

| Layer | Test |
|---|---|
| unit | `tests/unit/test_signal_backtest.py`: 14 days sells, 15 holds `stale_input`; the rule at 8, 14, 15, 2,015 days; a stale session gives the fit no example; a past stale gap is logged and outside the 1% share; a stale newest session fails the run at 15 and 400 days; the summary keys |
| unit | `tests/unit/ui/test_reason_phrases.py::test_the_backtest_stale_reason_has_a_phrase` |
| spark | `tests/spark/test_backtest_stale.py`: a frozen ERA5 table (last day 2007-12-27) through `jobs.backtest_inputs` and `v_ui_backtest`; 7 buys to 2008-01-10, holds from 2008-01-11 |
| app | `tests/app/test_backtest_measure.py::test_sessions_held_on_a_frozen_observation_are_days_not_trades` |

## Not fixed

- ERA5 for 2008 to 2013 is still not loaded; the rows hold instead of trading, so History shows a
  six-year gap in trades until the backfill lands and the job reruns.
- Not deployed, and the backtest job was not rerun on dev; the new figures there are expected, not
  measured.
- The History page does not name the held sessions or their reason; its query reads no `reasons`.
- A dead ERA5 feed while forecasts still arrive is not caught: the newest session reads the
  forecast and never consults the observed table.
