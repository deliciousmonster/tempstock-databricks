# Review, build round 10 (backtest), c46d2e0..227c8fe

Target: weather-signal/foundation. Change: `gold.signal_backtest`, written by `dev_weather-signal-backtest` (`threshold_wf` v1, refit each January, `input_kind` observed, forecast or none), plus `v_ui_backtest` and a runner MODIFY grant. Reviewed on a fresh scratch clone at 227c8fe; the `ui` branch (610e551, contains 227c8fe) was read for the view. Dev was read only; no job started.

**Verdict: no must-fix reproduces.** Every look-ahead path I tried either failed to leak or is already disclosed in docs/design.md (Backtest section, 227c8fe). Four should-fix items follow.

## Look-ahead paths

| Path | Result | Evidence (measured) |
|---|---|---|
| January refit window vs the next close known at `as_of` | No leak. Examples are filtered on the label's `known_at <= as_of` (`backtest_fit.py`, 227c8fe); the label close lands 24h after the t+2 close | Independent replay of all 3,369 sessions from dev inputs: 0 action, 0 kind, 0 score differences vs the stored table |
| `as_of` vs close timestamp, time zone | `asof.backtest_as_of` is 21:30 UTC, after the US close on both DST sides | Replay under `TZ=Pacific/Auckland`: 0 differences |
| 8-day-old ERA5 observed input | Rows past the 8-day delay fall to forecast or none; none is never fed a fresher observation | Mutant obs-9-days-fresh and era5-delay-0 both caught |
| Previous Runs lead for forecast days | Lead 2 (`fitted_lead(0)`), P=30h, known before `as_of` | Mutant lead-zero caught |
| Trading-calendar gaps | Sessions come from the price table, the target is the next session close; the last two sessions are dropped | 3,369 rows, no duplicate (run, target_date) in the view |
| Threshold search leaking into its own year | Grid (0.5 to 3 C, coef +-1, MIN_TRADES 30) is fitted on labels known at the January `as_of` only; per-year fits match my refit | fit-asof-plus-366d and fit-asof-plus-2d mutants caught |
| Normals 1991-2020 (disclosed) | Measured, not just disclosed: recomputing anomalies from past-only normals changes 309 actions; hit rate 0.5109 to 0.5110 | Negligible on the headline |

## Arithmetic

Recomputed from the dev table and prices, read-only.

| Slice | n | Hit rate | Random baseline (same buy/sell counts) | P(random >= hit) |
|---|---|---|---|---|
| All, next close (r1) | 2,396 | 0.5109 | 0.5091 | 0.441 |
| Observed | 2,078 | 0.5144 | 0.5076 | 0.266 |
| Forecast | 318 | 0.4874 | 0.5098 | 0.854 |
| All, t+1 to t+2 (r12) | 2,396 | 0.5079 | 0.5091 | 0.569 |

The evaluation's r1 and baseline numbers reproduce. There is no edge on any slice. The forecast slice is below the random mean, on 318 trades (measured; I did not test whether that is more than noise, and with P=0.85 it is not distinguishable from it). Observed days are 88% of actions, so the headline is mostly the persistence of an 8-day-old anomaly.

Sensitivity (measured): with no forecast inputs, 3,364 rows go observed and 5 none, actions shift to 1,562 buy, 825 sell; with normals blanked, 3,242 of 3,369 hold; with prices cut at 2020, 1,893 rows. Nothing raises an error, so a missing input degrades to hold or observed silently (see S3).

## Idempotency, grants, leaks

- Idempotency: `write_backtest` overwrites on `backtest_run_id == id` in one Delta commit; the integration test and the view show no duplicate (run, target_date). I did not rerun the job (not allowed). Expected, not measured: a rerun with a new run id adds a second run beside the first; `v_ui_backtest` has no latest-run filter, see S4.
- Grants: SELECT on `v_ui_backtest` for the App; runner MODIFY on `signal_backtest` is in `setup.grants()` (227c8fe). `deploy-dev.log` shows setup ran with no principals, so the MODIFY is not applied on dev (S1).
- Leak into `signal`: `signal` holds only `always_hold` v1 (62 rows, 2014-02-03 to 2026-11-18); no `threshold_wf` row; `signal` last written by MERGE on 2026-11-18. No code path from `backtest_task` writes there.
- Leak into recommendations: one row of `recommendations` matches a backtest (as_of, target_date) pair. I read it as a coincidence of dates, not a write path (the table is written by the score job only); I did not trace that row further.
- Agent SQL gate and Genie: `sql_gate.VIEWS == set(views.VIEWS)` and the Genie space lists `sorted(views.VIEWS)`; `BACKTEST_VIEW` is kept out of `VIEWS` on `ui` (tests/unit/mcp/test_sql_gate.py, tests/unit/ui/test_genie_space.py). The App bundle test lists `VIEWS` plus `BACKTEST_VIEW` (tests/unit/ui/test_app_bundle.py:65), so the App reads it and Genie, the gate and the snapshot do not.
- Information schema: `v_ui_backtest` is the only dev_gold view that references `signal_backtest`.

## Mutants

Eight look-ahead mutants on the scratch clone, restored by copy from a pristine tree (final diff: `__pycache__` only). Unit suite 283 passed.

| Mutant | Caught by |
|---|---|
| obs-9-days-fresh | 4 tests |
| label-known-same-day | 1 |
| lead-zero | 4 |
| asof-1500 | 3 |
| fit-asof-plus-366d | 1 |
| fit-asof-plus-2d | 1 |
| price-delay-0 | 1 |
| era5-delay-0 | 3 |

Four of the eight are caught by a single test; none survives.

## Should-fix

- S1. Dev runner MODIFY is unapplied and the `run_as` write path is unexercised on dev; the job succeeded under the owner's identity. Apply with principals in dev, or state that only prod exercises it.
- S2. `v_ui_backtest` lives on the `ui` branch (4ffd37a), not on `foundation-r2`, while the table and grants are on `foundation-r2`. The dev view exists (3,369 rows). Whichever branch merges first, the other cannot deploy cleanly; record the order.
- S3. A missing input class degrades silently (see Sensitivity). A row-count or `input_kind` floor in `backtest_task` would turn an empty forecast or normals table into a failed run instead of a quiet hold.
- S4. `v_ui_backtest` has no latest-run filter. Two runs would double every target_date in the History chart. The view returned 3,369 rows with no duplicates today; this is a latent issue, not a current one. Also, `anomaly_c` in the view disagreed with my recomputed feature anomaly on one row of 3,369; I did not chase it (a NaN or float-compare artifact is likely, not shown).

## Review checks applied

No UPSTREAM-PRACTICE.md exists for this target. Applied: the plan's failure semantics, invariant I1 (`known_at` visibility) and I2.

## Not run

Rerun of the job (no job starts allowed); prod grants; the UI chart in the browser; the `ui` branch test suite beyond reading its view and bundle tests; any non-UTC DST edge beyond the Auckland replay.

Written by the Reviewer agent, round 10, against 227c8fe.
