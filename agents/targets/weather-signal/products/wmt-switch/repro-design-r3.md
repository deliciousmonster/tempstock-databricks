---
slug: wmt-switch
task: reproduce_must_fix
round: 3
skeptic: developer-reviewer (separate scratch worktree, detached at ui 9f88ad9, removed)
plan: products/wmt-switch/plan.md at a0f97fe
---

# Reproduction of review-design-r3 must-fix 1 to 4

Measured means run here; read means from the source or plan text, not run. Only read-only calls ran (profile `weather-signal`: `pipelines get`, `pipelines list-pipelines`, `tables list`, `volumes list`, `functions list`, `registered-models list`) plus `backfill --plan` in-process from the scratch worktree; `cmd_backfill` returns before `Files.from_sdk` on `--plan` (`cli.py:58-63@9f88ad9`), so no vendor call and no write. PID 55737 and `~/.local/state/weather-signal/` untouched.

## M1 G3 admits non-IDLE pipeline states: REPRODUCED

- Read: `plan.md:168@a0f97fe` passes on "pipeline not `RUNNING`"; the same plan says each Unknown refuses (`:162`).
- Measured, SDK enums in the ui venv: `PipelineState` = DELETED, DEPLOYING, FAILED, IDLE, RECOVERING, RESETTING, RUNNING, STARTING, STOPPING. `UpdateStateInfoState` = CANCELED, COMPLETED, CREATED, FAILED, INITIALIZING, QUEUED, RESETTING, RUNNING, SETTING_UP_TABLES, STOPPING, WAITING_FOR_RESOURCES. Eight pipeline states and ten update states other than RUNNING pass the gate as written, among them STARTING, RESETTING, STOPPING and RECOVERING, which mean work in flight.
- Measured now: `pipelines get 0e6763d6-... | jq '.state, [.latest_updates[].state]'` gives IDLE and five COMPLETED, so the gate passes today either way; the defect is the predicate, not today's state.
- Jobs half of the finding (an erroring `--active-only` listing) is not in the gate text; the Failure table row says it refuses. Read only; not counted.

## M2 G7's probe cannot report chunks absent: REPRODUCED

- Read: `cmd_backfill` with `--plan` prints `backfill.select(backfill.plan(today), source)` and "nothing sent", and returns (`cli.py:58-63@9f88ad9`); `backfill.py` `plan()` takes only a date (`inspect.signature` measured: `(today: 'date') -> 'list[Chunk]'`). No volume, manifest or Files read. Parser mode group is `--plan|--send`.
- Measured: `backfill --plan --today 2026-11-18` prints 162 chunks and `weighted cost 12633.9; nothing sent`; with `--source open-meteo-era5`, `14 chunks`. No absent column. `backfill --check` exits 2: "one of the arguments --plan --send is required".
- Measured, day-keying: `plan(2026-11-18)` has 162 chunks, last `previous-runs 2026-11-11..2026-11-16`; `plan(2026-11-19)` also 162, last ends 2026-11-17. The plan moves at the UTC rollover.
- The "67" in the pass condition is not the output at 9f88ad9 (14 ERA5 chunks); it assumes lane 1, which was not in the checkout. Not weighed here.

## M3 G6 is not last, "by seconds" does not hold: REPRODUCED (from the text; timing not measured)

- Read: the gate table orders G7, G8, G9 after G6 (`plan.md:171-174`), and `:176-177` says `run` executes G1 to G9 back to back with the first destroy "by seconds" after G6. G8 is `ditto` of the archive plus a second G5; G9 is `fs cp` of the ledger plus `count(*)` reads of nine tables through the warehouse and CSV exports. Both sit between G6's listing and the destroy, so a landing after G6 is not seen by any gate, which is the invariant at `:81-83`. The seconds claim is false by construction; the true gap was not timed (a warehouse cold start would add minutes, expected, not measured).
- No second G1/G3/G4/G6 pass appears in the gates or the Failure table (`grep -n G6` shows lines 171, 176-178, 333, 397 only).

## M4 DROP SCHEMA CASCADE drops objects no gate inventories: REPRODUCED

- Read: residue step 4 (`plan.md:203-208`) drops the four schemas by `DROP SCHEMA ... CASCADE`. G9 exports a fixed list of nine named tables (`:174`, `:186-190`). `grep -in "tables list|inventor|volumes list|contents of"` on the plan finds nothing; no gate lists schema contents.
- Measured now, live contents beyond the export set, all of which CASCADE removes without a gate seeing them:
  - `dev_bronze`: streaming table `raw_envelopes`; volumes `ledger`, `raw`, `seed`.
  - `dev_silver`: 12 objects (8 materialized views, 4 streaming tables).
  - `dev_gold`: 4 MANAGED (in G9) plus `forecast_index`, `normals`, `temp_index_daily` (materialized views), 9 views, volume `ui`, 9 functions, model `cdw_signal`.
  - `dev_ops`: five MANAGED tables, all covered by G9's "the five `dev_ops` tables".
- Those today are pipeline-made or code-rebuilt, so the review's claim that today's contents match holds. What reproduces is the absence of the comparison: a table or volume added to any of the four schemas after `check` is dropped unexported. Not run (no write permitted); the gap is in the gate set, shown by the grep.

## Result

Round 3: 4 of 4 reproduced. Nothing came back not reproduced. Scratch worktree removed.

Footer: written by developer-reviewer as the separate skeptic, read at ui 9f88ad9 and workspace a0f97fe.
