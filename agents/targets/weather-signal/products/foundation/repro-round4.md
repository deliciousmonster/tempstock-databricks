---
slug: foundation
target: weather-signal
task: reproduce_must_fix
round: 4
reviewRounds: 4
reproduced: [R4-1, R4-2, R4-3]
not_reproduced: []
reviewer: developer-reviewer (separate skeptic; wrote none of the findings)
run: 2026-11-17, 19:15 to 19:30 UTC
---

# Reproduction, round 4: weather-signal foundation

All three items reproduce. Scripts and raw output are in `products/foundation/scratch/repro4/`: `stale.py`,
`stale_control.py` (R4-1), `repro.py` (R4-2 and R4-3), `repro.out` (final run), `repro-run1.out` (first run,
kept: its `DESCRIBE DETAIL` id probe was malformed and is superseded), `probe.out` (warehouse start).

Backend. The SQL warehouse `5614ef5d495acf76` was tried once with `probe.py` (`SELECT 1`, polled for 300 s):
`PENDING`, warehouse `STARTING` the whole time, exit 3 at 304 s. It was `RUNNING` about eight minutes later
(measured by `databricks warehouses list`), after I had started on the fallback. Everything below ran on
Databricks Connect serverless (`databricks-connect>=17,<18`, Python 3.12). Free Edition, one workspace, runner
identity is the workspace owner, which is the plan's fallback writer.

Open-Meteo, Yahoo, Alpha Vantage: 0 calls. Nothing committed or sent. PIDs I started: the probe only, which exited.

## R4-1. Hold hours for `stale_prices`: reproduced (arithmetic from the plan's rules, own script)

Command: `python3 scratch/repro4/stale.py`. It takes the plan's rules as stated: `as_of` at `:30` of each UTC
hour; `D(as_of) = UTC date of (as_of - max(0, P - 25 h))`; a steady bar's `known_at` is the first slot call after
its close and the bar's own close plus 15 min; SPY called once a day at `12:05`, XLK at `13:05`; `visible` needs
`known_at <= as_of` for both. Wednesday 2026-11-18, previous session Tuesday.

    P=24.0: 13 of 24 hold: UTC hours 0..12
    P=24.7: 13 of 24 hold: UTC hours 0..12
    P=25.0: 13 of 24 hold: UTC hours 0..12
    P=28.0: 10 of 24 hold: UTC hours 3..12
    P=30.0: 8 of 24 hold: UTC hours 5..12
    21:30 visible: True

The finding's figures (13 at `P <= 25 h`, 8 at `P = 30 h`) match. Control, `stale_control.py`: slots moved to 22
and 23 UTC on the evening of the session itself: `[]` hold hours at `P = 24.7` and `P = 30`. The 21:30 instant
sees the bar either way, so the backtest cannot show it. Status: arithmetic over the plan's text, not a live
observation; the hour Alpha Vantage first serves a bar is unmeasured in the plan, and the result assumes it is
not earlier than the slot call that contains it. A Monday decision day should hold on the same hours (previous session Friday, bar first seen
Monday 12:05); not run.

## R4-2. Replaced table escapes the cursor rule: reproduced (measured, `repro.out` lines 3 to 20)

Command: `uv run --python 3.12 --with "databricks-connect>=17,<18" python scratch/repro4/repro.py connect`.

    create / ADD CONSTRAINT never_flip / two inserts
    history sig => 0 CREATE TABLE, 1 ADD CONSTRAINT, 2 WRITE, 3 WRITE
    CURSOR checked_version = 3, table id = fac9c4f3-a2a7-4e46-8e55-82dda8036395, rows before = 2
    DROP TABLE; CREATE TABLE (same properties); ADD CONSTRAINT never_flip (same text)
    history sig => 0 CREATE TABLE, 1 ADD CONSTRAINT
    PLAN RULE: versions 4..latest(1) => 0 history rows to evaluate; incident from history: NO
    props => delta.appendOnly true, delta.enableChangeDataFeed true, delta.constraints.never_flip present
    rows after = 0; id after = 71aa0b07-02c0-49b7-a556-cdcfb4a9d508
    id changed: True | latest < checked_version: True

Step 2 reads an empty range, step 1 sees the property and constraint, and the two rows are gone. `DESCRIBE DETAIL`
`id` differs and the latest version is below the cursor, which is the finding's fix direction. `DROP TABLE` ran
as the owner; the service principal's refusal is round 3's measurement and was not rerun.

## R4-3. Violating rows lock the restore: reproduced (measured, `repro.out` lines 21 to 37)

    appendOnly table, never_flip present, INSERT (1,'sell','sell') ok
    UPDATE under appendOnly => ERR DELTA_CANNOT_MODIFY_APPEND_ONLY
    unset appendOnly ok; DROP CONSTRAINT ok
    INSERT (2,'buy','sell') ok; UPDATE row 1 to 'buy' ok  => rows (1,buy,sell) (2,buy,sell)
    restore: SET appendOnly = true => ok
    restore: ADD CONSTRAINT never_flip (the plan's reconcile) => ERR DELTA_NEW_CHECK_CONSTRAINT_VIOLATION
        "2 rows ... violate the new CHECK constraint (action IN (signal_action,'hold'))"
    props after restore: appendOnly true, no delta.constraints.never_flip
    UPDATE / DELETE to repair under appendOnly => ERR DELTA_CANNOT_MODIFY_APPEND_ONLY (both)
    history => 0 CREATE TABLE, 1 ADD CONSTRAINT, 2 WRITE, 3 SET TBLPROPERTIES, 4 DROP CONSTRAINT, 5 WRITE,
               6 UPDATE, 7 SET TBLPROPERTIES
    writer INSERT of a valid row with the constraint absent => ok

The reconcile cannot re-add the constraint, and with `appendOnly` restored the rows cannot be repaired without
unsetting it again. Nothing the plan names does that; the writer still inserts into the table with the
constraint missing, so the refusal rests on `check`'s own state, not on Delta. Not run: the plan's `guard ack`
and `check` themselves, which do not exist yet; the sequence above is the plan's stated reconcile step as SQL.

## Cleanup

`workspace.repro_ws_r4` dropped in a `finally` on both runs; `databricks schemas get workspace.repro_ws_r4`
returns "does not exist". Not mine: `workspace.review_ws_r4` now exists, empty (created 19:24:41 UTC by
`jaxonrepp@gmail.com`, during this run, no process of mine uses that name). The round-4 design review said that
schema was never created, so a statement queued by its `g1.py` probably ran when the warehouse came up. I left
it for the Lead to drop.
