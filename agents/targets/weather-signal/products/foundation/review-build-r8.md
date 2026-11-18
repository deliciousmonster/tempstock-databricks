---
slug: foundation
target: weather-signal
task: break_change
round: 8
read_against: fb74753 (branch foundation-r2; 1889638..fb74753 = 9bc5ed9 tests, 0d19cbe fix, fb74753 tests)
written: 2026-11-18
---

# Break review, build round 8

Scratch clone `<scratch>/ws` at fb74753 (`git clone -b foundation-r2`, `uv sync`, plus `.venv-connect` for Databricks Connect). `<scratch>/base` is 1889638 `src/`, `pipelines/` and `docs/` with `tests/` from fb74753; `<scratch>/mut` is a copy for mutants. Base and mutants run as `uv run python -m pytest`, because a copied venv's `pytest` script still loads the original clone (a first base run showed 318 passed for that reason and was discarded). Probes are in `scratch/review-build-r8/`. Dev was read through SELECTs, the event log and job runs only; nothing was started or written, `~/.local/state/weather-signal/` was not touched, no commit, no push.

## Result

No must-fix reproduced this round. Four should-fix items, none in the quarantine's data path. Both r7 must-fix items close.

## Does each r7 item close, with a test that fails on 1889638

Clean install at fb74753: `tests/unit tests/contract tests/spark` 318 passed (measured, darwin). Against 1889638 `src/`, with fb74753 tests: 4 failed, 314 passed (measured):

- `tests/unit/test_check_report.py::test_a_naive_fetched_at_from_spark_is_read_as_utc`
- `tests/spark/test_fill_alert.py::test_the_check_task_reads_the_summary_spark_returns`
- `tests/spark/test_silver_known_at_bounds.py::test_a_heavy_metros_coincidence_leaves_the_cell_quarantined_without_a_value`
- `tests/spark/test_silver_known_at_bounds.py::test_a_cell_short_for_other_reasons_is_not_labelled_quarantined`

| r7 item | Closed | Evidence |
|---|---|---|
| M-1 `check` raises on naive `fetched_at` | Yes | The two first tests above fail on 1889638. `jobs.metrics(spark, Names("workspace","dev_"), today)` over Connect from the Mac (MST) returns `[]` (measured). The score job run 45660406726693 (started 04:15 UTC, after the redeploy) ended SUCCESS, `check` task 436180249478171 SUCCESS (measured). |
| M-2 `filled_forecast` integration | Yes, not rerun here | Engineer's `integration-filled-r8.log`: 1 passed, 173 s. Not run by this round (it writes a `dev_pt*` pipeline). The new `jobs.metrics` assertion in `_assert_quarantined` is the Connect-side check. |
| S-A anomaly bias | Mitigated by the floor, as designed | Exhaustive below. |
| S-B alert constants unpinned | Yes | Mutants below: 5 to 6, 5 to 4, window 7 d to 8 d and to 6 d, `fill_one_metro < 50` all fail a test. |
| S-C label | Yes | The fourth failing test above; mutants `q_share > 0` and `floor - 0.1` fail. |
| S-D pipeline halts on a fill | Yes for the five tables the test names; holes in S-2 | Mutants `expect_or_fail` on either fill expectation fail. |
| S-E repeated mail for 7 days | Documented, unchanged | `docs/design.md` carries it. |

## Timestamps: aware, naive, DST, Connect and cluster zone

`jobs.metrics` now reads `unix_timestamp(fetched_at)` and builds an aware UTC datetime with `datetime.fromtimestamp(s, UTC)`; `collect()` never carries the timestamp. `check_report.as_utc` is reached only by a caller that passes a naive value. Grep over `src/` shows `forecast_filled` is the only timestamp comparison in `check_report`, and `jobs.load_tables` uses `toPandas()`, which on Connect returned UTC-valued naive timestamps (dev session zone `Etc/UTC`, measured: `fetched_at` 2026-11-18 01:17:27 from `toPandas()`, 2026-11-17 18:17:27 from `collect()` on the MST Mac), read as UTC by `asof.py:65`. So the one place that reads naive as UTC is correct on that path.

Zone matrix (`test_zone_probe.py`, run in `mut`, local Spark): process `TZ` x session zone over UTC, America/Los_Angeles, Asia/Kolkata, Pacific/Auckland; fetched instants at the US fall-back (08:30 and 09:30 UTC on 2026-11-01), the spring-forward and an ordinary day; ages 6 d 23 h (alert) and 7 d 1 h (none). 128 of 128 passed (measured). The epoch read does not depend on either zone.

## The 0.97 weight floor

Exhaustive over every subset of the 41 metros at or under 0.03 weight (2,620 subsets of 1 to 4 metros, the only ones the floor admits; `bias8.py`, dev `weather_observed_daily`, 11,090 full days): worst national-anomaly bias 0.87 °C, which matches `docs/design.md`. No subset sums within 1e-7 of 0.03, so the `>=` has no floating-point edge on the real weights.

| Season | worst bias, admitted subsets | anomaly sd that season | ratio |
|---|---|---|---|
| DJF | 0.87 | 2.90 | 0.30 |
| JJA | 0.47 | 1.14 | 0.41 |

The design note quotes the annual sd (2.11). The rule is by weight and does not drop differently by season; the relative bias is larger in summer. Not a defect.

Heavy metros: 9 of 50 (ranks 1 to 9, weights 0.0336 to 0.1066) exceed 0.03. One missing day at any of them removes the national cell for that day and lead, with no row and no flag. Probe on the test fixture (`test_heavy_probe.py`, one metro short on 2022-04-29 lead 7):

| Metro short | fb74753 | 1889638 |
|---|---|---|
| rank 1, 2, 9 | no cell | 49 metros, kept |
| rank 10 (0.0277), 41, 50 | 49 metros, `w_share` 0.9723 / 0.9917 / 0.9938, kept | kept |

On dev this does not occur: of 196,700 metro-day-lead cells in `silver.forecast_hourly`, 350 have 16 hours and all 350 are the live edge (target dates 2026-11-17 to 2026-11-23, 50 metros each, measured); no metro is short alone. Live data with a per-metro null at a heavy metro is not measured. The effect is a hold under `stale_forecast`, not a wrong value.

Dev `gold.forecast_index`: 3,924 cells at 50 metros, 3 at 49 (`w_share` 0.9755, 0.9755, 0.9880), none quarantined (measured).

## The label rule

`flagged = ~kept & (share + q_share >= floor)`. A metro cannot be both present and quarantined in one cell, since the daily needs `hours = 24` and a quarantined hour removes the metro's day, so the sum does not double-count. Probes: heavy metro quarantined only, flagged; light metro quarantined with a heavy metro short for another reason, not flagged; light quarantined with other-reason gaps that alone put the cell under the floor, absent. Mutants `q_share > 0`, `floor - 0.1` and `q_share >= floor` (ignoring present weight) all fail a test. The boundary of the flagged rule itself (0.97 on the sum) is pinned only by those coarse cases.

## The stand-in `dlt` test

`tests/spark/pipeline_graph.py` loads `pipelines/weather_signal.py` against a recording module and `test_pipeline_graph.py` asserts the fill expectations are exactly `expect` on `forecast_fill_check` and `forecast_fill_summary`, and that three other tables carry none. It reads the real condition strings: `test_fill_alert.py` runs the pipeline's own `fill_one_metro` condition on rows 1, 4, 5, 50. A control test shows the recorder does see `expect_or_fail` and `expect_all_or_fail` elsewhere.

## Should-fix

- S-1. `MIN_FORECAST_WEIGHT` is not pinned. 0.97 to 0.90, 0.95 and 0.99 each pass all 17 tests of `test_silver_known_at_bounds.py` and `tests/unit/test_index.py`; only 0.995 fails. The only heavy and light cases are rank 1 (0.1066) and rank 50 (0.0062). Add the pair that straddles the floor, ranks 9 (0.0336, holds) and 10 (0.0277, keeps), and a four-lightest-metros case that keeps the cell. The design note's numbers rest on 0.97.
- S-2. The recorder misses three places a fill check could halt. Each passes `tests/spark/test_pipeline_graph.py`: `expect_all_or_fail` in `create_streaming_table(forecast_hourly, ...)` (the recorder ignores its keyword arguments), `@dlt.expect_or_fail` on the view `v_forecast_fill_runs`, and `@dlt.expect_or_fail("n_metros >= 49")` on `gold.forecast_index`. Assert over every recorded table and view, with a list of the halting kinds that are allowed (`split_guard`, `fifty` and the others), and record `create_streaming_table` kwargs.
- S-3. The unit pin on `as_utc` is zone-dependent. Replacing the body with `t.astimezone(UTC)` fails `test_a_naive_fetched_at_from_spark_is_read_as_utc` when that file runs alone on the Mac (MST), and passes under `TZ=UTC`, which `tests/spark/conftest.py` sets for the whole session and CI sets. Production does not reach the naive branch now, so the effect is nil today; either drop the branch or give the test a non-UTC `tzset`.
- S-4. The design note's bias claim uses the annual sd. By season the relative worst bias is 0.30 (DJF) and 0.41 (JJA); say so, or the 0.97 floor reads as safer in summer than it is.

## Mutants (fb74753, `tests/unit tests/contract tests/spark` subsets)

| Mutant | Result |
|---|---|
| `FILL_ALERT_METROS` 6 / 4 | 1 failed each |
| `FILL_ALERT_WINDOW` 8 d / 6 d | 1 failed each |
| `as_utc` to `astimezone(UTC)` | killed alone, survives under `TZ=UTC` (S-3) |
| `jobs.metrics` reads naive `fetched_at` through `as_utc` | 1 failed |
| `fill_one_metro < 50` | 1 failed |
| `fill_one_metro`, `lead_not_filled` to `expect_or_fail` | 1 failed each |
| `MIN_FORECAST_WEIGHT` 0.90 / 0.95 / 0.99 | 17 passed each (S-1) |
| `MIN_FORECAST_WEIGHT` 0.995 | 1 failed |
| flagged: `q_share > 0` / `floor - 0.1` / `q_share >= floor` | 1 failed each |
| halting check on `forecast_hourly` / `v_forecast_fill_runs` / `forecast_index` | 2 passed each (S-2) |

## Review checks applied

No `UPSTREAM-PRACTICE.md` for this target; the plan's failure semantics, I1 and I2. I1: the quarantined cell's `known_at` is `greatest(present, quarantined)`, never later than the data; a kept cell's `known_at` still excludes the quarantined hours. Unknown never authorizes a destructive act: the quarantine deletes nothing, an absent or short cell holds, and a null `anomaly_c` holds. `development: true` stays dev-only (test passes in the 318).

Not run: `developer gates fails-on-base` and `test-layers`, the second opinion, the operator lens, `tests/integration`, a live fill on dev (nothing may be written; the positive path is covered by `test_the_check_task_reads_the_summary_spark_returns` on local Spark and by the integration case's `forecast_filled` absence assertion). The job-side positive alert on serverless was not exercised.

Written by the Reviewer agent, round 8, against fb74753.
