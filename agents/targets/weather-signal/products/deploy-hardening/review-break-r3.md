# deploy-hardening break review, round 3 (head 734d256, rebased on main 19c6391; scratch copy review-dh3)

Read from source and driven against the fake workspace. Nothing ran against Databricks; no `proof run`,
bootstrap or launchctl. Tests: `review-dh3/tests/unit/bootstrap/test_break_r3.py` (6; run
`uv run --offline pytest tests/unit/bootstrap/test_break_r3.py`). Suite, once, `tests/unit`: 986 passed, 2 skipped
before my sixth test was fixed (a fake-setup error of mine, not the branch); the 6 pass alone.

## Round 2 ported

- r1 M1 (file lands after the archive): gone, `proof.run` Stops "landed after the archive", no destroy.
- r2 M1 (rerun restores no ledger): gone for the stopped-at-residue case. A new `--out` is refused naming `--resume`;
  `--resume` bootstraps with `OUT1/archive/ledger`.
- r2 S2 (Unknown after the pause names nothing): gone; the stop line carries `bootstrap --profile p --target dev`.
- r2 S4 and the S1 launchctl design: read, see below.

## Must-fix (1)

M1. `--resume` destroys a dev that is deployed again, with no archive, pause or recount. The guard in
`proof._locked` refuses a deployed dev only when `destroy-bundle.log` is absent. That log is written by the first
destroy and never removed, so it proves a destroy once began, not that the deployed state is the one archived.
Two ways in, both measured:
a) A bootstrap that exits non-zero after it redeployed dev prints `to finish: ... --resume` (`way_back` with
`destroying` true). Following that line runs `bundle destroy --auto-approve` on the fresh dev: its ledger claims
(Alpha Vantage slots the failed bootstrap's catch-up spent), rows and files are gone, and the bootstrap restores only the
pre-bootstrap `archive/ledger`. A slot claimed twice on the shared key, the exact loss r2 M1 was about.
b) `--resume --out <any earlier finished run>`: that folder holds `archive.txt` and `destroy-bundle.log`, so a
live, newer dev is destroyed against a stale archive.
Repro: `test_M1_resume_after_a_failed_bootstrap_destroys_the_new_dev_unarchived` (second `bundle destroy`, no
`tables get`, no new `jobs update`) and `test_M1b_resume_with_the_folder_of_an_earlier_completed_run_destroys_current_dev`.
Both pass, so the defect is present.
Fix shape: resume may destroy only when the state is absent, or when it is the state the log records. Write the
deployed state's identity (resources.json `lineage` or serial, or the sorted resource keys plus job ids) beside
`archive.txt` before the destroy, and have resume compare it; with a mismatch, Stop and tell the operator to run
`bootstrap` (after a failed bootstrap) or a fresh run. A non-zero bootstrap should print `bootstrap ...` (rerun it),
not `--resume`.

## Should-fix

S1. `--resume` binds to nothing. `archive.txt` is only a flag; a folder holding just that file, with no `archive/ledger`,
is accepted when dev has no state, and `--ledger-from` then names a directory that does not exist; `files_under`
returns `[]`, so nothing is restored and nothing says so (`test_S1_resume_restores_a_ledger_from_a_folder_with_only_archive_txt`,
passes = present). A folder from a different run (older ledger) restores a ledger missing later claims. Write
`run.json` (profile, prefix, seed, deployed-state identity, ledger file list with sizes) at archive time; resume checks
it and `--ledger-from` Stops on a listed file that is absent.
S2. SIGTERM and SIGHUP (a closed terminal) are not caught: `_locked` handles `BaseException`, which does not include a
signal's default kill. Dev stays paused and the agent unloaded with no line. Read, not run. Install a handler that raises.
S3. `unload_agent` can kill an agent run that starts between `drain` and `bootout` (the :40 start). The run is cut after
`ExitTimeOut` 15 s; a half-written `agent_runs` row is then exported. Narrow window; read, not run.
S4. `_agent` reads `launchctl print` rc 1 as "not loaded". From a session without the gui domain (ssh) the agent is
running and is not unloaded, with a message "not loaded". The recount still catches count moves. Read, not run.

## Questions worked through

- `launchctl bootout gui/<uid>/dev.weather-signal.agent`: the label is `launchd.LABEL`, the domain matches
  `launchd.commands` and the install path. Argv assembled in code, read; never executed.
- Restore on every exit: Stop, `Unknown`, OSError and Ctrl-C after the pause print `way_back`; `bootstrap --target dev`
  reaches the agent phase (dev always `goes_live`), `agent.done` is False when `_installed` finds the plist but
  `launchctl print` rc != 0, and `agent install --yes` runs bootout then bootstrap. A bootstrap that stops before the
  agent phase leaves it unloaded; its stop line says rerun. The plist is untouched (`launchd._install` rewrites the same
  body). Gaps: S2 above, and an operator who never follows the line.
- `jobs update` cannot reach a non-dev job in the proof: `schedules._scheduled` calls `jobs list --name <prefix><name>`
  (exact match) for jobs `scheduled_jobs` finds in resources/, and the proof refuses any scope but dev_. In prod's
  live phase it unpauses only when `_schedules_live`, and `deployed()` Stops on a mix, so a hand-paused prod job is
  not silently unpaused. A dev job paused by hand before the proof is unpaused by the live phase (as before).
- `--ledger-from` off dev: refused in preflight, before any probe. Restore is `put_if_absent`.
- Recount last: `last_check` runs after `_guard_state` and `_warehouse`, immediately before `bundle destroy`; on a
  resume it is `list` (no recount), which is why M1 loses data.
- Destroy scope: `_guard_state` is unchanged and runs on resume too; nothing outside `dev_` reaches `bundle destroy`.
- Lock: held across a resume; no leak found.
