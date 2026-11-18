---
slug: wmt-switch
task: design_review
round: 4
reviewer: developer-reviewer
plan: products/wmt-switch/plan.md at 0929a90 (round 4)
read against: weather-signal `ui` 9f88ad9 in a detached scratch worktree (removed); fold-repo.sh untracked draft read, not run
---

# wmt-switch design review, round 4

Measured means run here; read means from the source, not run. Databricks calls read-only (`jobs get`, `tables list`, `bundle plan` in `app/`). No deploy, destroy, write or vendor call. PID 55737 was read with `kill -0` (alive); `~/.local/state/weather-signal/` untouched. S7 was settled by the owner: `~/Developer/tempstock/data` is a plain local folder, one disk. The Drive measurements made earlier in the round are dropped; my Drive scratch subfolder is removed (checked).

Verdict: r3 M1 to M4 close on content (G3 predicate, G7 as code, G6 last, G10). One must-fix remains, the resume marker. Per the owner's POC ruling, must-fix is held to losing raw data, destroying something outside the old dev set, or burning fetch quota; the swap recovery and the `-I` launch moved to should-fix.

## Measured

- `bundle plan -t dev` in `app/` at the tag: `0 to add, 0 to change, 0 to delete, 1 unchanged`. G1's second half holds.
- The four job ids resolve to the four named jobs; schedules PAUSED, PAUSED, PAUSED and none (backtest). `tables list workspace dev_silver` carries `table_type` (MATERIALIZED_VIEW 9, STREAMING_TABLE 3) and `pipeline_id` 0e6763d6-... on each, so G10's pipeline-made class is computable.
- `landing(root, c)` keys on endpoint, params (span included) and slot (`backfill.py:120-128@9f88ad9`), and each chunk is one request for all metros, so G7's non-tail test is computable from the plan alone. Slot directory is hour `00` (`_slot_time`).
- `sender_lock` is non-blocking, raises `Busy`, lock file is `<path>.lock`; used by `backfill.py:270` and `history.py:189@9f88ad9` only. The plan's step 1 matches it.
- Swap primitive, local scratch dir: `renamex_np(..., RENAME_SWAP=2)` via ctypes returned 0 for a directory pair and a file pair; calling it again on the same pair swaps back (below). Measured earlier on the Drive path; the local volume is APFS on the same device, not re-run.
- `ps -axo command` filtered by the plan's regex matches four live processes now (the foundation `weather-signal` run, the `wmt-fetch` worker, a Spark JVM under the checkout, and PID 55737's relatives). Fail-safe, but the check refuses whenever any lane is working.

## Must-fix

### M1. `started.json` is written before any destroy, and resume then skips G6

`plan.md:238@0929a90` writes the marker, then the first destroy; `:295-298@0929a90` says a `run` that finds the marker skips G1, G6, G7 and G10. The marker records intent, not that a destroy began. Sequence: gates pass, marker fsynced, `bundle destroy` fails before deleting anything (auth, network, CLI error; exit 1 "rerun resumes"). The tool exits and the held sender locks release. A `history` run lands a file. The Lead reruns `run`: the marker is there, G6 and G10 are skipped, the raw volume is dropped with an unarchived file. That is unknown (did destroy start?) authorizing a drop, the failure the invariant at `:50-55` excludes.
Fix: resume only when the tool observes that destroy took effect (for example `volumes get workspace.dev_bronze.raw` returns not-found, or the pipeline id is gone); otherwise delete the marker and run every gate. Write the marker after observing, or carry a `phase` field the destroy step advances.
Reproduce: `test_retire_resume.py` with a runner whose first `bundle destroy` exits 1 with nothing deleted, then a second `run` with a volume fake holding one extra file; today's design destroys without G6 failing.

## Should-fix

- **S0a. Swap recovery re-runs a swap, which undoes it.** (was M2; no raw data is lost, `data/raw` ends as the old complete copy and G5 refuses the mismatch.)
  `plan.md:312-318@0929a90`: "finish the swaps `swap.json` lists forward". `RENAME_SWAP` is an involution (measured: second call on the same pair restores the first state). A kill after `raw` is exchanged and before the journal records it makes recovery swap `raw` again: old `raw` back in `data/`, then `README.md` and `manifest.json` go forward, then `.staging` (now holding the new `raw`) is removed. Result: new manifest over old `raw/`, the new copy deleted. The text also says to rename back from `.staging/old/<name>`, a path that no longer exists once the swap puts the old copy at the staged path (`:305-306`). `test_archive_swap.py` claims "recovery ends with the manifest matching `raw/`", which this sequence violates.
Fix: decide each step by content, not by the journal: a name is done when `data/<name>` equals the staged new copy's identity (manifest sha256 for `raw` walk, file sha for the other two); never swap a name already done. Write the journal before and after each swap and test the kill between the call and its journal line.
Reproduce: in a scratch dir, `renamex_np(new/raw, raw, 2)` twice; `cat raw/a` prints the old value.
  - **S0b. The tool cannot be launched as written.** (was M3; it fails loudly before any act.)
  `plan.md:442,444@0929a90` run `python -I agents/tools/retire-old-dev.py`, and `:132-137` splits the tool into `retire_gates.py`, `retire_coverage.py`, `retire_inventory.py` beside it. `-I` implies `-P`, so the script directory is not on `sys.path`. Measured with the Connect venv's Python 3.12.13: `python -I a.py` (with `import b` beside it) raises `ModuleNotFoundError: No module named 'b'`; without `-I` it runs.
Fix: drop `-I` and set `sys.path[0]` explicitly in the script, or run `python -P`-free with an explicit insert; add a test that launches the script as a subprocess with the Verification command line.
Reproduce: `mkdir t; printf 'import b\n' > t/a.py; echo X=1 > t/b.py; <venv>/bin/python -I t/a.py`.
  

- **S1. Resume runs G3 against deleted resources.** `:296@0929a90` reruns G3 on resume; after the main destroy the pipeline and jobs are gone, `pipelines get` and `jobs list-runs` error, and the Failure table makes an error refuse. The path built for that case cannot pass. Treat not-found as the resume's expected answer for G3 only, and look for the marker across `retired/dev-*/`, not today's date.
- **S2. Delete-by-id never checks the name.** `:285-290@0929a90` deletes what `get` by id returns. The Lead hand-copies the Genie and dashboard ids into the source; require `get(id).name` to equal the table's name before the verb.
- **S3. G10b skips file contents of `ledger`, `seed`, `ui`.** `:229-231` compares object lists and Delta versions; the three volumes were exported at G9, minutes earlier. Re-list their files and sizes in G10b (writers are locked or paused, so cheap insurance).
- **S4. G1's worktree is created after it is needed.** `bundle plan` and `validate` run in the block at `:225-228`, but the detached worktree is act step 1 (`:279`). Create it in phase A.
- **S5. The tag check needs `^{commit}`.** The tag is annotated (`:106-108`); `rev-parse dev-retire-base` returns the tag object. Compare `dev-retire-base^{commit}` to `9f88ad9...`.
- **S6. G7's tail test is loose.** A tail chunk passes if any file of the source sits under its start day. Its request key moves with the span only; pin the tail to `plan(d)` span or to the previous day's span, not any file. A chunk that was a tail when landed but is not one under `plan(d)` will report absent (fail-safe).
- **S8. `ps` regex refuses on peers' lanes.** Fail-safe; name the PIDs it ignores (the Lead's own) or the Lead will edit the check to pass.
- **S9. The 400-line module split** (`:132-137`) is expected, not measured; ignore until the code exists.

## Where the retire tool could be smaller (POC)

- Drop the atomic exchange and `swap.json`. Rename the old `data/raw` aside, rename the new one in, write `manifest.json` last, delete the aside after G5 passes. The two-call window is seconds with PID 55737 gone and G8's second copy in hand; this removes S0a entirely.
- Resume: no marker. A `run` re-runs every gate unless `dev_bronze.raw` is already gone, in which case it goes straight to residue. That is one observed fact and fixes M1.
- Keep G3, the sender locks, G6 equality, the G7 count and G10's leftover check: each guards raw data or quota. Cut `ps`, the G1 `bundle plan` of `app/`, G4's 24-hour widening, and the `retire_inventory.py` split into a function in the one file.

## Closed or held

- r3 M1: IDLE plus terminal updates, any other or missing value refuses (`:208-216`). Closed in text.
- r3 M2: G7 is a pure function over the plan, the manifest and G6's rows; `plan(d)` at the manifest date answers the day-keying. Closed, subject to S6.
- r3 M3: G6 is the last remote call and the test asserts it. The gap after it is local. Holds; the bundle's own pre-destroy reads inside `bundle destroy` are not inspectable and not in the claim.
- r3 M4: G10a/G10b classify every object; repro measured today's contents fit the classes. Closed.
- Fold: `fold-repo.sh:92` has `--no-tags` and `:113` makes the second parent the old tip (untracked draft, read, not run); the plan's tag-after-fold on the full id holds, and `ui` is 9f88ad9 in the old repo. Fold refuses while `retired/` or `.worktrees/` exists, so the retire's `retired/dev-<date>/` must follow the fold, which the Order says.

Footer: written by developer-reviewer, round 4, read at ui 9f88ad9 and workspace 0929a90; scratch worktree and Drive subfolder removed. Not yet reproduced by a separate skeptic; a must-fix binds only after one does.
