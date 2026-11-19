# deploy-hardening break review, round 2 (head 7f2e74f, scratch copy review-dh2)

Read from source and driven against the fake workspace. Nothing ran against Databricks: no `proof plan`,
`run` or bootstrap. `plan` was read and is read-only on the workspace (CLI reads, a Files read of each
volume file, `tidy=False` on the Genie record); it writes `plan.md` under `--out` only. It was not run, since
the branch's `plan-dry-run/plan.md` already covers it.

## Must-fix (1)

M1. A rerun after a stop between the destroy and the bootstrap restores no ledger; the AV quota can be
spent twice. `run` refuses an `--out` holding `archive/`, so after a residue-timeout Stop, a crash, or a failed
bootstrap preflight the only run the refusal allows is `--out NEW`. By then the dev state and the volumes are
gone, so `lost(deployed=False)` archives nothing and `out/archive/ledger` is empty; the bootstrap gets
`--ledger-from NEW/archive/ledger`, restores nothing, and slots claimed before the proof can be claimed again
on the shared AV key. The ledger exists only in the first `--out`, which nothing points at.
Repro (measured, fake workspace): `tests/unit/bootstrap/test_break_r2.py::test_rerun_after_a_residue_stop_restores_no_ledger`
in the scratch copy; it runs `proof.run` to a residue Stop, asserts `out1/archive/ledger/alphavantage.jsonl`
holds the ledger, reruns with a new `--out`, and asserts the bootstrap argv's `--ledger-from` directory has no file.
Passes (the defect is present).
Fix shape: when the volumes are absent and no deployed state remains, Stop unless the operator passes the
earlier run's archive (`--ledger-from OLD/archive/ledger`, handed to the child), or let `run` accept an `--out`
holding an archive and no `bootstrap.json` and reuse its ledger.

## Round 1 reproduction

`test_r1_m1_is_gone` (the r1 reproduction, ported to `proof_archive.archive`): a file added to the listing after
the archive returns now makes `proof.run` Stop "landed after the archive" with no `bundle destroy`. Passes. M1 of
r1 is gone for volume files.

## Should-fix

S1. Table writes in the window between the recount and `bundle destroy` are lost, and the LaunchAgent (:40) is
not paused. The count is read at the end of `unchanged`, then `_guard_state` (two CLI calls), `_warehouse` and
the destroy follow; a row the agent inserts in that gap is destroyed unarchived. The drain also watches jobs only,
not an agent run that began before the proof and is still writing. The agent only INSERTs (`MERGE ... WHEN NOT
MATCHED`), so counts do move and the recount catches every write before it; the loss is the seconds after it.
Cost is an `agent_runs` and `recommendations` row, which the design records as accepted. Narrow it by unloading
the LaunchAgent for the run, or by taking the guard and warehouse reads before the archive.
S2. A stop after the pause names no way back unless it is a `Stop` with `PAUSED_NOTE`. An `Unknown` (a `volumes
read`, count or SQL probe that does not answer), a disk-full `OSError` in `put`, or Ctrl-C in the 30 min drain
leave dev paused and print only the error. Repro (measured, fake):
`test_a_probe_that_does_not_answer_after_the_pause_leaves_dev_paused_unsaid`. Wrap the steps after `pa.pause` once.
S3. The next action is not copy-runnable and is unmeasured. `PAUSED_NOTE` says "`bootstrap --target dev`
unpauses them" with no `--profile`, and it holds only if `bundle plan` reports the paused schedule as drift
(then `live_done` redeploys UNPAUSED). A deployed-vs-config mismatch the plan does not see leaves `live: done`
and dev paused. Not measured; read from `phases.live_done`. Print the full command and the `jobs list` check.
S4. `bootstrap --ledger-from` is not limited to dev; on `--target prod` it would create absent ledger files from
any folder. It cannot overwrite (`put_if_absent` sends `overwrite=false`) and reads only locally, so no live ledger
is clobbered and `~/Developer/tempstock/data/state` is untouched; a prod refusal would be cheap.

## Questions worked through

- Pause/wait timeout: `drain` Stops before the archive with nothing destroyed; dev stays paused (S2, S3 on the message).
- A run starting between pause and archive: schedules are paused first, drain waits on `--active-only`, and the
  second listing compares SHA-256 and Stops on any new or changed file. No loss found for volumes.
- JSONL truncation: the export is one Spark Connect `collect()`, which errors rather than truncating (read, not
  run); `unchanged` compares the live count with `len(rows)`. Written files are not re-read (an `OSError` stops
  before the destroy). ARRAY and DOUBLE columns round-trip; timestamps and decimals are strings.
- Lock: `lock.path` equals `sender_lock`'s `bootstrap-dev-dev_.lock`. The fd is non-inheritable except through
  `pass_fds`; the child `flock`s the same open description, so no self-deadlock; the kernel frees it on any exit.
  A stale `WEATHER_SIGNAL_BOOTSTRAP_LOCK_FD` is used only when the inode matches. No leak found.
- `--ledger-from`: restore creates absent files only, runs before catch-up; nothing local is written.
- Destroy scope: guard reads the deployed state and is fail-closed; unchanged from r1.

## Suite

Measured on 7f2e74f plus the 3 break tests (the third and second assert a present defect and pass):
1158 passed in 389 s on the named suite (it includes my 3 tests).
