---
slug: foundation
target: weather-signal
task: break_change
round: 1
read_against: 6ff283f (branch foundation, main..6ff283f)
written: 2026-11-17
---

# Break review, build round 1

Scratch clone: `<scratch>/ws` at 6ff283f. Probe scripts: `scratch/review-build-r1/` beside this file. A must-fix binds
only once a separate skeptic reproduces it from the command given.

## What ran

- Clean install, `uv sync`; `uv run pytest tests/unit tests/contract` 208 passed; `tests/spark` 16 passed; `ruff check` and
  `mypy src` clean. Measured on darwin.
- Engineer's control (15 mutations, no-wheel base) read in `evidence/2026-11-17/foundation-build/control/control-summary.txt`; not rerun.
- Real workspace, Connect serverless, schemas `workspace.review_brk_ops` and `review_brk_gold`, dropped afterwards
  (`clean.py` listed no `review_brk_*` left; nothing in `dev_*` touched, integration tests not run since they write `dev_*`).
- External calls: none by this review.
- Not run: second opinion, release gates, mutations beyond the Engineer's 15, the operator-experience lens.

## Must-fix

### M1. The backfill has no send path (Lead-confirmed, not re-derived here)

At 6ff283f `weather-signal backfill` accepts `--plan` only; `backfill.Driver.run` has no caller; the validators fit steady-state
shapes, not backfill chunks; there is no Yahoo history command. The plan's ledger, budget and F7/F8 rows therefore have no
runnable path, and ERA5 normals (and the fit that needs them) cannot be built.

```
cd ws
grep -n 'required=True' src/weather_signal/cli.py        # backfill --plan is required=True: nothing else is accepted
grep -rn 'Driver' src | grep -v pycache                   # only the class definition, src/weather_signal/ingest/backfill.py:52
grep -n 'yahoo' src/weather_signal/cli.py                 # no output
```
Dev may receive one small proving chunk per source from the Engineer.

### M2. `setup` rerun after a table is dropped adopts the replacement; the tamper is never detected

Plan I2: "every replacement of the table is detected at the next `check`". `setup.reconcile` sees the name absent, creates the table
and, because `row.table_id != tid`, writes a fresh guard row with the new id. `check` then passes and no incident row exists.
Measured:

```
cd ws && UV_PROJECT_ENVIRONMENT=.venv-connect uv sync --no-default-groups --group dev --group connect
DATABRICKS_CONFIG_PROFILE=weather-signal .venv-connect/bin/python ../scratch/review-build-r1/p3.py
```
Output: `rows before: 1 guard: [('pass','')]`, then after `DROP TABLE` and `setup.reconcile`: `rows after: 0`, `guard after: [('pass','')]`,
`incidents recorded: 0`. An absent table with a guard row must raise (`replaced`, repair or `adopt-id`), never create and re-baseline.

### M3. `champion()` turns a registry failure (unknown) into permanent `AlwaysHold` rows

Plan: "unknown never authorizes a ... second write", and the table is append-only with an insert-only MERGE, so the hour cannot be rescored.
`jobs.champion` catches every `Exception`, including `ConnectionError`, and scores `AlwaysHold`. Only a missing alias is "no champion".

```
cd ws && .venv/bin/python ../scratch/review-build-r1/p4.py
```
Prints `champion on registry outage: AlwaysHold` (the stubbed `get_model_version_by_alias` raises `ConnectionError`). Distinguish
`RESOURCE_DOES_NOT_EXIST` (AlwaysHold, logged) from any other error (fail the task with `no_signal_rows`-style reason, write nothing).
Today it is latent because no `@champion` is registered; it bites the first hour the registry blips after one is.

### M4. Alpha Vantage `landed` is recorded when the envelope upload failed

`ingest/job.py` `av_call` discards the outcome of `land(...)` and returns `CallResult("landed", newest_bar)`. A 5xx or timeout on the
Files PUT (F2 "unknown": "nothing kept") still writes a result file `outcome: landed`, so `owed()` treats the SPY/XLK bar as delivered,
the spent call is not retried and the bar is missing from bronze with no `check` finding.

```
cd ws && .venv/bin/python ../scratch/review-build-r1/p5.py
```
Prints `envelope PUT answered 503; slot result: CallResult(outcome='landed', newest_bar=2026-11-16)`. Return `landed` only for
`created` or `exists`; otherwise a distinct outcome (`not_landed`) that keeps the ticker owed.

### M5. `guard repair` on a rename-away incident ends in a raw `NotFound` traceback

Plan F12: a rename away is a `replaced` incident (measured in design round 5). `repair._repair_replaced` assumes a drop plus
recreate: it renames the replacement and runs `UNDROP`. With only a rename (no replacement) the first `cat.rename` raises
`NotFound`, uncaught, no `RepairRefused`, no hint to rename back; the incident stays open and writers stay held.

```
cd ws && DATABRICKS_CONFIG_PROFILE=weather-signal .venv-connect/bin/python ../scratch/review-build-r1/p1.py
```
Output: `guard after rename-away: [('incident', 'guard_incident replaced ... from version 5: state')]`, `repair raised: NotFound
[TABLE_OR_VIEW_NOT_FOUND] ...`, `tables: ['recs_moved']`. Nothing was lost; the repair path for the tamper the guard names does not exist.
(`p1.py` leaves the schemas behind; run `clean.py` after.)

## Should-fix

- S1. `gold.v_guard_hold` uses `min(post_verified_as_of)`, which ignores NULL. A guard row created fresh (setup after a replacement, `adopt-id`)
  has NULL there and is skipped while the other table's value passes the agent's equality test. Read from the SQL, not run against the view;
  `v_hold_probe` in p3 was created with the NULL row but the agent-side comparison is stage 5. Use `count(*) filter(where post_verified_as_of is null)`
  or return `min` with a null check.
- S2. `repair._repair_replaced` renames the replacement before `UNDROP`; if `UNDROP` fails (no `MANAGE`, past seven days) the live name is gone
  and the replacement sits at `T_replaced_<v>`. Order the rename after confirming `UNDROP` can run, or print the rename-back.
- S3. `NotFound` is derived from error text containing `TABLE_OR_VIEW_NOT_FOUND`. Unity Catalog returns that code for a table the caller may not
  see, so a revoked privilege reads as `replaced`, and `repair` would then rename the live table. Read from the source and the UC behaviour
  as I know it; not measured here (no second principal created).

## The Engineer's unmeasured list

| Item | Verdict |
|---|---|
| P (forecast publication delay, provisional 30 h) | Acceptable for the slice because every row carries `p_hours` and the design makes it a parameter, but the plan's I1 rests on it; it must be measured before the fit in stage 4. Not a plan miss only if the fit is gated on it. |
| ERA5 and AV lags | Same: constants in `asof.py` (`ERA5_BACKFILL_DELAY` 8 d, price history 24 h) with SQL lower bounds; acceptable until measured, record as open. |
| `lead-boundary` / `av-lag` CLI not built | Plan miss. They are the instruments that produce P and the lags; without them the constants cannot be re-measured. Fold into M1's rework. |
| 366-row normals | Plan miss, inseparable from M1 (no backfill, no ERA5 history, no normals). |
| No `@champion` | Acceptable by design (AlwaysHold) once M3 separates "none" from "unreadable". |
| Runs as either service principal | Acceptable: F18/F18a name the fallback and the README states the gap; neither principal has run anything, so grants are unmeasured. Weaker than the plan's "refused writes asserted"; `test_agent_contract` skips. |

## Review checks applied

No `UPSTREAM-PRACTICE.md` exists for this target (the owner's own product); the plan's Failure semantics table and I1/I2 served as the checks.
Answers: I2 detection of a replaced table fails through `setup` (M2); F2/F5 unknown handling fails at `av_call` (M4); F12 repair does not
cover rename-away (M5); the "unknown is never a write" rule fails at `champion` (M3).
