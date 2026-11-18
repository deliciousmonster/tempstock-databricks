---
slug: foundation
target: weather-signal
task: break_change
round: 7
read_against: cc399f2 (branch foundation-r2; 93a74d7..cc399f2 = d97043e, 1741348 tests, cc399f2 fix)
written: 2026-11-18
---

# Break review, build round 7

Scratch clone `<scratch>/r7-rev/ws` at cc399f2 (`git clone -b foundation-r2`, `uv sync`, plus a `.venv-connect` for Databricks Connect); `<scratch>/r7-rev/base` is 93a74d7 with `tests/` from cc399f2, `src/` verified to load from `base`; `<scratch>/r7-rev/mut` is a copy for mutants. Probes are in `scratch/review-build-r7/` beside this file. Dev was read through SELECTs and the event log only. Nothing was started or written on dev, `~/.local/state/weather-signal/` was not touched, no commit, no push. The scratch directory is deleted at the end.

## Result

Two must-fix items. Neither is in the quarantine's data path; both are in the two things that were meant to close r6 M-1 and S-1.

- M-1. The score job's `check` task raises `TypeError` whenever `silver.forecast_fill_summary` has any row. Dev has three rows now, so it fails on every run, with the owner mailed each time. Measured.
- M-2. The rewritten `filled_forecast` integration case fails at cc399f2. The Lead's run (`lead-integration-cc399f2.log`) stops at `assert daily.first()["c"] == 0` with `3 == 0`. r6 M-1 is not closed. Measured by the Lead's run and reproduced in kind locally (below). The assertion came from r6's own fix hint; it held for the case-A probe (one filled envelope), not for this fixture.

Should-fix: five. The quarantine itself holds up.

## Must-fix

### M-1. `check` crashes on a naive `fetched_at`

`check_report.forecast_filled` compares `r["fetched_at"] >= now - FILL_ALERT_WINDOW` with `now = datetime.now(UTC)`. Spark `collect()` returns naive datetimes, so the first non-empty summary row raises. The unit test passes aware datetimes (`utc(...)`), which Spark never returns.

Hermetic, no workspace:

```
cd <clone> && uv run python -c "
from datetime import UTC, datetime
from weather_signal import check_report as c
print(c.forecast_filled([{'path':'p','lead_days':7,'n_metros':1,'hours':6,'fetched_at':datetime(2026,11,18,1)}], datetime.now(UTC)))"
```
Output: `TypeError: can't compare offset-naive and offset-aware datetimes` (measured).

Against dev, read-only (`scratch/review-build-r7/m1.py`, `tz.py`; run from the clone root with `.venv-connect/bin/python`):

```
datetime.datetime(2026, 11, 17, 18, 17, 27, 269444) None      # fetched_at from collect(): naive, client-local (session zone is Etc/UTC)
RAISES TypeError can't compare offset-naive and offset-aware datetimes
```

`jobs.metrics(spark, Names("workspace","dev_"), today)` at cc399f2 raises from `check_report.py:112`; the same call with 93a74d7 `src/` returns `[]`. Effect: the summary holds the three lone coincidences of the 2022 chunks (`n_metros = 1`) and never empties, so `check` fails on every hourly run in dev and, with the same data, in prod; `on_failure` mails the owner each time. A real fill would raise the same error instead of `forecast_filled`, so the alert has not been seen to work. Job-side behaviour on serverless was not run; `collect()` is naive there too, expected, not measured. Fix: make both sides aware (compare in UTC, `fetched_at.replace(tzinfo=UTC)` when naive) and add a test fed the shape `collect()` returns, or a Spark-backed test of `metrics`.

Side note: the client's naive value is local time (18:17 for a 01:17 UTC fetch), so a fix that assumes UTC for naive values is wrong from the Mac and right on a UTC job. Reading `fetched_at` as `unix_timestamp` in the query avoids both.

### M-2. `filled_forecast` integration case fails

```
UV_PROJECT_ENVIRONMENT=.venv-connect uv sync --no-default-groups --group dev --group connect
DATABRICKS_CONFIG_PROFILE=weather-signal UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-sync pytest tests/integration/test_pipeline_dev.py -k filled_forecast
```
Lead's run at cc399f2: `tests/integration/test_pipeline_dev.py:188: assert 3 == 0` (the `forecast_daily WHERE lead_days = 3` count). The update COMPLETED and the quarantine holds `(3, lead_equals_lead0_6h)`; only the daily assertion fails. I did not run it (it writes a `dev_pt*` pipeline, and the brief says start nothing).

Cause, reproduced with the real transforms (`scratch/review-build-r7/test_probe_r7b.py`, run in the clone): the fixture appends the filled body as item `e` fetched at 19:05, after the clean `prevruns-1835.json` (`b`, 18:35) with the same params. `forecast_hourly` keeps the first sighting per hour, so lead-3 hours come from `b` and `e`; the quarantine is keyed by `path` `e`, so only `e`'s hours drop. Probe output: `quarantined paths ['e'] lead3 daily rows 3 hourly lead3 paths ['e','b']`. This is r6 case B (clean first, filled later): the design says first sighting wins, so lead 3 keeps rows. The assertion contradicts the design.

Fix: assert the quarantine rows and the summary, and assert that no `forecast_daily` lead-3 row is built from path `e`; or fetch `e` before `b` if the case is meant to show the drop. The hourly-to-daily join stays untested at the pipeline layer until this passes.

## Does each r6 item close, with a test that fails on 93a74d7

Seven new unit and spark tests fail on 93a74d7 `src/` (measured: `uv run pytest tests/unit tests/contract tests/spark`, cc399f2 tests; cc399f2 passes 309): `test_a_lead_quarantined_across_metros...` (no `forecast_filled`), `test_a_visible_quarantined_cell_holds_as_forecast_quarantined`, `test_a_quarantined_forecast_holds_under_its_own_reason`, `test_forecast_index_drops_days_under_the_metro_minimum...`, `test_one_metros_coincidence_keeps_the_national_cell...`, `test_a_lead_filled_at_most_metros_leaves_a_quarantined_cell...`, `test_the_fill_summary_counts_metros...`. Several fail for a missing symbol or column, not the behaviour. `developer gates fails-on-base` and `test-layers`, the second opinion and the operator lens were not run.

| r6 item | Closed | Evidence |
|---|---|---|
| M-1 integration case | No | M-2 above |
| S-1 no alert on a fill | Not working | wired in `jobs.metrics`, raises (M-1 above); `fill_one_metro` counted on dev: 3 passed, 0 failed (event log, update 2011c5, measured) |
| S-2 one metro costs the whole cell | Yes | dev `forecast_index`: the three cells now have `n_metros = 49`, `n_quarantined = 1`, `quarantined = false`, with an anomaly; 561 rows at every lead (measured). Floor tests fail on 45 to 50 and on 45 to 40 (mutants below) |
| S-3 hold reason | Yes at the signal, not in the app | the two unit tests above; see UI below |
| S-4 first sighting permanent | Documented | `docs/design.md` bullet added |
| S-5 grep test | Removed, replaced by integration only | mutant m1: `expect_or_fail("lead_not_filled"` back in the pipeline, 309 passed. The behaviour is guarded only by the failing integration case |

## What was tried

### The 45 floor against normals over 50 metros

The index is the weighted mean over the metros present and the normal is the mean of the 50-metro index, so a missing metro biases the anomaly by that metro's climate difference. Sized on dev `silver.weather_observed_daily` (50 metros, 11,090 full days, 1991 to 2026) as the change in the observed-temperature index when metros are left out (`bias.py`, `bias2.py`, `bias3.py`; observed temperature, not forecast; daily anomaly sd is 2.10 °C):

| Left out | mean | sd | p5 / p95 | max abs |
|---|---|---|---|---|
| New York alone | +0.36 | 0.36 | -0.17 / +0.99 | 2.07 |
| top 2 by weight | +0.18 | 0.35 | -0.46 / +0.71 | 1.87 |
| top 5 by weight | -0.01 | 0.29 | -0.45 / +0.48 | 1.46 |
| bottom 5 by weight | +0.05 | 0.06 | -0.04 / +0.14 | 0.23 |
| the three real dev cells (41860 twice, 28140) | +0.04, +0.14, -0.03 | | | |

The bias on the actual three dev cells is at most 0.14 °C. A heavy metro dropped costs up to a standard deviation of a day's anomaly, and New York alone has a +0.36 °C mean offset because it is colder than the other 49. The design note states the five-metro gap. S-A below. The dev model is `always_hold`, so no threshold could be compared against these numbers.

### The 5-metro alert threshold

A fill is per envelope and lead, and one envelope holds all 50 metros, so a real fill gives 50 and 5 has margin; a coincidence gives 1 (dev: 3 envelopes, all 1). Mutants show the constant is not pinned: `FILL_ALERT_METROS` 5 to 6 and 5 to 50 both pass 309 tests, because the test asserts at `cr.FILL_ALERT_METROS` itself. The pipeline's `fill_one_metro < FILL_ALERT_METROS` threshold changed to `< 50` also passes. `>=` to `>` fails.

### The alert window

`forecast_filled` keys on the summary's `max(fetched_at)`. Window 7 d to 1 d and 7 d to 30 d both pass 309 tests; the test's `old` row is `FILL_ALERT_WINDOW + 1 h` old, so any value passes. The check also fails every hourly run for the window, about 168 mails per fill; the design note says nothing acknowledges it. A backfill that fetches an old chunk today restarts the window.

### A cell short for another reason, labelled quarantined

Confirmed (`test_probe_r7.py`, real transforms, 50 metros). Cell 2022-04-29 lead 7:

| other-reason gaps | metros quarantined | result |
|---|---|---|
| 6 metros not landed | 0 | no cell (absent) |
| 6 metros not landed | 1 | cell with `n_metros` null, `n_quarantined = 1`, `quarantined = true` |
| none | 1 | `n_metros = 49`, `quarantined = false` |

One quarantined metro turns a cell that is short for six unrelated reasons into one flagged `quarantined`. Both hold; only the label and the row's presence differ. `quarantined` is defined as `index_c is null`, not as "short because of the quarantine". Also the `known_at` of such a cell is the quarantined hours' `known_at`, not the other metros'.

### `forecast_quarantined` into the signal and UI

Signal: `features.build` sets `forecast_quarantined = 1.0` for a visible valueless cell flagged `quarantined`, `model._forecast_reason` returns it before `no_normal` and `stale_forecast`, and `jobs.load_tables` selects the column. Covered by unit tests (pass; fail on 93a74d7). No dev cell is quarantined (all `quarantined = false`), so no live signal row carries the reason; not measured on dev. `gold.signal.reasons` and `v_ui_outlook.reasons` (array) would carry it. The app does not: `app/ws_ui/queries.py` selects `signal_action, shown_action, source, ...` and `app.js` shows `downgrade_reason` only; no file in the `ui` worktree selects `reasons` for display. So an operator reading the app sees a hold with no model reason, before and after this change.

Odd rows on dev, not from this diff: `gold.signal` holds `as_of` 2014 rows with `action = sell` or `buy`, `model_name = always_hold`, `score = 0.0`, reasons `[stale_forecast, stale_prices]`. `AlwaysHold` cannot produce `sell` and a stale reason forces a hold. Source not traced.

## Should-fix

- S-A. Anomaly bias when metros are missing: compute the normal over the metros present, or take per-metro anomalies and weight them. Table above.
- S-B. The alert constants and window are not pinned by any test (mutants m5 to m8, m10). Add 4 and 5 at the edge, and a row 6 days and 8 days old.
- S-C. `quarantined` flags any short cell with one quarantined metro. Flag when `n_quarantined` accounts for the shortfall, for example `n_metros + n_quarantined >= 50`, or keep the cell only when the shortfall is the quarantine's.
- S-D. Nothing in the unit or spark layers fails if the pipeline halts on a fill again (mutant m1). A test that reads the expectation's decorator by name from the pipeline module, or a Spark-backed dry run, would carry it. The grep test removed in cc399f2 was weak for the same reason and stays removed.
- S-E. The check fails every run for 7 days after a fill. An acknowledgement (a row in `ops`) or a once-per-fill notification would stop the repeat mails.

## Mutants (cc399f2 `src/` and `pipelines/`, `tests/unit tests/contract tests/spark`)

| Mutant | Result |
|---|---|
| `lead_not_filled` to `expect_or_fail` | 309 passed |
| `fill_one_metro` to `expect_or_fail` | 309 passed |
| `fill_one_metro < 50` | 309 passed |
| `MIN_FORECAST_METROS` 50 / 40 | 1 failed each |
| `FILL_ALERT_METROS` 6 / 50 | 309 passed each |
| `FILL_ALERT_WINDOW` 30 d / 1 d | 309 passed each |
| `n_metros >=` to `>` | 1 failed |

## Review checks applied

No `UPSTREAM-PRACTICE.md` for this target; the plan's failure semantics, I1 and I2. I1: the quarantine and `quarantined_days` read `landed_forecast` and `forecast_hourly`, so only hours with `known_at <= fetched_at` are involved; a quarantined cell's `known_at` is its quarantined hours' latest, never later than the data. Unknown never authorizes a destructive act: the quarantine deletes nothing, a null `lead0_c` is not counted as equal, a short cell holds. `development: true` remains dev-only (`test_dev_pipeline_is_development_and_prod_is_not` passes). The lead integration run and a dev refresh (update d6cadc) were in flight when read; dev update 2011c5 COMPLETED at 03:26 UTC with the cc399f2 tables in place.

Written by the Reviewer agent, round 7, against cc399f2. Clean install: 309 passed (measured, darwin). `tests/integration` was not run by this round.
