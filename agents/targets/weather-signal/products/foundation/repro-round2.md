# Reproduction, round 2: weather-signal foundation

Reviewer who did not write the findings. Commands run before reasoning was read, with my own scripts in `scratch/repro2/` (`lf.py`, `rows.py`, `era5.py`, `ul.py`; raw bodies `lf-raw.json`, `era5-model-raw.json`, `era5-raw.json`). Run 2026-11-17 18:24 UTC on darwin against `plan.md` (59,806 bytes). Round number for `reviewRounds`: 2.

Open-Meteo: 4 calls (Previous Runs, NYC and Los Angeles in one call, cost 2.0; ERA5 archive NYC twice, cost 1.0 each). Yahoo, Alpha Vantage, Databricks: none. No schema was created, so there is nothing to drop; `workspace.repro_ws_r2` was never made. Nothing committed or sent.

| Item | Result |
|---|---|
| R2-1 owner decisions absent | reproduced |
| R2-2 lead-fill rule keeps fill rows | reproduced at two locations, one model-run phase |
| R2-3 forecast_hourly volume | reproduced (arithmetic on measured rows) |
| R2-4 steady ERA5 trailing nulls | reproduced with `models=era5`; not reproduced without it |
| R2-5 AV row replaces Yahoo `known_at` | reproduced by reading the plan; no pipeline exists to run |
| R2-6 live `as_of` lead | reproduced (plan's rule evaluated) |

## R2-1 reproduced

The grep returns `plan.md` lines 196 (`Mac, once`), 213, 231 (`Alpha Vantage preferred`), 243 (`hour mod 3`), 262 (`Yahoo, once`), 638 (`hour mod 3` picks the ticker), 729 (question 4), 768. `decisions.md` last line: "CDW every hour (Alpha Vantage spends all hourly calls on CDW; SPY and XLK daily from Yahoo)". The plan rotates by hour and runs Yahoo once. Question 4 and the `test_av_ledger.py` row are the two that contradict the owner most directly. Normals and run-as fit, as the finding says.

## R2-2 reproduced, second location yes, second phase no

Fetch at 18:24:06 UTC, NYC and Los Angeles, GFS seamless, 8 days. Fill is taken as the trailing stretch where `previous_dayN` equals the latest-run column. The rule is `valid_time - 24N h + 6 h <= fetched_at`.

| N | NYC first fill hour / rows the rule keeps | LAX first fill hour / rows the rule keeps | first fill minus 24N h, relative to fetch |
|---|---|---|---|
| 1 | 11-18 12:00 / 1 | 11-18 12:00 / 1 | -6.4 h |
| 2 | 11-19 13:00 / 0 | 11-19 13:00 / 0 | -5.4 h |
| 3 | 11-20 05:00 / 8 | 11-20 06:00 / 7 | -13.4 h NYC, -12.4 h LAX |
| 4 to 7 | 06:00 / 7 | 06:00 / 7 | -12.4 h |

For N of 3 and above the rule keeps 7 to 8 rows per variable that hold the latest run's value, against a labelled `known_at` earlier than that run existed. Both locations match each other and the reviewer's 17:55 and 18:07 NYC fetches to within about an hour (the fill start for N=3 differs, 05:00 here against the reviewer's 03:00, from how equality is read). Measured, one model-run phase (18 to 19 UTC, after the 12Z run). A second phase needs a fetch near 00 or 06 UTC and was not possible inside this sitting; the margin choice stays open, as the finding says. A chance equality between a real value and the latest run can end the fill run early, so the boundary is a lower bound on fill.

## R2-3 reproduced

Non-null `previous_day1` to `previous_day7` values per location: 1,512. Kept by the plan's rule: 931 for each of the two locations; times 50 is 46,550 rows an hour. The finding's 924 to 931 and 46,000 hold. The key includes `fetched_at` (plan line 361), so every kept row is new. "A few thousand new rows" in "Staying inside the quota" does not describe this. The 350 new-per-hour figure was not measured by me.

## R2-4 reproduced, with a condition

`models=era5`, as the plan specifies (line 194), NYC, 2026-11-03 to 2026-11-17: `temperature_2m_mean` is null for 11-12 to 11-17 (six days); on 11-11 the mean is 12.2 and max and min are null; 11-10 is complete. This matches the finding. Without `models=era5` (my first call) the API returns blended, non-null values for every day, with different numbers on days that are complete in both. So the item holds for the plan's feed as written, and the plan must keep `models=era5`. That call is in `era5-raw.json` and is not evidence. The validator's rejection of null suffixes is by reading plan line "no nulls outside the known gap and the lead fill"; the pipeline does not exist, so landing was not run.

## R2-5 reproduced by reading

Plan line 363 sets `silver.prices_daily` to AUTO CDC SCD1 sequenced by source rank then `fetched_at`; line 231 says Alpha Vantage preferred; line 223 sets an Alpha Vantage bar's `known_at` to the first `fetched_at` of an envelope holding it, and line 224 says each response repeats 100 sessions; Yahoo bars carry `close + 24 h` (line 226). No line takes a minimum across sources (`min(` and `earliest` have no match in that context). The 100 overlapping sessions therefore take the launch-hour `known_at`. This is a reading of the plan, not a run; no code exists to execute.

## R2-6 reproduced

`ul.py` evaluates the plan's `usable_lead` rule (smallest N with `target 23:00 - 24N h + 6 h <= as_of`) for 2026-11-17 at `:30`:

    00:30 {k=0: 2, k=6: 8}   04:30 {0: 2, 6: 8}   05:30 {0: 1, 6: 7}   11:30 {0: 1, 6: 7}   21:30 {0: 1, 6: 7}

At 00:30 to 04:30 UTC horizon 6 asks for lead 8, which the feed does not carry (it stops at `previous_day7`), and horizon 0 takes lead 2. Backtest instants (20:15 and 21:15 UTC) share no instant with `:30`, so a parity test on a shared `as_of` cannot fail on this. With the R2-2 boundary the 8 and 2 would extend further; that part is expected, not measured.

## Result

All six reproduced; R2-4 only with the plan's `models=era5`, R2-2 at one phase. None goes back as not reproduced.
