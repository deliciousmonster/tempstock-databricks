---
slug: foundation
target: weather-signal
task: reproduce_must_fix
round: 1
read_against: 6ff283f (branch foundation)
written: 2026-11-17
---

# Reproduction, build round 1

Fresh scratch clone of `foundation` at 6ff283f (`git clone -b foundation`, `uv sync --no-default-groups --group dev --group connect`).
Own probes in `scratch/repro-build-r1/` beside this file, written before reading the first Reviewer's `scratch/review-build-r1/`.
Databricks: profile `weather-signal`, Connect serverless only, schemas `workspace.review_rep_ops` and `review_rep_gold`; both dropped
(`clean.py` printed `left: []`). Nothing in `dev_*` touched. No external API calls. M1 skipped (Lead-confirmed). Round: 1.
Probes run from the clone as `DATABRICKS_CONFIG_PROFILE=weather-signal .venv/bin/python ../rep/<probe>.py`; `common.py` builds
`Names("workspace","review_rep_")`, the schemas, the ops tables, and the `recommendations` spec.

## M2 reproduced

`m2.py`: `setup.reconcile`, DROP TABLE, `setup.reconcile` again, then `check.run`.
```
guard before: [(recommendations, 1c875ff2-...)]
guard after : [(recommendations, 8d9a442a-..., False)]     new id, open_incident False
incidents   : [Row(c=0)]
check outcome: kind='pass', new_incident=False
```
The dropped-and-recreated table is re-baselined silently; no incident row exists. Measured.

## M3 reproduced

`m3.py outage|missing` stubs `mlflow.MlflowClient.get_model_version_by_alias` (no workspace call).
```
WARNING no champion ... (ConnectionError); scoring AlwaysHold   outage -> AlwaysHold
WARNING no champion ... (RuntimeError); scoring AlwaysHold      missing -> AlwaysHold
```
`jobs.champion` cannot tell an unreachable registry from an absent alias. `write_signal` is the insert-only merge (`jobs.py:112`), read from the
source, not run with a registered champion. The consequence (rows that cannot be rescored) is read, the misclassification is measured.

## M4 reproduced

`m4.py` runs the real `alpha_vantage_slot` for the SPY slot at 2026-11-16 22:05Z against an in-memory Files client (fixture
`av-spy-compact.json`), PUTs under `/raw/` answering 503, ledger PUTs answering 204. `m4_ctl.py` is the same with raw PUTs succeeding.
```
m4     : outcome='landed'; ledger result outcome 'landed', newest_bar 2026-11-16; raw envelopes stored: []; SPY owed afterwards: False
m4_ctl : outcome='landed'; ...;                                  raw envelopes stored: [.../raw/alphavantage/2026/11/16/22/17bacc...json.gz]; owed: False
```
With the upload failed the ledger still says landed and the ticker is no longer owed, with nothing in bronze. Measured (local fake, no Databricks).

## M5 reproduced

`m5.py`: `setup.reconcile`, `ALTER TABLE ... RENAME TO ..._moved`, `check.run`, `repair.repair`.
```
check: guard_incident replaced on ...recommendations from version 4: state
repair raised: weather_signal.guard.catalog NotFound [TABLE_OR_VIEW_NOT_FOUND] The table or view `workspace`.`review_rep_gold`.`recommendations` cannot be found
tables: ['recommendations_moved']      guard: [(open True, first_bad 4)]
```
`cli.cmd_guard_repair` has no handler (`cli.py:69`), so the operator meets the traceback. Nothing lost; incident and writer hold stay.

## Should-fix items

### S2 (rename before UNDROP) reproduced; rises to must-fix only as part of M5's rework, not alone

`s2.py` (table `signal`, never dropped before): rename the original away, CREATE a replacement at the live name, `check` raises a replaced
incident, `repair`:
```
repair raised: Unreadable [...ErrorClass=TABLE_DOES_NOT_EXIST.UNDROP_TABLE_NOT_FOUND] Cannot ...
tables: ['signal_orig', 'signal_replaced_3']       live name exists: False
```
A failed UNDROP leaves the live name absent, the replacement parked, and a raw traceback. Recoverable by hand; writers stay held.
`s2b.py` (table `recommendations`, which this run had dropped earlier in the same schema) shows the worse form: UNDROP is by name, so it
restored an older dropped table, `repair` returned `repaired`, and the guard row adopted its id.
```
original id : 64856c71-...   replacement : 32d0910e-...   live after : ba3b86fb-...   guard row id: ba3b86fb-... open: False   live is original: False
```
That is a wrong table accepted as repaired, which is M5's territory (a rename-away has no UNDROP target). The fix for M5 should check the
undropped id equals `row.table_id` before `_close`; it settles S2 too. Measured. The stale-drop precondition came from this run's M2 drops
(a drop within the last seven days); not shown to occur from a clean schema.

### S3 (NotFound from error text) not reproduced as a revoked-privilege case; a nearby defect measured

No second principal was created, so whether Unity Catalog returns `TABLE_OR_VIEW_NOT_FOUND` for a table the caller cannot see was not
measured; the matching on text (`spark_catalog.py:22,60`) is read, not exercised. What `s3.py` did measure: renaming `ops.guard_state`
away makes `check.run` raise `NotFound` out of the guard (`check.run` catches only `Unreadable`), instead of returning `unknown`.
```
check.run raised: NotFound [TABLE_OR_VIEW_NOT_FOUND] The table or view `workspace`.`review_rep_ops`.`guard_state` cannot be found
```
So the text match turns any missing object into `NotFound`, including the guard's own ops tables. A raise fails the run, which holds writes,
so it is not a destructive path; it is a traceback instead of the F12 `unknown` outcome. Should-fix, not must-fix.
