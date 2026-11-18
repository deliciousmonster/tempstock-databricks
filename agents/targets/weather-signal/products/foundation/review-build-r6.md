---
slug: foundation
target: weather-signal
task: break_change
round: 6
read_against: 93a74d7 (branch foundation-r2; 611616c..93a74d7 = 2fba556 tests, 93a74d7 fix)
written: 2026-11-18
---

# Break review, build round 6

Scratch clone `<scratch>/r6-rev/ws` at 93a74d7 (`git clone -b foundation-r2`, `uv sync`); `<scratch>/r6-rev/base` is 611616c `src/` with `tests/` from 93a74d7, `src/` verified to load from `base`. Probes are in `scratch/review-build-r6/` beside this file (`e1.py`, `e1.out`, `q.py`). Run `e1.py` from the clone root as `PYTHONPATH=$PWD/src:$PWD PYSPARK_PYTHON=$PWD/.venv/bin/python .venv/bin/python <path>/e1.py`. Dev was read through the REST API (pipeline spec, event log) and four SELECTs over Databricks Connect (`q.py`); nothing was started or written, `~/.local/state/weather-signal/` was not touched, no commit, no push.

## Result

One must-fix, read from the source and not run: the integration case `filled_forecast` asserts the opposite of what the branch now does. No must-fix that breaks the quarantine itself: it drops exactly the hours it names, a filled lead is still caught, and `development: true` stays out of prod. Five should-fix items.

## What ran

- Clean install, `uv run pytest tests/unit tests/contract tests/spark` at 93a74d7: 304 passed (measured, darwin). `tests/integration` not run (it writes `dev_pt*` objects and starts a pipeline).
- Fails-on-base: on 611616c `src/` the four new tests fail (`test_dev_pipeline_is_development_and_prod_is_not`, `test_a_lead_equal_to_lead_0_does_not_halt_the_pipeline`, `test_a_six_hour_match_is_quarantined_...` with `no attribute 'fill_quarantine'`, `test_quarantined_hours_leave_only_their_day_...` with `no attribute 'drop_quarantined'`). Two fail for a missing symbol, not for the behaviour. Not run: `developer gates fails-on-base` and `test-layers`, second opinion, operator lens.

## The diagnosis: a six-hour equal run is weather here

`analysis.txt` is the real chunk (2022-04-20..2022-05-03, gfs_seamless, 50 metros x 7 leads x 336 h). Only lead 7 at metro 41860 reaches 6 (6 of 16,800 hours); leads 1 to 6 peak at 3 to 4 at every metro. In the printed window the lead-7 column is 10.3, 10.3, 10.2, then equal to lead 0 from 05:00 to 10:00, then 9.9 and 10.4. It crosses lead 0 on a 0.1 °C grid in a flat marine series: three equal values would be a coincidence, six at one point of 16,800 is the tail of the same distribution (leads 1 to 6 give 3 to 4 at 16,800 points each). A filled column is equal everywhere and across metros, which is what the P=10 reading in `test_fill_signature_passes_at_p24...` gives (max_run 6 to 10 at many metros). The diagnosis holds. The threshold of 6 does not separate the two cases at the single-metro level, so a lone run is weather and the signature is only a fill when it repeats across metros; the code does not use that distinction (S-2).

Measured on dev, `silver.forecast_fill_quarantine`: 18 rows, 3 runs of 6 (41860 lead 4 on 2022-04-02 10:00..15:00, 41860 lead 7 on 2022-04-29 05:00..10:00, 28140 lead 4 on 2022-07-11 01:00..06:00). `gold.forecast_index` has 559 rows for lead 4 and 560 for lead 7 against 561 for the other five; the 2022-04-29 lead-7 row is absent. The design note's "one run" is about the 04-20 chunk only and is correct for it.

## What the quarantine drops and keeps (`e1.py`, 50 synthetic metros, real transforms)

| Case | Result |
|---|---|
| C. metro 0, lead 7, 6 h equal on 04-29 | quarantine 6 rows; `forecast_daily` lead 7 149 of 150 rows; `forecast_index` lead 7 keeps 04-28 and 04-30, loses 04-29 for all 50 metros; lead 2 keeps all three days |
| D. same 6 h across midnight (04-29 21:00 to 04-30 02:00) | `forecast_index` lead 7 keeps only 04-28: two target days lost to one run |
| A. whole real envelope, lead 3 filled (`prevruns-1835.json`) | quarantine 85 rows; `forecast_daily` lead 3 0 rows, leads 1, 2, 4 to 7 unchanged (1, 2, 4, 5, 6, 7 rows) |
| B. first envelope clean, later envelope filled | later envelope's rows are quarantined under its `path`; `forecast_hourly` keeps the first sighting, so `forecast_daily` lead 3 keeps all 150 rows. First sighting wins, as designed |
| B'. first envelope filled, later clean | `forecast_daily` and `forecast_index` lead 3 are empty permanently: hourly never takes the later clean value |

Downstream: `features.build` gets no visible forecast row for the dropped day, sets the forecast NaN and `model.freshness` returns a hold. A dropped cell never reaches the signal as a number. The index and `signal` keep every other lead and day. `drop_quarantined` joins on `path`; the dev `forecast_hourly` has `path` (DESCRIBE, measured) and update a640a1 COMPLETED with the join, so the key resolves in the pipeline. No test runs the hourly-to-daily wiring, only the transform on `landed`.

## A filled lead is still caught, and visible only in the event log

Caught: yes (A). Visible: `lead_not_filled` is now a counted `expect` on `forecast_fill_check`, rows are in `forecast_fill_quarantine` with a reason, and the pipeline COMPLETES. Pipeline notifications are `on-update-failure`, `on-update-fatal-failure`, `on-flow-failure`, so a filled lead now sends nothing. Dev updates before the change failed on `forecast_fill_check` four times (e59dbd, 1fddc0, 07cf04, 3cd7f1); a640a1 with the fix completed and wrote forecast_index with the same three runs in the data (measured).

## Must-fix

M-1. `tests/integration/test_pipeline_dev.py::test_pipeline_over_fixtures[filled_forecast]` asserts `state == "FAILED"` and `"lead_not_filled" in events` (lines 190 to 193 at 93a74d7). The diff does not touch `tests/integration`, and `pipelines/weather_signal.py` no longer has `expect_or_fail("lead_not_filled")`. The case fills `temperature_2m_previous_day3` with `temperature_2m` for the whole body, so the update should now COMPLETE. Read from the source, not run; consistent with dev update a640a1 COMPLETED over data that carries three runs. Command (a skeptic runs it, it writes a `dev_pt*` pipeline and removes it): `uv run --group connect pytest tests/integration/test_pipeline_dev.py -k filled_forecast`. Expected: `assert state == "FAILED"` fails with `COMPLETED`. Fix: assert COMPLETED, `forecast_fill_quarantine` non-empty, and no `lead_days = 3` row in `forecast_daily`; that is also the only layer that would test the hourly-to-daily join.

## Should-fix

- S-1. A filled lead sends no alert. The check halted and mailed the owner; it now needs someone to read `ops.pipeline_events`. A cheap guard: fail the score job's guard (or an `expect_or_fail`) when the quarantine spans many metros at one lead (a mistyped `P` gives runs at many metros, a coincidence gives one). The design note leans on the event log for exactly this and nothing reads it.
- S-2. The threshold cannot tell weather from a fill, so each coincidence costs a whole index cell. Case C: one metro's six hours remove that target day and lead from the national index for all 50 metros (`n_metros = 50` filter); case D removes two days. On dev 3 cells of about 3,925 are gone. A hold on a day is safe, and the history for training loses the cell. Keeping a run at one metro as a count only, and quarantining when the same lead and hour repeat across metros, would keep both.
- S-3. The hold reason is `stale_forecast` (`model.freshness`), the label for an old forecast, for a day that was quarantined. An operator reading `signal.reasons` cannot tell a stale fetch from a quarantined fill.
- S-4. B' above: a filled first sighting is permanent. `forecast_hourly` keeps the first sighting and the later clean envelope can never replace it; only a full refresh of the streaming table recovers the cell. Say so in `docs/design.md`.
- S-5. `test_a_lead_equal_to_lead_0_does_not_halt_the_pipeline` greps the pipeline source for `expect_or_fail("lead_not_filled"`; a rename of the expectation or `expect_or_drop` on it passes. It fails on 611616c for the string, not for the behaviour. M-1's integration assertion would replace it.

## `development: true` and prod

`databricks.yml` sets `development: true` only under `targets.dev.resources.pipelines.weather_signal`; `prod` is `mode: production` with no such key, and `test_dev_pipeline_is_development_and_prod_is_not` reads both effective bundles (passes; fails on 611616c). The deployed dev pipeline `0e6763d6...` shows `development: True` in its spec (measured). Prod was not deployed or validated against the workspace. Effect of the flag: one attempt per update, no retry loop; schedules are already paused by `trigger_pause_status`. It does not change what the pipeline writes.

## Review checks applied

No `UPSTREAM-PRACTICE.md` for this target; the plan's failure semantics and I1/I2 served. I1 (no future knowledge): the quarantine reads `landed_forecast`, so only hours with `known_at <= fetched_at` are tested and dropped; nothing is added to `forecast_daily`. Unknown never authorizes a destructive act: the quarantine sets rows aside in a table and deletes nothing; a null `lead0_c` gives `eq` null and is not counted as equal, so an unknown lead 0 neither quarantines nor halts. Dropped hours stay in `forecast_hourly`, so the act is reversible by changing the threshold and refreshing.
