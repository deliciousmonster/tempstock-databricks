# Reproduction, round 1: agent plan must_fix (skeptic, 2026-11-17)

Round 1. Findings from `review-design.md`, read against `plan.md` (no code exists). Each command was run before the item's reasoning was read. Scratch: `scratch/repro/` (own venv, Python 3.12, claude-agent-sdk 0.2.183; `fakecli.py` is a fake CLI passed as `cli_path`). Haiku calls: 0 of 4. Zero-prompt `get_server_info` probes: 5 (A to D, plus `c4.py`). Profile `weather-signal` and crewkit used read-only (crewkit modules loaded by path, `crewai` stubbed, dummy values only). Outputs under `scratch/repro/out/`.

Result: 12 items, 12 reproduced, 0 not reproduced. Items 1, 2 and C3 to C7 reproduce an absence in the plan or in crewkit (grep or script on the code as it stands); items 3, 4 and C2, C5, C6 run a script that hits the defect.

## must_fix

**1. Reproduced (read, by grep).**
`grep -n "gold.signal" plan.md` prints nothing (rc=1). The only MERGE source in the foundation is at `../foundation/plan.md:518-535` (`FROM <cat>.gold.signal s`, no action parameter). The agent plan builds `Recommendation.of(row, ...)` from the in-memory `fn_agent_inputs` row and says only "Recommendations MERGE ... foundation F10" (A10). Foundation F10 is the table-properties read; the MERGE is F12 (`foundation/plan.md:571`). The plan never states that Python passes only `(target_date, reason, rationale)`. Not run: no code, so a wrong in-memory `signal_action` passing `settle` and the CHECK is read, not demonstrated.

**2. Reproduced (measured, stand-in for the sync call).**
`grep -n "LOCK_NB\|alarm\|ExitTimeOut\|watchdog" plan.md` prints nothing. `scratch/repro/item2.py` runs the plan's bound, `anyio.fail_after`, scaled to 1 s around a sync call on the loop thread:
```
sync call of 6 s under fail_after(1):  finished without timeout / elapsed 6.0s
sync call that never returns:           still running when the parent killed it at 8 s (exit 124)
second instance, blocking flock (no LOCK_NB): still waiting at 5 s, no overlap outcome
```
Caveat: `time.sleep` stands in for the Databricks Connect gRPC read and the MLflow flush; neither was run.

**3. Reproduced (measured, fake CLI).** `scratch/repro/item3.py`, `out/item3.txt`:
```
mid-turn kill,  handler catches only ProcessError       : caught ProcessError: ... exit code -9
mid-turn kill,  handler catches only CLIConnectionError : ESCAPED ProcessError
kill before query, catches only ProcessError            : ESCAPED CLIConnectionError
kill before query, catches only CLIConnectionError      : caught CLIConnectionError
```
`test_child_killed.py` kills mid-turn, so the planned mutation "catch only `ProcessError`" stays green; A8's exception is wrong for that case. The fake CLI reproduces the SDK's reader path, not the real CLI; the review's own real-CLI measurement agrees (`ProcessError`).

**4. Reproduced (measured, fake CLI that never answers, bound injected at 2 s).** `scratch/repro/item4.py`, `out/item4.txt`:
```
explicit_in_finally      live children after the finally block: 0   | after process exit: 0
asyncwith_no_explicit    live children after the finally block: 0   | after process exit: 0
bare_no_disconnect       live children after the finally block: 1   | after process exit: 0
```
Deleting the `disconnect()` line leaves the test green whenever the client is in `async with` or the `pgrep` runs after the process ends. It goes red only for a bare client checked inside the live process. `grep -n -i "inject" plan.md` finds no injectable bound, so the planned test also waits the real 120 s.

**5. Reproduced (measured probes plus read).** `grep -n "ANTHROPIC_API_KEY" plan.md` shows the key only as a scrubbed name and a fallback "A2 would have to admit by name"; A2 as written lists only the subscription shape, so the API-key shape (`subscriptionType: None`, keys `apiKeySource`, `tokenSource`, spike `run-billing.log`) is refused and no mode admits it. Probe B, `ANTHROPIC_API_KEY=` empty under `env -i`:
```
{'subscriptionType': 'Claude Ultra', 'apiProvider': 'firstParty'}   (same as the clean probe A)
```
An empty key is read as unset and the gate passes the subscription shape. Not run: an api mode does not exist to run.

## crewkit contract

**C1. Reproduced.** `scratch/repro/ck.py`, `out/crewkit.txt`:
```
auto, key set, no pin                -> api
auto, no env key, key file exists    -> api
pinned plan, key set                 -> plan (child env carries no key)
```
`grep -n "CREW_LLM_BACKEND" plan.md` prints nothing: the plan, its plist and its tests do not pin `plan`.

**C2. Reproduced.** With `ANTHROPIC_BASE_URL`, `CLAUDE_CONFIG_DIR`, `CLAUDE_CODE_USE_BEDROCK`, `AWS_*` and `CLOUD_ML_REGION` set, `plan_llm._env()` forwards all of them and removes only `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN`. Probes: `ANTHROPIC_BASE_URL=http://127.0.0.1:9` gives `{'subscriptionType': 'Claude Ultra', 'apiProvider': 'firstParty'}`, identical to clean, so the gate cannot see a redirected route; `CLAUDE_CONFIG_DIR=<empty dir>` gives `{'subscriptionType': None, ...}` with keys `apiProvider`, `tokenSource`, a shape the plan's `CLAUDE_CODE_*` prefix does not scrub.

**C3. Reproduced (absent).** No name containing gate, verdict or account in `crewkit/llm.py` or `plan_llm.py`; `backend()` returns a string.

**C4. Reproduced.** `scratch/repro/c4.py`, `out/c4.txt`: after `get_server_info()` returned and with no `query`, 15 s of `receive_messages()` yielded 0 frames, so the init frame (A3) exists only after a prompt is sent. The plan does not say A3 is detect-only (`grep -n "detect" plan.md` prints nothing). Crewkit has no session handing back options after a pass (grep for `claude_agent_sdk`, `ClaudeSDKClient`, `get_server_info` under `crewkit/src` prints nothing). Not run: the fake-CLI bearer-shape test.

**C5. Reproduced.** With a dummy key file, `llm()` leaves `ANTHROPIC_API_KEY` in `os.environ`; with a whitespace-only file it sets `''` and does not refuse.

**C6. Reproduced.** `backend()` on `CREW_LLM_BACKEND=typo` raises `SystemExit`, not an `Exception`, so `except Exception` does not catch it. No SDK path exists in crewkit (same grep as C4).

**C7. Reproduced (absent).** `grep -rn "claude --version\|cli_version\|claude_code_version"` under `crewkit/src` prints nothing; no verdict records the CLI version and no live-CLI test is named.

## Not run

launchd, keychain, MLflow to Free Edition, Databricks Connect (a stand-in was used in item 2), the 16 planned tests (none exist), a real-CLI mid-turn kill (the fake CLI was used instead).
