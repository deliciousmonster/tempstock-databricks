# deploy-hardening: design, per item

Branch `deploy-hardening`, rebased on `main`. Lane: `src/weather_signal/bootstrap/`, `resources/`,
`databricks.yml`, `README.md`; plus, by the Lead's message, `setup` and the schema check in
`evals/agent/run_eval.py`. Every probe answer below is read from the source and driven by the
fake workspace in `tests/unit/bootstrap/conftest.py`; nothing here ran against Databricks except
the read-only `proof plan` recorded in the evidence folder.

## 1. A live prod stopped between `bundle` and `live` stays paused (r2 item 1)

Invariant: a set whose schedules were live before a run is live after the next run that finishes.

Cause: `bundle` deploys a live set `PAUSED` when the plan changes anything; the rerun reads the
deployed state, now `paused`, and keeps it.

Fix: before that paused deploy, `phases.bundle_run` writes
`<state>/bootstrap-<target>-<prefix>.live` (`schedules.hold`); `_schedules_live` treats the set as
live when the deployed read says live or the file exists; `live_done` removes it only once the plan
with `UNPAUSED` is empty. The file is written before the deploy, so a failed deploy keeps it.

Probes: deployed read live: live. Paused and no file: paused, as before. Paused and file: live.
The read does not answer: Unknown, nothing deployed (unchanged). A mix: refused (unchanged).

Alternatives: a job tag recording intent (workspace-side, survives a machine change, but a new
variable and a plan diff on every job); refusing a prod rerun without `--live` while paused (does
not recover). The local file fits a POC run from one Mac.

Not fixed: the file is per machine; a rerun from another Mac reads only the workspace. A file left
by a run that never reaches `live`, followed by a deliberate hand pause, would be unpaused by the
next run; the README says where the file is.

Tests: `test_deploy_hardening.py` `test_a_live_prod_stopped_after_its_paused_deploy_ends_live_on_the_rerun`
(fails on base, where `schedules` has no hold; the record is `fails-on-base.txt`), the failed-deploy, paused-prod and scratch cases.

## 2. Ctrl-C between the secret create and the rename orphans the secret (r2 item 4)

Invariant: the agent principal holds exactly one secret per bootstrap that wrote its profile.

Fix: `_write_profile` also catches `KeyboardInterrupt`; with a secret id in hand it deletes the
secret through `_orphan` (or names it for the owner when the delete fails), says so, and re-raises.
Reuse on rerun was rejected: the secret's value is shown only at create.

Not fixed: SIGKILL or power loss in the window, and a Ctrl-C during the create call itself (the id
never reaches bootstrap). README names the manual delete.

Tests: `test_ctrl_c_after_the_create_deletes_the_secret_and_reraises` (fails on base: 0 deletes),
`test_the_rerun_after_ctrl_c_leaves_exactly_one_secret`.

## 3. The LaunchAgent pinned to a worktree's venv

Invariant: the installed LaunchAgent runs a Python in the main checkout.

Fix: preflight, on a target that goes live (`dev`, `prod --live`), stops with exit 2 when the
checkout is a linked worktree (`.git` is a file), naming the main checkout from its `gitdir:` line
(`checkout.linked_main`, injected as `Ctx.linked_main`). It runs before any write. Installing from
the main checkout's `.venv-connect` instead was rejected: the code there can differ from the
worktree's, and `agent.done` compares the plist with the running Python.

Not fixed: a main checkout run under a venv elsewhere (`UV_PROJECT_ENVIRONMENT=/abs/path`); the
proof's `verify` catches that, since it checks the plist's Python is in `<main>/.venv-connect/bin`.

Tests: `test_a_dev_run_from_a_worktree_stops_at_preflight_naming_the_main_checkout` (fails on
base), scratch not refused, the main checkout passes, `linked_main` on both shapes.

## 4. A Genie rerun inside the list lag duplicates the space (r4 S1)

Invariant: one space per title.

Fix: `create` asks for `-o json`, and records the returned `space_id` with its time in
`<state>/genie-<target>-<prefix>.json` before it waits. `found` returns the listed spaces; when
none lists, a record younger than 15 minutes counts if `genie get-space` answers with the title.
Older records, unparsable ones and a 404 are dropped. `get-space` that does not answer is Unknown,
so nothing is created. Scratch `--destroy` and the proof's teardown delete the record.

Probes: listed: done, record dropped. Not listed, record fresh, get-space has it: done. Not listed,
get-space 404: create. get-space unknown: stop, no create. Record older than 15 min: the list
decides, so a space trashed by hand is made again.

Tests: `test_a_rerun_inside_the_list_lag_creates_no_second_space` (fails on base: 2 creates), the
stale-record, missing-space and unanswered cases; `test_r5_live_findings` updated, since a space
now found by its id needs no wait.

## 5. README

Folded in: `schedule_pause` and the paused deploy with its hold file; the agent phase (main checkout
only, the secret's path, Ctrl-C, the :40 schedule); times (UTC tables and crons, Connect's naive
local collect, the 30 h staleness bound); reruns (catch-up throttle and :05 collision, Genie);
prod `train` as `var.owner`; and the teardown-and-reprovision section.

## 6. Open should-fix in the three reviews

deploy-ready r1 (`products/deploy-ready/review-break-r1.md`):

| # | Status | Reason |
|---|---|---|
| 1 orphaned secret on a failed write | fixed earlier | deploy-ready-r2 deletes it by id (r2 review held it) |
| 2 symlinked config replaced | fixed earlier | `os.replace(tmp, cfg.resolve())` |
| 3 lost update | fixed here | the staged file is rebuilt on the config as read after the create; `test_a_profile_written_during_the_create_survives` (fails on base) |
| 4 malformed config quoted | fixed earlier | `_sections` raises `Stop` naming the file |
| 5 non-macOS | fixed earlier | platform check before the create; README says macOS only |
| 6 prod rerun pauses live prod | fixed earlier | `schedules.deployed`; its interrupted case is item 1 |
| 7 dev stays paused with no message | fixed here | `bundle: deploying paused; the live phase, or a rerun if a phase stops, unpauses`, and the hold file |
| 8 settling has no age bound | fixed earlier, out of lane | `settled_too_long` in ingest (deploy-ready-r2) |
| 9 ERA5-hour job SUCCESS on failure | fixed earlier | r2 note 3 records the intended failure |
| 10 throttle fails catch-up | fixed here (README) | rerun line in Reruns |
| 11 prod `train` as owner limits | fixed here (README) | the two limits stated |
| 12 operator gaps | fixed here and earlier | prerequisites, `pbpaste`, data folder were done; the :05 collision and the propagation delay are now in the README |

deploy-ready-r2 r1 (`products/deploy-ready-r2/review-break-r1.md`):

| # | Status | Reason |
|---|---|---|
| 1 interrupted live prod stays paused | fixed here | item 1 |
| 2 settling ages from the seed's last landing | not applicable | `src/weather_signal/ingest/catchup.py`, outside this lane; still open; a bootstrap from a week-old folder fails catch-up once and passes on rerun. For the Lead to route |
| 3 ERA5 job fails on a throttle | not applicable | a note, the intended behaviour |
| 4 Ctrl-C orphans the secret | fixed here | item 2 |

bootstrap r4 (`products/bootstrap/review-break-r4.md`):

| # | Status | Reason |
|---|---|---|
| 1 Genie rerun makes a second space | fixed here | item 4 |
| 2 `find_spec("databricks.connect")` raises with no `databricks` package | fixed here | `context._importable` returns False on `ModuleNotFoundError`; `test_importable_is_false_for_a_module_whose_package_is_absent` (fails on base) |
| Not checked: prod `train` runner lacks CREATE_MODEL_VERSION | not applicable | moot since prod `train` runs as the owner (deploy-ready); limits in the README |

## 7. The teardown-and-reprovision proof

`python -m weather_signal.bootstrap.proof {plan,run,verify,verify-agent}`, in `proof.py` (steps,
I/O), `proof_checks.py` (pure judgements) and `proof_verify.py` (read-only checks). The README's
"Teardown and reprovision (dev)" section is the operator's page; the commands are there.

Taken from the clean runs (`evidence/2026-11-19/clean-run*/`): archive raw files missing from the
data folder before destroy, `bundle destroy` of the dev target (19 resources deleted there,
`prevent_destroy` on the raw schema and volumes notwithstanding, measured from that log), trash the
space, wait out the App's delete (clean-run's first after-listing still showed it), bootstrap with
`--seed-from`, then the counts, jobs, App, agent and score-run checks the Lead did by hand.

Refusals, all before any write: target other than `dev` or a prefix other than `dev_`; a linked
worktree; a Python outside `<main>/.venv-connect/bin`; a data folder without `manifest.json`; any
deployed-state resource outside `dev_` (the deployed state is what `bundle destroy` deletes, so the
guard reads it, not the local config); `run` without `--yes`.

What it does not prove: the App check uses `databricks auth token` for `/healthz`; whether the
Apps proxy accepts that token for this profile is expected, not measured (a 401 fails the check
and names the status). `verify-agent` matches recommendations by `as_of` and `written_at` after
the run's start, not by `trace_id`.

Tests: `tests/unit/bootstrap/test_proof.py`, against the fake workspace: the guard per resource
type, plan writes nothing, each refusal, a full run, an archive mismatch, residue that never
clears, each verify failure, and each agent failure.

## 8. `signals.recommendations_eval` (agent review r1 S1, added by the Lead)

`setup` creates `signals.recommendations_eval` (unguarded, like `agent_runs`): the recommendation
columns plus `eval_run_id STRING NOT NULL`, with the `never_flip` CHECK. `run_eval.py` checks and
reads `n.table("signals", "recommendations_eval")`; only those three lines and the docstring line
changed, beside the agent lane's `connect.session` edit. Tests: `test_recommendations_eval.py`
(every column the eval MERGE inserts exists; the CHECK; a rerun adds nothing; no `gold` left).

## 9. Break review r1 (head 1da6250): M1 and S1-S8

The invariant: `run` destroys nothing it has not archived, and nothing lands between the archive
and the destroy unseen. Every probe that does not answer (`jobs update`, `list-runs`, `volumes read`,
`tables get`, a count) stops the run before the destroy; unknown never authorizes it. New module
`bootstrap/proof_archive.py` holds steps 1-3; `bootstrap/lock.py` the lock handoff. Tests in
`tests/unit/bootstrap/test_proof_r2.py`; the proof fixture moved to `proof_world.py`.

| Item | Status | What changed |
|---|---|---|
| M1 files landed after the listing | fixed | pause every `UNPAUSED` dev schedule (`jobs update`, the listed schedule with `pause_status` PAUSED), wait up to 30 min for every dev job's `list-runs --active-only` to empty, archive, then list and hash again and Stop on any new or changed file. A stop leaves dev paused, and the message names `bootstrap --target dev` as the way back (dev's live phase unpauses). |
| S1 live tables | fixed | the five `signals` tables exported as JSON lines (`default=str`) under `archive/tables/`; recounted before the destroy, a moved count stops it. Not restored: a record. A same-count change (an UPDATE) is not detected. |
| S2 reused `--out` | fixed | `run` refuses an out with `archive/`, `before.txt` or `bootstrap.json`; every archive file is opened `xb`. |
| S3 lock | fixed | `lock.held` takes `bootstrap-dev-dev_.lock` (the file `sender_lock` uses) for the whole run; Busy is exit 75 before anything. The bootstrap child inherits the descriptor (`pass_fds`, `WEATHER_SIGNAL_BOOTSTRAP_LOCK_FD`); `bootstrap_lock` accepts it only when it is the same inode, and `flock` on that shared description succeeds where a fresh open fails (measured in a subprocess test). |
| S4 plan not read-only | fixed | `genie.found(ctx, tidy=False)` and `destroy.residue(ctx, tidy=False)` never drop the record; `plan` uses both. |
| S5 size-only compare, missing root | fixed | every raw-volume file is downloaded and compared by SHA-256 with the data folder (11 MB, 93 files locally, measured); a volume the deployed state names that `volumes read` calls absent stops it. |
| S6 ledger | fixed | `bootstrap --ledger-from DIR` (new): the seed phase creates each ledger file if absent, before catch-up; an existing claim is kept. The proof passes `$OUT/archive/ledger`. |
| S7 profile, `/healthz` | fixed | the LaunchAgent check also wants `WEATHER_SIGNAL_PROFILE=weather-signal-agent`; an `OSError` or `ValueError` from the probe is a FAIL naming it. Whether the Apps proxy accepts the `auth token` bearer is still expected, not measured. |
| S8 interrupt after the rename | fixed | before deleting, `_holds` re-reads the config; a config that carries the new secret keeps it. Control: an interrupt before the rename still deletes. |

Not fixed here: the LaunchAgent (`:40`) is not paused, since the proof does not touch the installed
agent; a row it writes after the export moves a count and stops the destroy, so it costs a rerun,
not data. The pipeline's own tables are not exported; bootstrap rebuilds them from raw.

Fails on base (`fails-on-base.txt` under `evidence/2026-11-19/deploy-hardening-r2/`): 19 of 20 new
tests fail on the rebased r1 head; the control passes. The lock tests fail on base because
`proof.lock` does not exist, not on an assertion.

## 10. Break review r2 (head 7f2e74f): M1 and S1-S4

| Item | Status | What changed |
|---|---|---|
| M1 a rerun after the destroy restores no ledger | fixed | `run --resume` with the stopped run's `--out`: it needs `archive.txt` (written once the archive and its recheck pass) and either no deployed state or a `destroy-bundle.log` (a destroy began). It skips pause and archive, finishes the destroy (no state: Genie trash and residue wait only), keeps the earlier `bootstrap.*` as `bootstrap-<n>.*`, and bootstraps with that folder's `archive/ledger`. A fresh run with no deployed state refuses and names `--resume`, so an empty archive never reaches `--ledger-from`. Restore is `put_if_absent`, so a resume twice claims nothing twice. |
| S1 writes after the recount | fixed | the drain also waits for an agent run (`launchctl print`, `state = running`), then `launchctl bootout` unloads the agent; the plist is untouched and the agent phase's `_installed` (which requires it loaded) loads it again. The counts are taken again inside `teardown`, after the guard and warehouse reads, as the last read before `bundle destroy`. What remains: writes inside `bundle destroy` itself, with every schedule paused and the agent unloaded. |
| S2 stops after the pause name no way back | fixed | `_locked` catches every exception after the pause (`BaseException`, so Ctrl-C too), prints `way_back(p)` and re-raises; a non-zero bootstrap prints it too. |
| S3 the note lacks `--profile`, unpause unmeasured | fixed | the way back is the full command with `--profile`. The live phase no longer trusts the plan alone: `live_done` also needs `schedules.all_unpaused`, and `live_run` deploys only when the plan has changes, then `jobs update`s any schedule still paused (`schedules.set_pause`, shared with the proof's pause). Driven in the fake with every dev schedule paused and a plan that shows no change; no deploy, all UNPAUSED. Whether the real `bundle plan` shows hand-paused schedules as drift is still not measured; the code no longer depends on it. |
| S4 `--ledger-from` off dev | fixed | preflight refuses it on any target but dev, before any probe. |

Tests: `tests/unit/bootstrap/test_proof_r3.py`, 12; all 12 fail on the rebased r2 head
(`evidence/2026-11-19/deploy-hardening-r3/fails-on-base.txt`). The fake workspace now applies
`jobs update` and `launchctl bootout`, and a prod deploy sets its jobs' pause status.

## 11. Break review r3 (head 734d256): M1 and S1-S4

| Item | Status | What changed |
|---|---|---|
| M1 `--resume` destroys a dev deployed again | fixed | resume refuses whenever bundle state is present (`dev is deployed ... cannot be resumed`) and points at the bootstrap line or a fresh run with a new `--out`; with no state, `teardown` never reaches `bundle destroy`. It skips the Genie trash and residue wait when `run.json` records the destroy finished and `destroy.residue` is empty. Once the bootstrap starts, `way_back` prints that bootstrap's argv (with `--ledger-from`), not `--resume`. Both reviewer repros ported, each now refused with one destroy in total. |
| S1 resume binds to nothing | fixed | `proof_record.write` puts `run.json` (run id, profile, prefix, seed folder, ledger paths and sizes) beside `archive.txt` before the destroy; `resume_refusals` stops on a missing record, a scope or seed mismatch, a ledger file absent or of another size, and a `verify.json` whose verdict is PASS. |
| S2 SIGTERM and SIGHUP | fixed | `run` installs handlers for both around the locked run that raise `Signalled` (a `BaseException`), so `_locked` prints the way back and re-raises; the earlier handlers are restored on exit. |
| S3 drain-to-bootout window | fixed | `unload_agent` boots out first, then polls `pgrep -f -- <pattern>` every 5 s for up to 120 s (launchd's ExitTimeOut is 15 s) and Stops, before any export, if a process remains. The pattern is the installed plist's ProgramArguments, anchored and escaped (main's `.venv-connect` python when no plist), so an agent run by another checkout's tests is not waited for: measured here, an unanchored pattern matched a test agent in `.worktrees/agent-hardening-r4`. Without `--`, macOS pgrep reads a leading `-m` as an option and exits 2 (measured). |
| S4 non-GUI session | fixed | `pa.session` runs `launchctl print gui/<uid>` first, before the pause, and Stops when the domain is not visible; `_agent` reads exit 113 as "not loaded" and any other failure as `Unknown`. Measured on this Mac: a missing service exits 113, a domain the session lacks (`gui/99999`) exits 112. That an ssh session fails the `gui/<uid>` print is expected from launchd's per-session domains, not measured. |

Tests: `tests/unit/bootstrap/test_proof_r4.py`, 14 (S2 runs once per signal); all 14 fail on the rebased r3 head
(`evidence/2026-11-19/deploy-hardening-r4/fails-on-base.txt`). The fake workspace now answers the
domain print, an ssh-like session (`gui=False`) and `pgrep` with a count of straggler hits.

## 12. Break review r4 (head 09505e5): M1 and S1-S3

| Item | Status | What changed |
|---|---|---|
| M1 a destroy that fails part-way leads to a bare bootstrap | fixed | `teardown` records `destroy_keys` (the state's `resources.*` keys, first time only) in `run.json` and writes a pointer to the folder beside bootstrap's lock before `bundle destroy`. `--resume` with state present reruns the destroy when the destroy began, the bootstrap did not, and the remaining keys are a subset of `destroy_keys`; otherwise it stops and prints the bootstrap with `--ledger-from`. A fresh run (or a resume of another folder) is refused while the pointer names a folder; the refusal carries that run's command. The pointer is removed when a bootstrap exits 0. `way_back` prints the bootstrap with `--ledger-from` for every stop once `run.json` exists, except during the destroy (`--resume`). The reviewer's repro is ported as `test_M1_a_failed_destroy_is_finished_by_the_resume_it_prints` and the fresh-run refusal test. |
| S1 empty state counts as deployed | fixed | `deployed_state` returns None when the state object holds no `resources.<type>.<name>` key. |
| S2 `not_found` matches "404" | fixed | it matches the CLI's own `Error: ... does not exist / doesn't exist / not found` line, or the API codes `RESOURCE_DOES_NOT_EXIST` and `NOT_FOUND` as whole words. The CLI prints no error code on stderr (measured: `workspace export`, `volumes read`, `jobs get` on absent objects print `Error: ... doesn't exist.` / `does not exist.` only). Two fakes that lacked the `Error:` prefix now carry it. |
| S3 resume's destroy branch | fixed | `teardown(p, destroy_state)`: with False it reads no state and never reaches `bundle destroy`; a resume passes True only in the partial-destroy case above. |

Not fixed: `run.json` binds ledger files by size, not content. A state outside the user's `.bundle/weather-signal/dev`
path still reads as absent (safe, as the review found). The pointer lives on this Mac only.

Tests: `tests/unit/bootstrap/test_proof_r5.py`, 15 (S2 parametrized six ways); 12 fail on the rebased r4 head and the
3 that pass are S2 controls (`evidence/2026-11-19/deploy-hardening-r5/fails-on-base.txt`).

## 13. proof-destroy: dev's holds, and a destroy that deletes nothing

The 1:25 pm MST run on 2026-11-19 paused dev, unloaded the agent and archived (34 raw files, 30
ledger files, 4 tables), then `bundle destroy -t dev` was refused at plan time by the dev holds
deploy-ready 50c62a0 added (`evidence/2026-11-19/proof/destroy-bundle.log`). Review r3 had read a
base without them.

- dev's three holds read `prevent_destroy: ${var.dev_holds}`, a bundle variable defaulting to
  `true`; `teardown` alone appends `--var dev_holds=false` (`proof.HOLDS_OFF`), after the dev_-only
  state guard, the archive and the recount. prod's nine holds stay literal `true`, so no `--var`
  reaches them. Chosen over a temp copy of the bundle root: one argument, no second config to keep in step.
- A failed destroy closes the run only when the bundle state still lists exactly the keys it began
  with and the recount still matches the archive. Then `run.json` gets `destroy_failed_at`, the
  pointer is removed, `--resume` refuses the folder, and the stop prints the bootstrap with
  `--ledger-from` (it unpauses dev and loads the agent), the same way back as every other stop
  after the archive; no stop restores dev by itself. Anything less, an unanswered probe included,
  keeps today's behaviour: pointer kept, `--resume` printed. A resume never closes a run, since it
  holds no archive in memory to recount against.

Measured (read-only, scratch copy): `bundle validate` resolves dev's holds to `true` by default
and `false` with the variable, and prod's stay `true` with it. `bundle plan` does not apply
`prevent_destroy`: with `--var catalog=proof_probe` forcing recreation it lists the same 10 deletes
with and without the holds. That `bundle destroy` passes with the variable is expected, not
measured. Evidence: `evidence/2026-11-19/proof-destroy/`.

Not fixed: "nothing deleted" trusts the bundle state's key list plus the recount of volumes and
tables; a job or the App deleted while the state still listed it would read as untouched, and
bootstrap recreates both.

Tests: `tests/unit/bootstrap/test_proof_destroy.py`, 4; 3 fail on main 5807da0, the fourth (a
destroy that lost a resource stays resumable) is the control.
