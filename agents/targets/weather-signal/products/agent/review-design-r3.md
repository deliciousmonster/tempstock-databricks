# Design review, round 3: weather-signal agent and crewkit agent-sdk auth

Reviewer: fresh developer-reviewer. Scratch: `scratch/review3/` (own venv, claude-agent-sdk 0.2.183, CLI 2.1.326). Model calls: 2 Haiku (both mid-turn kill tests, no tool use), about 12 prompt-free `get_server_info` probes. No launchd, no commits, nothing outbound; no process left running. Must-fixes bind only after a separate skeptic reproduces them.

## Verdict

M1 and M2 are closed, and every round-2 should_fix is closed or reduced to a named residue. Two must-fixes remain, both defects in the plan text rather than in the mechanism: the eval bar's denominator is impossible, and the `auth_conflict` check cannot be written against the stated `check()` signature. One more revision, then reproduce.

## Round-2 items

| Item | Status | Where |
|---|---|---|
| M1 supervisor death orphans the worker | closed, measured | agent plan "The run, and its bounds" (Worker lock, Lifeline), A1/A1b. Prototype `scratch/review3/r3sup.py` + `r3worker.py` built from that text with a real SDK client and a fake CLI child: `kill -9` of the supervisor left no worker, no CLI child, lock free, `supervisor_lost` logged, and a second supervisor ran exactly one worker (run.sh A). |
| M2 `api` refuses `tokenSource: "none"` | closed, measured | crewkit plan "The contract", `check` table, `test_check_api`. Fresh `HOME`, dummy key via `options.env`: `{apiKeySource, apiProvider, tokenSource: "none"}`, which the new rule admits; no-sign-in plan shape still refuses on `account_shape`. |
| sf1 fake reports `hook_on_failure_supported` | closed | both "Tests" sections, `test_fake_cli_contract` / `test_fake_contract`. Duplicated in two suites (simplify 2). |
| sf2 end-to-end contradiction | closed | `test_hour_end_to_end` now unpatched; `test_merge_source` carries the disagreement with a stub explainer. Read, not run. |
| sf3 eval thresholds, written action, bar | partly | thresholds and read-back added; the bar is arithmetically wrong (must_fix 1); stale-price threshold has a gap (sf1 below). |
| sf4 billing claim | closed | A2 and crewkit "The invariant" say expected, not measured. |
| sf5 seven dates, turns | closed | `max_turns=40`, `test_fill` seven dates. |
| sf6 usage limit as `llm_unavailable` | closed | "Tools, prompt and output", A7. |
| sf7 late start | closed | A1c and `test_single_instance`; `as_of` + 20 min equals :50, consistent with the :55 poll. |
| sf8 cwd slug | closed | `test_options`, `test_isolation_live`. |
| sf9 listed skills and agents | recorded, not acted on | "Round 3" measured list; stated. |
| sf10 `auth_conflict` | not closed as written | must_fix 2. |

## must_fix

### 1. The eval bar counts 36 faulted runs; there are 27 (agent plan, "MLflow tracing and evaluation", Dataset and Bar)
Claim: the dataset is three clean, three stale, three out of range and three inconsistent hours, each run three times. Faulted hours are 9, so faulted runs are 27 and clean runs are 9. The bar says `downgrade_matches_fault` on "at least 34 of 36 faulted runs", which cannot be met or missed as written, and the Wilson figure "near 0.82" is for 34 of 36. The honest equivalent at 27 is 25 of 27, whose lower bound is 0.77, or 27 of 27 at 0.88. The three repeats per fixture are also not independent draws, so the lower bound overstates the evidence; the effective n for a fixture-level claim is 9. The Verification section still says "12 Haiku turns" for the eval and the item map says "five code scorers" (framing 9); the plan now has 36 turns and four scorers.
Command: `grep -n "three clean\|34 of 36\|12 Haiku\|five code" plan.md`, then `python3 -c "print(3*3, 'faulted runs;', 3*3*3)"` against the stated 36. Wilson at 34/36 is 0.819, at 25/27 is 0.766 (computed, not run against a model).
Also decide the rerun rule. "Every row" for `no_downgrade_clean` (about 200 clean rows) and `no_contradiction` (252) passes with probability 0.13 to 0.14 and 0.08 at a true 1% per-row error, and about 0.5 at 0.3%. That is a defensible bar for a misleading-row gate, but the plan names no rerun, so one flaky row fails the stage 5 exit. Say what a failure triggers.

### 2. `check()` cannot see `auth_conflict`, and the verdict has no place to record it (crewkit plan, "The contract", `check` table, step 7, `test_check_plan`)
Claim: `auth_conflict` is a top-level key of `get_server_info()`, not of `account`. The contract is `check(account: object, backend, cli_version)` and step 7 calls `check(info.get("account"), backend, info.get("claude_code_version"))`, so the function never receives it. The `plan` rule "no top-level `auth_conflict`" and `test_check_plan`'s "subscription shape with an `auth_conflict` beside it refuses" cannot be written as specified. `Verdict` has no field for the `api` mode's "recorded in the verdict". An implementer will either change the signature (the pure-and-total contract changes) or leave the check dead, and the mutation "drop the `auth_conflict` check" would then be red only against a test that cannot exist.
Measured, zero prompts (`scratch/review3/ac.py`): under a key on this signed-in Mac `auth_conflict` is `{api_key_source, token_source}` (3 of 3 keys, plus key and token together); absent for the subscription, the empty key, a bearer token alone, and a fresh-`HOME` key. In every route where it appears the `account` block already carries `apiKeySource`, so the exact-key-set rule refuses first.
Command: `grep -n "def check\|auth_conflict" ~/Developer/databricks/agents/targets/crewkit/products/crewkit-agent-sdk-auth/plan.md`; probe: `env -i HOME=$HOME USER LOGNAME PATH TMPDIR scratch/review3/.venv/bin/python scratch/review3/ac.py key ANTHROPIC_API_KEY=sk-ant-dummy`.
Fix direction: either pass `info` (or `auth_conflict`) as a fourth argument and add a `Verdict.auth_conflict: bool` field, or drop the check (simplify 1).

## should_fix

1. **Lifeline kill is untested for the group.** In `test_supervisor_killed` the fake CLI exits on stdin EOF when the worker dies, so replacing `os.killpg(os.getpgrp(), ...)` with `os.kill(os.getpid(), ...)` leaves the test green (measured: pid-only kill with the idle fake, worker and child both gone; with a fake that ignores EOF the child survives as an orphan, PPID 1). Add that mutation and make the test's fake ignore EOF, as `test_watchdog` already must.
2. **`killpg(getpgrp())` is unguarded.** A worker that is not its own group leader and sees EOF kills its parent's group. Measured: a harness leading its own group started the worker without `start_new_session`, closed the pipe, and died with status 137 (`scratch/review3/f.py`). The supervisor always sets the session, but a direct `agent run` with a stale lifeline descriptor, or a test harness, does not. Guard with `os.getpgrp() == os.getpid()`, else kill the pid only. The plan also does not say how the worker learns the descriptor number or that the thread is skipped when none is given.
3. **A15 is measured only at idle.** "CLI child exits on stdin EOF (measured)" holds for an idle CLI (real CLI, `kill -9` of the worker, child gone within 4 s). Mid-turn, with two Haiku calls: the child outlived `kill -9` of the worker by more than 5 s once and by 31 s once. The supervisor exits after its worker without signalling the group, so a worker killed alone (not by the lifeline) leaves a live CLI mid-turn with the lock free. Add `killpg(worker_pgid, SIGKILL)` after the worker is reaped; the group id cannot be reused while a member lives. Prototype with a fake that ignores EOF (run.sh G): lock free, orphan remains.
4. **A stalled supervisor disables the deadline.** `SIGSTOP` of the supervisor with a 5 s deadline: nothing signals the worker for the 9 s observed, the lock stays held, and launchd sees a running job. The lifeline thread already exists; a worker-side backstop (`monotonic() > start + 1200 + 10` then the same group kill) is a few lines. Not run under launchd.
5. **`supervisor_lost` and the run row.** The worker appends a line and is then SIGKILLed; the plan's reconciliation inserts "any row in the file", but a `supervisor_lost` line has no `as_of`, `started_at` or counts unless the worker writes them first. State which fields it writes. Order the append and the kill so a failed append cannot skip the kill (`try`/`finally`).
6. **Stale-price threshold references data no tool returns.** `stale_inputs` says "two sessions before the latest session". `get_inputs` has no `last_close_date`, and the model has no session calendar for "latest session". Also a stale price series is an hour-level fault, so it hits all seven dates, not "one or two" as the dataset says. Give the date and the calendar in `get_prices`, or move the check to code.
7. **Verification comment** `evals/agent/run_eval.py  # 12 Haiku turns` is 36 (covered in must_fix 1).

## simplify

1. `auth_conflict`: it never fires alone on any measured route, because `apiKeySource` in `account` already refuses. Dropping it removes the signature change, the verdict field and one fixture-by-hand (the shape it guards has never been observed).
2. `test_fake_contract` (crewkit) and `test_fake_cli_contract` (agent) assert the same fake keys; one shared recorded-keys file and one test.
3. Lifeline thread plus supervisor deadline plus launchd `ExitTimeOut` plus the worker backstop in should_fix 4: if 4 is taken, the supervisor's `deadline_killed` could be only the recorder.

## New tests: can each go red?

| Test | Red against | Gap |
|---|---|---|
| `test_supervisor_killed` | round 2's design (lock in supervisor, no lifeline): yes (my r2 prototype and this one); lifeline removed with worker lock kept: yes; write end inherited by the worker: yes (EOF never fires) | pid-only kill survives with an idle fake (should_fix 1) |
| `test_single_instance` | blocking `flock`: yes; late-start check dropped: yes | does not detect the lock returning to the supervisor; `test_supervisor_killed` does |
| `test_fake_cli_contract` | dropping `hook_on_failure_supported`: yes (r2 measured) | duplicate of crewkit's |
| crewkit `test_check_api` | round 2's `"claude.ai"`-only rule: yes, against the `"none"` fixture | none |
| crewkit `test_check_plan` `auth_conflict` leg | cannot be written against the stated signature (must_fix 2); the fixture is synthetic | |
| `evals/agent/run_eval.py` | none by design | bar as above |

## Measured vs read

Measured on darwin: M1 closed (kill -9 supervisor, lock, orphan, second supervisor); kill -9 of the worker alone (lock free, idle child gone, deaf child orphaned, CLI inherits no lock descriptor); kill -9 of the CLI child (worker lives, lock held, as the plan's A8 expects); SIGSTOP of the supervisor; EOF kill with the worker's main thread blocked (fires); non-leader worker (kills the harness); real CLI idle and mid-turn after worker `kill -9` (two Haiku calls, 31 s and more than 5 s); `auth_conflict` across six routes; no-sign-in key shape. Computed: Wilson bounds and pass probabilities.
Read only: all MERGE and eval scorer logic, launchd behaviour, stalled-pipe on a full pipe (the supervisor never writes, so it cannot stall; the stalled case measured is a stopped supervisor), keychain, MLflow.
