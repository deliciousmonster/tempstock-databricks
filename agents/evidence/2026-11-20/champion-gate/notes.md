# champion-gate notes (2026-11-20)

Databricks reaches Workato's champion fix, its gate and `est_price`, as
`agents/evidence/2026-11-20/parity/workato-definitions.md` defines them. The design is in
`docs/design.md` (Champion and gate). Nothing here ran against Databricks; bundle validate is the
only command that touched the workspace's definitions, and it writes nothing.

## What changes on the next deploy

Order matters: `setup`, then `backtest`, then `train`, then the hourly `score` picks it up.

1. `setup` migrates the schema. `signals.signal` gains `est_price DOUBLE, est_reason STRING,
   est_basis STRING` at the end, through one guard act whose planned commit is `ADD COLUMNS` with
   no parameters (Delta records the column list as JSON, so the guard matches the operation only).
   `signals.signal_backtest` gains `pos INT, ret DOUBLE, pnl DOUBLE, gate_total DOUBLE, gate_p95
   DOUBLE, gate_pass BOOLEAN, gate_n INT, gate_trades INT` at the end, by a plain ALTER (it is not
   guarded). The views are replaced in the same run, so `v_ui_calls`, `v_ui_outlook` and
   `v_ui_status` gain their columns at once. Rows are written by position, so a score or backtest
   wheel from this branch run against an unmigrated table fails on the column count rather than
   writing into the wrong column; `setup` must run first. The backtest job also adds missing
   columns, but it runs as the runner, which does not own the table; expected to be refused, not
   measured.
2. `backtest` writes run `h0:threshold_wf:2`. Version 2 is a new label (close t+1 to close t+2), so
   the run id differs from v1's and both runs stay in the table; `v_ui_backtest` and the gate in
   `v_ui_status` read the newest by `created_at`. Old v1 rows have null P&L and gate columns.
3. `train` registers a new model version. The comparison tags now include `fit` (`threshold_wf v2`),
   `fit_as_of`, `period_through` and `gate_pass`, none of which the current champion carries, so
   the reuse check cannot match it. If the walk's gate passes, `@champion` moves to the new version.
   If it fails, `@champion` is removed and the version stays with `gate_pass=false`.
4. Between `setup` and `train`, the old `@champion` (the 2006 split fit) has no `period_through`
   tag, and `score` reads that as no period: every target holds `no_champion`. This is the intended
   reading of an unbounded old champion, not a fault; it ends when `train` runs.

Deploy's `train_done` phase now asks for `fit_as_of` and `fit == "threshold_wf v2"`, so the
existing dev champion reads as not done and the deploy runs train. With no alias, a newest version
tagged `gate_pass=false` counts as done, so a failed gate does not loop the phase.

## Why no alias on a failed gate

The brief allowed no alias or a recorded `no_champion` state. No alias was chosen because the score
job already handles `RESOURCE_DOES_NOT_EXIST` as "no champion" and holds; a second alias or a
sentinel version would add a state that `score`, the deploy phase and the baseline would each need
to read. The failure is still recorded: the version is registered with every gate tag, and deploy
reads it as the newest version's tags.

## Tests that fail on base 4ee62e5

`tests/unit/test_gate.py`, `tests/unit/test_estimate.py` and `tests/unit/test_champion.py` import
`weather_signal.signal.gate`, `.estimate` and `.champion`, none of which exist on base, so every test
in them fails at collection there. `tests/unit/test_train.py` calls `train.train(..., now)` and
`train.deployed`, also absent. The P&L, migration and view tests (`test_signal_backtest.py`,
`test_setup_ddl.py`, `tests/spark/test_ui_views.py`) read columns base does not write. Control output
is in `control-on-base.txt`.

## Parity gaps left open

- Workato's walk tests sessions from its cut (the midpoint) on; this one walks from `START`
  (1991-01-10), so the gate covers more years and its numbers will not equal Workato's.
- Targets stay calendar days. Session targets are their own lane.
- The App's hit rate (`app/ws_ui/measure.py`) still scores each call against close t to t+1, the v1
  label. It and the gate now measure different returns.
- The label treats the primary's price rows as sessions, so a missing close joins two sessions'
  returns.
- A guard repair that restores `signals.signal` to a version before the `ADD COLUMNS` commit would
  drop the estimate columns; the next `setup` adds them again. Not tested.

## Break review round 1 (fixes on 2a8d3a5)

- M1: `baseline.backtest_calls` digests only the newest run (`max_by(backtest_run_id, created_at)`),
  so a migrated dev (v1 and v2 rows) and a rebuilt one (v2 only) agree. Writing the test showed a
  second fault on the same path: `sum(xxhash64(...))` is a BIGINT sum and overflows under ANSI mode
  (local Spark's default) within four rows, so both digests now sum as `DECIMAL(38, 0)`. The digest
  values are equal to the old ones wherever the old sum didn't overflow; no baseline file was found
  in the record, so `FORMAT` stays 1. Whether the dev warehouse runs ANSI is not measured.
- `train` runs on a schedule, 23:45 UTC on 2 to 9 January, paused or not by `var.schedule_pause` like
  the others, so it joins the scheduled jobs the proof pauses and verifies. Expected, not measured:
  that the first session's WMT bar has landed by 23:45; a later night in the window catches it if
  not. Each run after the refit registers a new version when the gate figures moved (the reuse check
  compares every tag).
- `gate_pass` left `train.COMPARED`, so newer sessions alone can't fail the baseline compare.
- The side means and the move round to 8 dp as Workato's `estimate.side_means` does.
- `docs/operations.md` no longer says the champion is trained on the first half of the sessions.
- Control on 2a8d3a5's src: `control-r1.txt`.

## Not measured

No gate figure, champion version or `est_price` is claimed for WMT. The deck's "no edge over
always-buy" rows were measured on v1 and are flagged for re-measuring in `presentation/claims.md`.
