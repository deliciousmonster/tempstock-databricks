---
slug: foundation
target: weather-signal
task: break_change
round: 9
read_against: c46d2e0 (branch foundation-r2; fb74753..c46d2e0 = 68dc7fc tests, c46d2e0 fix)
written: 2026-11-18
---

# Break review, build round 9

Fresh clone of `foundation-r2` at c46d2e0 in a uniquely named scratchpad directory (`ws`), a `base` copy with fb74753 `src/`, `pipelines/` and `docs/` under c46d2e0 tests, and a `mut` copy for mutants; all three are deleted after this note. Probes are in `scratch/review-build-r9/`. Dev was read through SELECT, `SHOW` and job-run reads only; nothing was started or written there, `~/.local/state/weather-signal/` was not touched, no commit, no push.

## Result

No must-fix reproduced this round. Two should-fix items on `ops.fill_alerts`, both low. All four r8 should-fix items close.

## Gate and base

`tests/unit tests/contract tests/spark` at c46d2e0: 323 passed (measured, darwin). Against fb74753 `src/` with the c46d2e0 tests: 2 failed, 321 passed (measured): `test_an_envelope_already_alerted_on_is_not_alerted_again` and `test_the_check_task_reads_the_summary_spark_returns`. The floor, halting and naive-time tests pass on fb74753 by design, since they pin r8 behaviour; they are checked by mutants below, not by the base run.

## Attacks on `ops.fill_alerts`

| Attack | Result |
|---|---|
| Two score runs reading before either writes (`test_r9_probe.py`, two threads, barrier between the SELECT and the write, local Spark) | Both report the envelope and the table holds 2 rows for one path; a third run reports nothing (measured). A duplicate mail, no lost alert, no wrong row. In the job `max_concurrent_runs: 1` with the queue off prevents it; only a hand-run `weather-signal-check` beside a scheduled one can race. |
| Failed write (`createDataFrame(...).write` raising `PermissionError`) | `jobs.metrics` raises; `_main` has no handler for it, so the task fails with a traceback rather than `TaskFailed`, and every other finding in that run is dropped unlogged. Nothing is recorded, so the next healthy run still alerts (measured). It fails loud and closed; see S-1. |
| Re-fetched envelope with the same id | `put_if_absent` (`overwrite=false`, `files.py:72`) means the landing path, a hash of request and slot, is written once; a second fetch of the slot does not replace the file, so the same `path` is the same data and suppression is right (read from the source, not run). |
| A later lead added to an alerted envelope | Silent (measured). `fill_quarantine` is deterministic over one envelope's rows, so a lead cannot appear later unless the pipeline logic changes. Read from `transform.py`, not run on dev. |
| Grants | `resources/catalog.yml` gives `${var.runner}`, the prod `run_as` service principal, `USE_SCHEMA, CREATE_TABLE, SELECT, MODIFY` on `ops`; that covers the task's `CREATE TABLE IF NOT EXISTS`, the SELECT and the append. Dev `SHOW GRANTS ON SCHEMA workspace.dev_ops` shows the same four on one principal (measured). A table that `setup` creates as the deployer is reached by the schema-level MODIFY and SELECT (read from the grants, not run as the service principal). |
| Schema drift between `setup` and the task | The two DDL strings are the same text. With the table pre-made by `setup.OPS_DDL`, the task's append leaves `dtypes` unchanged (measured). |
| Dev now | `workspace.dev_ops` holds `guard_acts`, `guard_incidents`, `guard_state`, `pipeline_events`; no `fill_alerts` yet, since `setup` was not rerun and the Lead's run 444123149080563 had `check` BLOCKED when read (guard and refresh SUCCESS). The serverless create, append and Connect `createDataFrame` with an aware datetime are not exercised by this round. Dev's summary has 3 rows at 1 metro, so the run will create the table and report nothing. |

### What "written before the task fails" costs

Order in `fill_findings`: append the new paths, then return the findings; `_main` raises `TaskFailed` after. If the process dies or the mail is lost after the append, the envelope is never reported again, which `docs/design.md` now says. Two costs it does not say. A repair run of the failed `check` task turns green with no finding, since the envelope is already marked. And re-arming needs `DELETE FROM <catalog>.<prefix>ops.fill_alerts WHERE path = ...`, which no document gives. Neither authorizes a destructive act: the quarantine is unchanged and the signal path does not read `ops.fill_alerts`.

## Do the r8 items close

| r8 item | Closed | Evidence |
|---|---|---|
| S-1 floor pin | Yes | `MIN_FORECAST_WEIGHT` 0.90, 0.95, 0.99 each fail `test_the_floor_holds_a_cell_without_rank_9_and_keeps_it_without_rank_10` (1 failed, 7 passed, measured). Ranks 9 and 10 and the four-lightest case are in. |
| S-2 halting checks | Yes | `expect_all_or_fail` on `forecast_hourly`, on `weather_observed_daily`, and `expect_or_fail` on `forecast_index` each fail `test_only_the_reference_and_price_guards_may_halt_an_update`; `expect_or_fail` on `v_forecast_fill_runs` fails the existing fill test. The allowlist is six names; the recorder now reads `create_streaming_table` kwargs. |
| S-3 zone-dependent pin | Yes | `as_utc` to `astimezone(UTC)` fails `test_a_naive_fetched_at_from_spark_is_read_as_utc` (1 failed, 12 passed), which sets `TZ=America/Denver` itself and restores it. |
| S-4 seasonal sd | Yes | Design note 0.87 / 2.90 = 0.30 and 0.47 / 1.14 = 0.41 match r8. Its wording "break r8 review's exhaustive pass" names a review in a design note; a nit. |

## Mutants (c46d2e0, subsets as named)

| Mutant | Result |
|---|---|
| `alerted` filter removed (`if True`) | 1 failed (unit) |
| append removed | 1 failed (`test_fill_alert.py`) |
| return ignores `seen` | 1 failed |
| floor 0.90, 0.95, 0.99 | 1 failed each |
| `as_utc` to `astimezone(UTC)` | 1 failed |
| halting check on `forecast_hourly`, `forecast_index`, `weather_observed_daily`, `v_forecast_fill_runs` | 1 failed each |

## Should-fix

- S-1. A failed `ops.fill_alerts` write or create, such as a revoked MODIFY, raises out of `jobs.metrics` and drops the run's other findings. Repro: `uv run python -m pytest scratch/review-build-r9/test_r9_probe.py::test_failed_write_raises_after_other_findings_are_computed` (copy it into `tests/spark/`). Wrap `fill_findings`' state read and write so a failure becomes a `Finding("fail", "fill_alerts_unwritable", ...)` next to the rest, or log and report without recording.
- S-2. The design note should say that a repair run of `check` goes green after a fill is marked, and give the re-arm `DELETE`. Optional: `DISTINCT` paths on append or a `MERGE` closes the duplicate-row race, which is cosmetic.

## Review checks applied

No `UPSTREAM-PRACTICE.md` for this target; the plan's failure semantics, I1 and I2. I1 is untouched by this change. Unknown does not authorize a destructive act: a missing or unreadable `fill_alerts` raises and the task fails, nothing is deleted, and the table is read by no signal or hold path. `development: true` stays dev-only.

Not run: `developer gates fails-on-base` and `test-layers`, the second opinion, the operator lens, `tests/integration` (the Engineer's `integration-filled-r9.log` shows 1 passed in 154 s, not rerun), a dev write, and the serverless `check` task with the new table.

Written by the Reviewer agent, round 9, against c46d2e0.
