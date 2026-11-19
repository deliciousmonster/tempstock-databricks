# deploy-ready: break review r1

Reviewed `deploy-ready` be8e612 (code 29f3541) against base `ui` 04e10f6, on a scratch worktree. POC rules: must-fix only for data loss, wrong destroy, quota burn, a leaked secret or a broken deploy path.

## Verdict

No must-fix reproduced. Eleven should-fix. The agent phase never puts the secret in argv, stdin, a printed line, an exception it raises itself, evidence or test output; the pause variable keeps scratch paused and stops a prod deploy going live without `--live`.

## Measured

- `uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir <copy> --base ui`: pass (comments, lengths, duplication, branch-against-ui).
- `uv run pytest tests/unit -q` on the copy: 813 passed, 2 skipped. Fails-on-base evidence in the branch lists 8 files red on 04e10f6 and green on 29f3541; the gate output above covers the rerun.
- No Databricks call, no Open-Meteo/Yahoo/Alpha Vantage call, no touch of `~/.databrickscfg` or the data folder; the probes below used the branch's own fake runner and a temp config file.
- `databricks service-principal-secrets-proxy create --help` (local, v1.26.0): the verb exists and takes the SP id; the JSON field name `secret` is assumed from the fake, not measured against a workspace.

## (a) Secret handling

Clean: the create's stdout is parsed in memory (`bootstrap/agent.py` `_create_secret`); a non-zero exit raises `Stop` with a fixed line (no `r.tail()`); the JSON-error paths name no body; install's argv holds the profile name only; the plist carries no secret; `grep -i secret` over `agents/evidence/2026-11-19/deploy-ready` finds only a test name. A rerun with a complete section makes no create call (`test_a_done_mac_creates_no_secret...`).

Should-fix, each reproduced with a throwaway test in the copy's `tests/unit/bootstrap` using `fresh_mac` (removed after the run; nothing committed):

1. **Secret orphaned when the write fails.** `_create_secret` runs, then `_append_profile` raises (injected `OSError(ENOSPC)` on `os.replace`). Measured: 1 create after the failure, 2 after the rerun, since the section is still absent. The value is lost and a second one is minted. An SP holds a small fixed number of secrets, so repeated failures burn the cap. Cheap fix: write the profile in the same step as the create, or on failure print the instruction in `MANUAL` and tell the owner to delete the orphan; at minimum catch `OSError` and say so.
2. **A symlinked `~/.databrickscfg` is replaced by a regular file.** Measured: after the phase `is_symlink` is False and the dotfile target has no agent section. The profiles are intact but the link, and any dotfiles repo behind it, is broken. `os.replace(tmp, cfg.resolve())` fixes it.
3. **Lost update.** The file is read, then replaced, with a fixed temp name and no lock. A second writer between the two (a `databricks auth login` in another shell) loses its profile. Measured with an injected writer: `[newprofile]` did not survive. The window is microseconds; `fcntl.flock` on the config or a re-read just before `os.replace` narrows it.
4. **A malformed config leaks its line in a traceback.** `_sections` lets `configparser.ParsingError` escape; its text quotes the offending line. Measured: a line `token dapi...` inside a section appears in the exception text. Catch `configparser.Error` and `Stop(2, ...)` naming the file only.
5. **Non-macOS.** Read from source, not run: `launchctl` is called with no platform check (`agent.py:70`, `launchd.py:68`). On Linux the phase mints a secret, writes it, then `subprocess.run` raises `FileNotFoundError` as a traceback. The README says nothing about macOS only. A `sys.platform` check before the create would stop early.

## (b) Schedule pause

Held: `scratch` defaults to `PAUSED` and has no preset; `goes_live()` is false for scratch and for prod without `--live`, so `bundle_done` plans and deploys `PAUSED` there and `live_done` only prints; a hand `bundle deploy -t dev` takes `UNPAUSED` from the target; every scheduled job (`ingest`, `score`, `ui_snapshot`) carries the variable (`test_bundle_schema.py` asserts the set). `resources/pipeline.yml` has no schedule.

Should-fix, read from source, not run:

6. **A prod rerun without `--live` pauses a live prod.** `bundle_done` on prod keeps `ctx.pause = "PAUSED"`; against a deployed `UNPAUSED` set the plan shows three job updates and the bundle phase deploys them paused. The README line "rerunning on a finished workspace writes nothing" is false for that case, and the design note says only that a hand deploy does. Refuse, or plan with `UNPAUSED` when the deployed schedules are live.
7. **A rerun over live dev with any plan change leaves dev paused until `live`.** If a phase between them stops (catch-up, train), dev stays paused with no message saying so. Expected from the code; the live proof is the Lead's devops run.

## (c) Catch-up settling

Held: a failed chunk or ticker raises `CatchUpFailed` from `main`, so a wheel task fails. Only a history whose single missing close equals `latest_closed_before(fetched_at)` is `settling`; an earlier null, or two missing closes, stays `invalid` (tests `test_a_null_close_before_the_newest...`).

Should-fix:

8. **Settling has no age bound.** The flag is evaluated against the newest closed session at fetch time, so a source that is always one session behind at fetch time returns `settling` every run: nothing lands, `failed` stays 0, the job succeeds, and only `Report.settling` in the log says so. A given session cannot hide past the next day, but a ticker can go without a landing indefinitely. Turn it into a failure once the session is older than, say, a day after its close (`COMPLETE_AFTER` is 15 minutes).
9. **The daily ERA5-hour run still ends SUCCESS on failure.** `code = 1 if a.catch_up == "true" and cu.failed else 0`: with `catch_up=false` at `ERA5_HOUR` the catch-up runs and a failed chunk is swallowed, as before. The plan asked that a real failed chunk fail the job.
10. A transient Open-Meteo or Yahoo throttle now fails a bootstrap catch-up (it counts as `failed`); that is the intent, but the fresh-clone README does not say to rerun.

## (d) Prod `train` as the owner

The design is sound on the platform facts it cites; the alternative grants cannot set `@champion`. Consequences, read from the bundle and `train.py`, not run on prod:

11. `owner` defaults to `${workspace.current_user.userName}`, so `run_as` is whoever deploys. A deploy by a service principal puts an application id in `user_name` and the deploy fails; the job also stops working if that person is deactivated. Grants still hold: the runner keeps `EXECUTE` on the model from `resources/catalog.yml` and `setup.py` grants are untouched; `train` writes a model version and an alias, no table the runner needs `MODIFY` on. The design note should state both limits.

## (e) Operator experience from a fresh clone

12. The command and inputs are accurate against the code, and each rerun message names one command. Gaps: no prerequisites line (the `databricks` CLI at 1.26 or later, `uv`, workspace admin, macOS); the key step `printf '%s' '<key>' > ...` writes the key to shell history (read it from a prompt or `pbpaste`); "the data folder the local fetch writes" gives no way to produce it from a clone; `bundle run ingest` catch-up can collide with the scheduled run at `:05` on a rerun (`max_concurrent_runs: 1`, queue off), which is a skipped run, not a failure to the operator's eye; whether a new secret signs in at once is unmeasured, and `agent.done` calls `current-user me` right after the create, so a propagation delay would stop the run as Unknown (a rerun is safe, no second secret).

## Not reproduced / not run

Nothing was attempted against a workspace. Free Edition secret creation, the real JSON field name, launchd load and plan idempotence on a finished dev are the Lead's devops run.

## Should-fix count

11 (items 1-9, 11, 12; item 10 is a note).
