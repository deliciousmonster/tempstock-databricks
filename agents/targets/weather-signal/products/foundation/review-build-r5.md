---
slug: foundation
target: weather-signal
task: break_change
round: 5
read_against: 611616c (branch foundation-r2; 62e481a..611616c = abe35c0 tests, 611616c fixes)
written: 2026-11-17
---

# Break review, build round 5

Scratch clone `<scratch>/r5/ws` at 611616c (`git clone -b foundation-r2`, `uv sync`); `<scratch>/r5/base` is 62e481a with `tests/` taken from 611616c by `git archive`, `src/` verified to load from `base`.
Probes are in `scratch/review-build-r5/` beside this file (`e1.py` .. `e4.py`, `mut.sh`); output is in
`~/Developer/databricks/agents/evidence/2026-11-17/foundation-build/break-r5/`. Run from the clone root as
`PYTHONPATH=$PWD/src:$PWD PYSPARK_PYTHON=$PWD/.venv/bin/python .venv/bin/python <path>/eN.py`.
Fakes only. `~/.local/state/weather-signal/` was not read or written (ledgers are temp files), no network, no Databricks object, no commit. The owner's worktrees were not opened.

## Result

No must-fix reproduced this round. Four should-fix items below; none authorizes a destructive act or breaks a plan invariant.

## What ran

- Clean install, `uv run pytest tests/unit tests/contract tests/spark` at 611616c: 300 passed (measured, darwin). `tests/integration` not run (writes `dev_*`).
- Fails-on-base: the five new tests on 62e481a `src/` all fail (`fails-on-62e481a.log`, 5 failed, 59 passed in the four touched files). Not run: `developer gates fails-on-base` and `test-layers`, second opinion, operator lens.

## r4 closure

| r4 | Test that fails on 62e481a | Verdict |
|---|---|---|
| M-1 `forecast_daily` UTC days | `test_forecast_days_are_cut_in_utc_whatever_the_session_zone`: on 62e481a Tokyo returns `[2026-11-21]`, expected both days (assertion, not an import error) | closed. `e3.py`: 3 days x 7 leads through `forecast_points`, `forecast_daily`, `forecast_index` gives identical rows under UTC, Tokyo, Los Angeles, Kiritimati (+14), Pago Pago (-11), Kathmandu (+5:45), Kolkata, Lord Howe (+10:30 / DST 30 min), St John's and London. Reverting the line to `F.to_date` fails the test (`mutations.txt`). The test pins Tokyo only; the probe's ten zones all agree. |
| S-1 held but landed | `test_a_held_chunk_found_on_the_volume_is_no_longer_held`: 62e481a gives `(held, present, calls) = (1, 0, [])` against the expected `(0, 1, [])` | closed. `e1.py` 8: a chunk landed after being held and deleted again is held again (the invalid run persists), exit 65, no call. Removing the `absent` filter fails the test. |
| S-2 exit 65 vs 1 | `test_held_exits_with_its_own_code_and_transient_failure_wins`: fails on 62e481a with `AttributeError: no attribute 'exit_code'` | closed for `exit_code`; the test fails on base for a missing symbol, not for the behaviour. `e4.py` runs `cli.main(["backfill","--send"])` with a fake store and a stubbed `send`: Report(held=1) gives 65, held+failed 1, landed 0. See S-1 below for the untested wiring. |
| S-4 `no_normal` | `test_a_visible_forecast_without_a_normal_holds_as_no_normal` and `test_a_missing_normal_is_not_a_stale_forecast`: both fail on 62e481a (`'no_normal' in ('stale_forecast',)`) | closed. Dropping the flag in `features.build` or the reason in `freshness` fails each. The flag is set only when a forecast row is visible and its anomaly is NaN; the anomaly is null only when the normal is null or the index is (`transform.forecast_index`, `n_metros` filter), so the label is not applied to a null forecast. `fn_agent_inputs` selects named keys from the features JSON, so the extra `forecast_no_normal` key breaks no view. |
| S-5 doc counts | none; docs are not asserted | closed by measurement. `e2.py`, normals over 1991-01-01..2007-12-27 plus 2013-06-27..2020-12-31: doy 1, 15, 177 give 24; doy 178 to 361 give 25; doy 362 to 365 give 24; doy 366 gives 6 years and a null normal. A fresh target (2013-06-27 on): max 8 years, 0 non-null normals. design.md and the README now say so. The existing `n_years == 24` test for 15 January is the only count the suite pins. |
| S-3 normals prose | none | closed as prose: design.md says a target without the 1991 to 2007 chunks has no normals and every signal holds. `backfill --plan` still does not say it (not required by r4). |
| S-6, S-7 | none | not addressed, as before; S-7 is read as "three invalid in a row" and is still not in the README. |

## Should-fix

- S-1. The exit-code wiring and the unknown branch have no test. Mutation (`mut.sh`, run on a copy): replacing `return backfill.exit_code(rep)` in `cli.py` with the old `0 if ... == 0 else 1` leaves 300 passed; removing `rep.unknown` from the `1` branch of `exit_code` leaves 300 passed. The first would put exit 1 back on a held-only run; the second would make a run with a held chunk and an unknown presence exit 65, telling a loop to stop while a presence is unresolved. The behaviour is right today (`e4.py`, `e1.py` 2: held plus unknown exits 1); only a test is missing. A `cmd_backfill` test with a stubbed `send` (as `e4.py` does) and one `Report(held=1, unknown=1)` row in `test_held_exits_with_its_own_code...` cover both.
- S-2. A flaky head read spends a held chunk without `--retry-held`. `_todo` asks `files.exists` once and the driver's `exists` asks again; a held chunk whose first read is `unknown` and second `absent` leaves `_todo` as not held and is sent. `e1.py` 3 (store whose first `exists` answers unknown): `{'landed': 1, 'held': 0}`, server calls `['1991-01-01']`, the chunk was held (three invalid) before. The spend is one call per flake, inside the ledger ceilings, and the response was a valid body in this fake; with a still-invalid body the chunk would be recorded invalid a fourth time. Reading presence once per chunk and handing the result to the driver closes it, and removes one volume read per held chunk per run.
- S-3. A loop that passes `--retry-held` every run still never stops. `e1.py` 6: a held chunk retried and invalid again returns `invalid=1`, exit 1, `held=0`; the next plain run is held again, exit 65. The README now tells the caller not to pass the flag each time; nothing stops it. Carried from r4 S-2, reduced to documentation.
- S-4. README layout. The exit-code paragraph leaves "ERA5's last chunk" and "Run it at :20 until it exits 0" as short and over-long lines (`README.md`, backfill paragraph), and "Run it at :20 until it exits 0" now follows the history sentence it did not before; the instruction is for `history`, as it was. Cosmetic; no behaviour.

## The owner's change

Unchanged since r4: the planner adds chunks and removes none. The r5 diff touches `src/` in `backfill.py`, `cli.py`, `features.py`, `model.py`, `transform.py` only; nothing in it writes to the volume except through the existing `put_if_absent`. Held chunks now leave the pass only when the volume says absent, and unknown keeps them in the pass, where the driver sends nothing on unknown (r3 closure; `e1.py` 2, no calls). Unknown never authorizes a send except through S-2, and there the second read says absent.

## Review checks applied

No `UPSTREAM-PRACTICE.md` for this target; the plan's failure semantics and I1/I2 served. F2/F5 (unknown never counts as landed): `_todo` counts a held chunk only on absent; held plus unknown is not held, is not sent and exits 1 (`e1.py` 2). I1 (zone independence): holds for `forecast_daily` across ten zones (`e3.py`).
Exit codes: backfill 0 only when nothing failed, was invalid, unknown or held; 1 for what a rerun may clear; 65 when only held remains; 75 busy (`cli._refuse_when_busy`, unchanged). No script, job or resource in the repo reads backfill's exit status (grep `backfill` over `resources/` and `*.yml`).
