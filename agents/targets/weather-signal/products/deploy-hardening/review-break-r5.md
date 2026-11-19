# deploy-hardening break review, round 5 (head 87ec766, scratch copy review-dh5)

Driven against the fake workspace and read from source. No `proof run`, bootstrap or launchctl against the real machine; no
Databricks call; nothing under `~/.local/state/weather-signal` read or written. Repro file:
`review-dh5/tests/unit/bootstrap/test_break_r5.py` (`uv run --offline pytest tests/unit/bootstrap/test_break_r5.py`; a test
passes when the defect is present). Suite, `tests/unit` without my `test_break_r*.py` files: 1018 passed, 2 skipped
(measured; I ran it twice, the first call's output was cut off by a `-x` tail), no load generator.

## Verdict: 0 must-fix, 3 should-fix. The happy path is safe to run.

## Earlier repros ported (measured)

r1 to r4 repros copied from review-dh{,2,3,4} and fixed for moved helpers (`proof_archive.archive`, `proof_world`).
r1 M1: Stops at "landed after the archive ... nothing destroyed". r2 M1 and rerun-after-residue: the fresh run is now refused
by the pointer, one destroy. r3 M1, M1b, S1: one destroy in total, no `--ledger-from` to a missing folder. r4 M1: `--resume`
reruns the destroy (rc 1 only because my fake keeps failing the destroy; one more `bundle destroy`, ledger path intact).
Each fails as a repro, i.e. the defect is absent. None reproduces.

## Happy path (plan, run --yes on a healthy dev, verify)

Read from source and the fake, not run live. Nothing outside `dev_`: `refuse_unless_dev` first, `destroy_refusals` on the
state read twice (before the pause and again in `teardown`), Genie trash is an exact title match. No unarchived data: archive,
then an unchanged-list and recount, then the recount again as the last read before `bundle destroy`; pointer and `destroy_keys`
are written after that and before the destroy. Ledger: archived and put-if-absent restored by the bootstrap it starts. Agent:
bootout only after the session check; every later stop prints a command that reloads it; a bootstrap exit 0 runs the agent
phase. The pointer is cleared only after the proof's own bootstrap exits 0.

## Must-fix: none

## Should-fix

S1. A bootstrap run by hand never clears the pointer, so every later fresh run is refused. Single fault: the proof's own
bootstrap exits non-zero (Apps daily limit, a flaky phase); the proof prints `bootstrap ... --ledger-from OUT/archive/ledger`;
the operator runs it and it exits 0. `proof_record.bootstrap_ended` is the only unlink, and nothing in bootstrap or `verify`
touches the pointer. A fresh run then stops with "began a destroy and has not finished" and prints that same bootstrap line;
`--resume OUT` stops with "this run's bootstrap has started". The only exit is deleting
`~/.local/state/weather-signal/proof-dev-dev_.json` by hand, which no message or README line says. README says "until a
bootstrap exits 0". No loss, ledger and agent are fine. Repro: `test_S1_a_hand_run_bootstrap_that_exits_0_never_frees_the_next_run`.
Fix shape: have `verify` (or a successful `--resume` after a hand bootstrap) clear the pointer when dev is deployed and the
folder's `bootstrap_began_at` is set, or print the file to delete.

S2. Pointer missing or unreadable after a partial destroy reopens r4 M1 step 3. Two faults: a `bundle destroy` that deletes the
ledger volume and fails, plus the pointer gone (deleted, different HOME or state dir, torn write on kill since `write_text` is
not atomic, or a relative `--out` read from another cwd, where `pending` finds no `run.json` and fails open). A fresh run
Stops at the archive and prints a bare `bootstrap` with no `--ledger-from`; the first folder's ledger is named nowhere, and
the bootstrap redeploys the ledger volume empty (slots respent). Repro: `test_S2_two_faults_pointer_lost_after_a_partial_destroy_prints_a_bare_bootstrap`.
Fix shape: when the archive Stop is "does not exist, yet the dev state deploys it", say that a destroy began elsewhere and not
to bootstrap; or find the folder from `run.json` files under the evidence root.

S3. `not_found` can still skip the table export. Two faults: a failed `tables get` on a table that exists, whose `Error:` line
contains "not found" or "does not exist" (a gateway page, or Unity Catalog hiding a table the profile cannot see), plus a dev
destroy. `_count` returns None, the table is logged "absent, nothing to export", it is not in `got.rows`, so the recount never
checks it, and the destroy runs. The regex is tighter than r4's "404" and the fake needs a worded error to hit it, so this is
expected rather than seen live. Repro: `test_S3_false_not_found_on_tables_get_skips_the_export_then_destroys` (the fake table
is empty, so it shows the skip, not lost rows). Fix shape: when `tables get` says not found, confirm with `schemas get` or a
`tables list` on the schema before calling it absent. The same false match on `workspace export` in a resume reads as no state
and trashes the Genie space of a deployed dev, then waits on residue and stops; the space is recreated by bootstrap (read, not run).

## Questions worked through, nothing found

- Subset check: it compares key names. A dev redeployed by hand between a failed destroy and the resume, with the same keys,
  and no proof bootstrap, would pass it and be destroyed with data the archive lacks. That needs a hand deploy no printed line
  tells the operator to run (a failed destroy prints only `--resume`; the pointer refusal prints `--resume` while the bootstrap
  has not begun). Read from source; not rated.
- Resume with state present does no recount or re-archive. Dev is paused and the agent unloaded in the run that began it, so
  nothing writes in between (expected, not measured).
- Resume with no state and no recorded destroy: Genie trash and a residue wait only; no `bundle destroy` is reachable
  (S3 of r4 is in the code: `destroy_state` False reads no state).
- `_exists` false not_found: a deployed volume Stops; an undeployed one cannot reach the destroy.
- Lock: the pointer check runs before the lock is taken; two runs racing it are stopped by the lock itself.
