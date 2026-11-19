# deploy-hardening break review, round 4 (head 09505e5, scratch copy review-dh4)

Driven against the fake workspace and read from source. No `proof run`, bootstrap or launchctl against the real
machine; no Databricks call at all. Repro file: `review-dh4/tests/unit/bootstrap/test_break_r4.py`
(`uv run --offline pytest tests/unit/bootstrap/test_break_r4.py`). Suite, once, `tests/unit` without my four
`test_break_r*.py` files: 998 passed, 2 skipped (measured, no load generator).

## Earlier repros ported (measured)

r1 M1, r2 M1 and r2 S2 (`test_break_r2.py`, `test_break_r3.py` first three tests): pass as "gone" (Stop, no second destroy,
bootstrap gets `--ledger-from OUT1/archive/ledger`). r3 M1a, M1b and S1 repros: all fail as repros, i.e. the defect is
absent: resume is refused with "dev is deployed ... cannot be resumed", one destroy in total, no `--ledger-from` to a missing
folder. The r2 `rerun_after_a_residue_stop` repro now Stops earlier ("no deployed state ... --resume"); same outcome as r3.
None reproduces.

## Must-fix (1)

M1. After a `bundle destroy` that fails or is killed part-way, every line the proof prints leads to a dead end, and the last
one to a bare `bootstrap` that restores no ledger. `--resume` can no longer destroy anything (state present is refused; state
absent never reaches `bundle destroy`), so the line printed for a failed destroy cannot finish it.
Sequence (measured in the fake; the real trigger, expected not measured, is a destroy that deletes the ledger volume and then
fails or is cut by SIGTERM/Ctrl-C, which `subprocess.run` turns into a kill of the child; the state then lists the rest):
1. `run --yes`: archive passes, `bundle destroy` exits 1. Stop prints `To finish: ... proof run --yes --resume ...`.
2. That `--resume`: exit 2, "dev is deployed (bundle state present), so OUT cannot be resumed; ... start a fresh run with a
   new --out".
3. Fresh run, new `--out`: pauses, then Stops at `archive: /Volumes/.../dev_raw/ledger does not exist, yet the dev state
   deploys it`, and prints `To finish: .../weather-signal bootstrap --profile p --target dev`, with no `--ledger-from`.
   The ledger archived in step 1 sits in the first `--out`; nothing names it. Bootstrap redeploys the ledger volume empty,
   so Alpha Vantage slots already spent are claimed again. dev stays paused and the agent unloaded until then.
Repro: `test_R4_a_failed_destroy_prints_resume_which_is_refused_and_the_fresh_run_prints_a_bootstrap_without_the_ledger`
(passes = defect present).
Fix shape: when `run.json` exists in `--out`, `way_back` for the pre-bootstrap case prints the bootstrap with
`--ledger-from OUT/archive/ledger`; after a failed destroy it says "finish the destroy (`bundle destroy -t dev`), then
`--resume`"; a resume refusal for deployed state names the earlier folder's ledger; a fresh run that Stops at the archive of
a half-destroyed dev should not print a bare bootstrap either. Alternatively let resume rerun `bundle destroy` when the state
equals the one `run.json` recorded (resource keys), which was r3's fix shape.

## Should-fix

S1. An empty `{"state": {}}` file counts as "deployed": resume is refused and a fresh run Stops at the archive. Safe, but a dead
end like M1; treat no `resources.*` keys as absent. Read from source, not run.
S2. `not_found` matches the text "404" anywhere (a request id in a 5xx body). In `deployed_state` that reads as "no state":
safe for the destroy (resume then skips it and waits on residue, up to 900 s), but resume's `genie.trash` has run on a dev that
is deployed. Match the status or the "doesn't exist" phrase only. Read, not run.
S3. `teardown` still holds the `bundle destroy` branch on a resume. It cannot be reached without a deploy landing between two reads
a few microseconds apart (I tried to reproduce it and could not), but a resume should pass `destroy=False` so the invariant is
in the code, not in the order of two calls.

## Questions worked through

- Destroy outside `dev_`: `_guard_state` unchanged; Genie trash is an exact title match `dev_weather-signal`; `refuse_unless_dev`
  runs first. Nothing found.
- Unarchived dev destroyed: the only `bundle destroy` is reached from `_archive_then_destroy` (archive, recount) or on a resume
  that is refused when state exists. Nothing found.
- Bundle-deployed check wrong: engine is `direct` (`databricks.yml`), so `state/resources.json` is the right file, and the path
  uses the same root_path as the dev target. Partial bundle with state gone and UC objects left: non-resume Stops before any
  pause; resume skips destroy and Stops after the 900 s residue wait (safe, manual cleanup needed, no instruction). State on a
  different user's path: reads absent, same safe outcome. Local `.databricks` state is not consulted and not used by direct destroy
  (expected, not measured).
- Signals: `Signalled` is a `BaseException`, so `_locked` prints the way back; the child bootstrap is waited for by `Popen.__exit__`
  and holds the inherited lock descriptor, so no second run starts under it. Handlers are restored before the lock is released.
- LaunchAgent: pause, drain, unload happen only after `session`; every later Stop prints the bootstrap line; the plist is kept.
  The remaining gap is M1 step 3.
- Ledger slot twice via a second resume: run.json binds profile, prefix, seed folder and ledger file sizes (not contents; a same
  size replacement passes, theoretical).
