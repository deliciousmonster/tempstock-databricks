---
slug: foundation
target: weather-signal
task: break_change
round: 4
read_against: 62e481a (branch foundation-r2; f62c67f..62e481a = 50e0a98, 9f61e11, b1a0bc6, cae180f, 62e481a)
written: 2026-11-17
---

# Break review, build round 4

Scratch clone `<scratch>/r4/ws` at 62e481a (`git clone -b foundation-r2`, `uv sync`); `<scratch>/r4/base` is f62c67f. Probes are in `scratch/review-build-r4/` beside this file
(`d1.py` .. `d7.py`); their output is in `~/Developer/databricks/agents/evidence/2026-11-17/foundation-build/break-r4/`. Run each from the clone root as
`PYTHONPATH=. .venv/bin/python <path>/dN.py` (Spark probes also `PYSPARK_PYTHON=$PWD/.venv/bin/python`; `d4.py` against the base needs `PYTHONPATH=$PWD/src:.`, since the venv is editable to `ws`).
Fakes only. `~/.local/state/weather-signal/` was neither read nor written (every ledger and state path is a temp file), no network call, no Databricks object.

## What ran

- Clean install, `uv run pytest tests/unit tests/contract tests/spark`: 295 passed (measured, darwin). `tests/integration` not run (writes `dev_*`).
- Fails-on-base, new tests (62e481a `tests/`) on old `src/`: on f62c67f `src/` 12 fail (the 3 zone tests, `test_normals_count...` x2, plan, held, history, send); on b1a0bc6 `src/` 4 fail
  (`test_era5_is_planned_from_the_price_history_start_only`, `test_plan_covers_both_backfills`, both normals tests). Every test the five commits add fails on its base. Not run: `developer gates fails-on-base` and `test-layers`, second opinion, operator lens, mutation sweep.

## r3 closure

| r3 | Verdict |
|---|---|
| S-1 history.json backoff | closed. `d3.py` 1: an old file's XLK throttle (`next_at` +5 h) survives, only SPY is called. README says "lends its backoffs to the first target that runs"; code lends them to every target with no entry of its own (`d3.py` 1: the second target adopts too, 5 keys). Harmless; the sentence is wrong. |
| S-1 volume check | closed. `landed_path` is the path the landing went to (`d3.py` 2, true for both targets); a deleted file is refetched (`d3.py` 4); unknown keeps the state. |
| S-2 weekly tail | closed. `d7.py`: ERA5 ends 8 to 14 days back (grid 7); Previous Runs ends `today - 2` every day. Steady ERA5 covers `today - 14 .. yesterday` and the steady forecast `past_days=1`, so no day is left unspanned while the steady jobs run daily; the ERA5 margin is zero days at the worst weekday (same as r3). |
| held chunks, `--retry-held` | closed for the cap; two defects in S-1, S-2 below. |
| UTC casts | `utc_wall`, `sessions`, `utc_midnight` hold under Tokyo/LA; but the fix makes `forecast_daily` zone-dependent: M-1. |

## Must-fix

- M-1. `forecast_daily` takes its date from a UTC instant in the session zone. `valid_time` is now a UTC timestamp (`utc_wall`), and `transform.py:154` `F.to_date("valid_time")` reads that instant in the session zone.
  f62c67f built the timestamp in the session zone and `to_date` read it back in the same zone, so it was right under any zone. Now a non-UTC session shifts the 24-hour window and drops a day.
  `d4.py` (24 hourly values on each of 2026-11-20 and 2026-11-21 UTC, `forecast_daily` target dates; measured on local Spark 4.0.5):

  ```
  new      UTC ['2026-11-20','2026-11-21']  Asia/Tokyo ['2026-11-21']  America/Los_Angeles ['2026-11-20']
  f62c67f  UTC ['2026-11-20','2026-11-21']  Asia/Tokyo ['2026-11-20','2026-11-21']  America/Los_Angeles ['2026-11-20','2026-11-21']
  ```

  The pipeline pins no session zone (`grep -rIn timeZone` finds only the job cron `timezone_id: UTC`), so it is latent on serverless UTC and live on any other runner. The three new zone tests assert `unix_timestamp` and miss this.
  Fix: derive the date from the instant in UTC, `F.date_from_unix_date(F.floor(F.unix_timestamp("valid_time") / 86400))`, and add a `forecast_daily` zone test to the three.

## Should-fix

- S-1. A held chunk that is on the volume still counts as held, so exit 1 never clears. `held()` runs over the plan before `exists`. `d5.py` 3: chunk A invalid three times, then its file put on the volume; `cmd_backfill` returns 1 with `{"present": 1, "held": 1}` and nothing outstanding.
  Count held over chunks `exists` says are absent.
- S-2. A looping caller cannot tell held from transient. `d5.py` 1: `cmd_backfill` in a loop, one always-invalid chunk and one good: exit codes `[1,1,1,1,1,1,1,1]`, 4 server calls in all (A, B, A, A), then 5 silent no-op passes; an `until backfill --send` never ends and nothing says why beyond a warning line.
  `d5.py` 2: the same loop with `--retry-held` makes one 391-weighted call per pass, so the cap is void for a caller that passes the flag every time. A distinct exit status for held (the `README` already names exit 75 for busy) lets a loop stop, and `--retry-held` could take at most one attempt per chunk per run (it does already; the loop is the problem, so name that in the README).
- S-3. Every fresh target has no normals. ERA5 now lands from 2013-06-27, and the window is 1991 to 2020, so a volume without the 1991 to 2007 chunks has at most 8 years per day. `d2.py` B: 0 of 366 normals non-null on both pandas and Spark; every anomaly is null and every signal holds.
  The owner's volume has the old chunks (`d2.py` A: 24 or 25 years, 365 non-null normals, day 366 null), so this bites a second target, a rebuilt volume, or the day the old chunks are cleaned. `backfill --plan` and the README do not say the 1991 to 2007 chunks are load-bearing for any other target; `design.md` records "No `normals` row-count expectation yet". A non-null-normals expectation, or a README sentence, is the smaller step.
- S-4. A null normal holds with the reason `stale_forecast`. `d6.py` 3: forecast visible, anomaly null, `ThresholdModel.predict` returns `hold` with `reasons=('stale_forecast',)`, and `known_at` of the forecast still counts toward `inputs_known_at`. The hold is the safe direction; the reason sent to the agent view (`fn_agent_inputs`) says the forecast is stale when it is the normal that is absent. A `no_normal` reason keeps the two apart.
- S-5. `design.md` miscounts the years: "24, or 23 before 27 June". With 1991 to 2007 plus 2013 to 2020 the count is 25, 24 before 27 June (`d2.py` A: doy 178 and after 25, before 24; doy 362 to 365 are 24 since the last old chunk ends 2007-12-27). The test's 24 for 15 January is right; the prose is off by one.
- S-6. Carried and unchanged: day-of-year keying shifts every date after 28 February by a day in leap years (doy 60 mixes 29 February and 1 March); pre-existing, 6 of 24 years leap, about a day of seasonal slope. `n_years` counts a year whose `index_c` is NaN in pandas (`d2.py` D: n_years 10 over 9 values); silver's `weighted` drops incomplete groups, so not reached from the pipeline, read not run. History rollback, torn ledger line, `RepairRefused` as r3 S-7/S-8.
- S-7. A chunk invalid and failed in alternation is never held (`d5.py` 4: `held == []` for invalid, failed x3). The run resets on any other outcome. Read as the cap meaning "three invalid in a row"; say so in the README or count invalid since the last landed.

## The owner's change

- Planner start vs landed 1991-2007 chunks (`d1.py`): the 17 old slots (last `2006-12-28..2007-12-27`) and the 14 new ERA5 slots (`2013-06-27..2014-06-26` to the weekly tail `2026-06-24..2026-11-10`) share no slot; with the old ones on the volume the first send is 2013-06-27 (no resend). 2007-12-28 to 2013-06-26 is never planned, as design.md says; `era5_first_seen` and normals tolerate it (`d2.py` A, 25 years from 178 on). Nothing found that authorizes a destructive act: the change adds chunks and removes none.
- Normals, mixed year sets: pandas and Spark agree on every doy of the live-chain set (`d2.py` A, 366 rows each, one null), on the fresh-target set (all null) and on the leap set (day 366: 6 years, null). Under 10 years is null on both; 10 is not.
- Null normal downstream: `transform.forecast_index` gives a null anomaly, `fn_forecast_index` computes `index_c - normal_c` null too, `features.build` returns NaN, `predict` holds (`d6.py`). Nothing divides, nothing trades. S-4 above.
- UTC casts: `era5_known`, `era5_bound_ok`, `sessions` and `forecast_points` valid_time are zone-independent; `forecast_daily` regressed (M-1).

## Review checks applied

No `UPSTREAM-PRACTICE.md` for this target; the plan's failure semantics and I1/I2 served. F2/F5 (unknown never counts as landed): the history volume check keeps state on unknown and refetches only on absent (measured, fake store); a missing landing is a fetch, not a delete. I1 for `forecast_points` holds under any zone for the timestamp, and breaks for the derived date (M-1).
Exit codes: backfill 0 only when nothing failed, was invalid, unknown or held (`cli.py`), which is red for held as the README says; S-1 and S-2 are about when it clears.
