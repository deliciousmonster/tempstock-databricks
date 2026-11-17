# Design review, round 2: weather-signal agent and crewkit agent-sdk auth

Reviewer: fresh developer-reviewer. Scratch: `scratch/review2/` (own venv, claude-agent-sdk 0.2.183, CLI 2.1.326). Read-only on Databricks and crewkit. Model calls: 2 Haiku (call 1 hit a 401 before any model ran, call 2 ran), plus about 25 prompt-free `get_server_info` probes. Must-fixes bind only after a second skeptic reproduces them.

## Verdict

Not ready. The revision closes most of round 1, but two new must-fixes stand: a dead supervisor leaves a live worker and a free lock, and crewkit's `api` gate refuses the no-sign-in machine it is written for. One more revision, then reproduce.

## must_fix

### M1. Supervisor death orphans the worker and frees the lock (agent plan, supervisor and `test_single_instance`)
Claim: the lock is held by the supervisor only, and the worker runs in its own session (`start_new_session=True`). `kill -9` of the supervisor frees the lock while the worker keeps running; the next :40 supervisor takes the lock and starts a second worker. Two writers and two Claude children run at once, and the `started`-without-outcome reconciliation can label a live run `crashed`. The plan's mutation list asserts that a SIGKILLed holder frees the lock, which blesses this. The watchdog signals the group only "while the worker is still its unreaped child", which a dead supervisor cannot do.
Measured: prototype `scratch/review2/sup.py` + `worker.py` (reconstructed from the plan, not the plan's code). Command: start `sup.py`, `kill -9 <supervisor pid>`, start `sup.py` again, `pgrep -f worker.py` shows 2 live workers (68544 in its own pgid, 68880).
Fix direction (not verified): the worker takes or inherits the lock (pass the fd with `pass_fds`, or flock in the worker), and the worker exits if its parent is gone. Add a test that kills the supervisor and asserts one worker.
Not tested: how launchd treats the escaped setsid group.

### M2. crewkit `api` rule refuses `tokenSource: "none"` (crewkit plan, `check()` api shape, `test_check_api`)
Claim: the api rule allows `tokenSource` only absent or `"claude.ai"`. On a machine with no sign-in, the SDK reports `tokenSource: "none"`, so `connect` refuses with `token_present` exactly where the README sends "anyone else". The plan says "expected to be absent; not measured"; it is `"none"`. Fixtures cover only signed-in-Mac shapes.
Measured, 4 of 4: `env -i HOME=<fresh empty dir> USER LOGNAME PATH TMPDIR .venv/bin/python hookprobe.py apikey $PWD/cwd ANTHROPIC_API_KEY=<dummy>` gives account `{apiKeySource: ANTHROPIC_API_KEY, apiProvider: firstParty, tokenSource: "none"}`. Plan backend on the same HOME gives `{apiProvider, tokenSource: "none"}`, which correctly refuses on `account_shape`.
Fix: accept `tokenSource in (absent, "none", "claude.ai")` for api; add a fixture per shape; measure the real shape before pinning.
Also measured, holds: a settings-file `ANTHROPIC_AUTH_TOKEN` under `setting_sources=[]` did not change the account (`tokenSource: "none"`), so no extra leak there.

## should_fix

1. Fake CLIs must answer initialize with `hook_on_failure_supported: true` (measured with `fakehook.py`: without it, `HookMatcher(on_failure="block")` raises `CLIConnectionError`, so `test_refusal_writes_run` would fail as `llm_unavailable` for the wrong reason). Neither plan names this. Real CLI reports it true.
2. `test_hour_end_to_end` patches the reader to `buy` where `gold.signal` says `sell`, yet asserts no rationale names another action. The model is told `buy` by the tools, so the two assertions conflict (read, not run).
3. Eval: `action_valid` and `no_contradiction` need the written action, but the eval runs with MERGE off and the action exists only in SQL; this needs a Python copy of the CASE or a read-back. "Stale" and "out-of-range" faults carry no thresholds in the prompt, so the expected downgrade is undefined. A bar of 10/12 on a judge at n=12 is weak (read; no judge run).
4. A2 "bills exactly the backend" is stronger than measured: `~/.claude.json` shows `cachedExtraUsageDisabledReason: out_of_credits`, so overage was not exercised. Say "expected".
5. Plan says 7 dates but `test_fill` says eight; `max_turns=24` margin is thin.
6. A usage-limit hit turns every date into `hold` for the hour; record it as `llm_unavailable`, not a signal.
7. Missed-interval coalescing can start a run at :55 or later; the poll-to-:55 rule needs a late-start skip.
8. Memory path follows the cwd slug only for the plan's cache-dir cwd; under the repo tree it resolved to an ancestor slug (`-Users-jrepp-Developer-databricks`). Keep the cache-dir cwd as a tested invariant.
9. Init still shows 19 skills, 5 agents and 4 builtin plugins despite isolation options; `tools` was only the two `mcp__ws__*`. Decide whether that matters for the prompt budget.
10. `auth_conflict` appears in the info frame under a key on a signed-in Mac; a cheap second discriminator for the gate.

## simplify

1. The `confidence` binding in the MERGE is a no-op; drop it.
2. Drop the 5th code scorer if `action_valid` is already a Delta CHECK.
3. One lock mechanism, owned by the worker (see M1), removes the supervisor-side bookkeeping.

## Measured vs read

Measured: M1, M2, hook denial (call 2: `PreToolUse` saw both tools, denied `get_prices`, allowed `get_inputs`), key beats claude.ai sign-in (call 1: 401 "Invalid API key", account `tokenSource: claude.ai`), account shapes stable (plan 3 of 3, api 6 of 6), `on_failure` fake-CLI failure, no transcript written with `CLAUDE_CODE_SKIP_PROMPT_HISTORY=1`.
Read only: MERGE and CHECKs (no flaw found; double writer harmless per foundation F12), eval design, test red-ability beyond the above.
Not run: launchd install and keychain access from a LaunchAgent, `ProcessType Background` throttling, MLflow on Free Edition, judge URI (`databricks:/databricks-gpt-oss-120b` parse not exercised; pandas missing in my venv), Databricks Connect hang, live no-sign-in api call, subscription overage billing, the supervisor's deadline/group-kill leg.

## Round-1 closed table

| Item | Status | Where / note |
|---|---|---|
| must_fix 1 | closed | A1 + foundation MERGE from `gold.signal`; end-to-end test contradiction (should_fix 2) |
| must_fix 2 | partly | watchdog added; orphan-worker hole is M1 |
| must_fix 3 | closed | plan text and tests |
| must_fix 4 | closed | plan text and tests |
| must_fix 5 | closed in shape | api gate refuses no-sign-in (M2) |
| C1, C2, C4, C6, C7 | closed | crewkit plan steps 1-8 |
| C3, C5 | weakened | `tokenSource: "none"` finding (M2) |
| framing 1-9 (F-a..F-i) | addressed | plan text; eval gaps in should_fix 3 |
