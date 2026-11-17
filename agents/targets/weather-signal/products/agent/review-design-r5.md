# Design review, round 5: weather-signal agent and crewkit agent-sdk auth

Reviewer: fresh developer-reviewer. Scratch: `~/Developer/databricks/agents/targets/weather-signal/products/agent/scratch/` (the repro4 venv, SDK 0.2.183, CLI 2.1.326) and the session scratchpad `r5rev/` (`job.sh`, `pg.py`, `psenv.py`, `r503.py`, `exithang.py`). Darwin 27.2, Python 3.12.13 and system python3. Haiku calls: 0 (the CLI was pointed at a local `http.server` for the status probes, so nothing reached Anthropic; its OAuth header went to 127.0.0.1 and was not printed). Databricks token: not read. Databricks: not touched. One throwaway LaunchAgent, `local.scratch.r5cal.93652`, booted out and its plist deleted (`launchctl print` answers "Bad request"; no process of the label left). Only PIDs I started. No commits, nothing outbound. Must-fixes bind only after a separate skeptic reproduces them.

## Verdict

Round 4's three must-fixes are closed, by removing the supervisor. `StartCalendarInterval` holds one instance and the group kill reaches the real CLI. Round 5 adds two must-fixes: a cancelled deadline can leave a worker that never exits (and, with launchd's one-instance rule, stops every later hour), and the 502/503/504 fallback branch cannot fire on the real CLI inside the turn bound. Four should-fix items follow, one of them a plan claim my probe contradicts.

## Job 1: round-4 must-fixes

| Item | Status | Evidence |
|---|---|---|
| r4 must_fix 1, `killpg` EPERM | closed by removal | The worker signals nothing. The replacement is launchd's group kill: measured below on the plan's own trigger, and the real CLI shares the worker's group (`r5rev/pg.py`: CLI pid 94692 and its two `(claude)` helpers 95286/95287 all in pgid 94673, the worker's). The plan's own stand-in child was the weaker evidence. |
| r4 must_fix 2, unbounded `waitid`, late `NOTE_EXIT` | closed by removal | No `waitid`, kqueue or supervisor remains (`grep -n "waitid\|NOTE_EXIT" plan.md` finds them only in Alternatives and the item map). The deadline is one timer in the worker, the same code on both legs. See must_fix 1 for the case it does not reach. |
| r4 must_fix 3, rerun bar | closed | `python3 scratch/r5/bar5.py` reproduces the plan's table, and a separate calculation (`p0 + p1*p0`, `p0=(1-p)^252`, `p1=252p(1-p)^251`) gives 0.980, 0.929, 0.636, 0.096, 0.006 at p of 0.05%, 0.1%, 0.3%, 1%, 2%: same. At 1% the rule passes 0.096 against strict 0.079, so the rerun no longer retries a defect away. Rows run: 252 x (1 + p1) matches (301 at 0.1%). Rate-gate arithmetic recomputed: 25 of 27 with 2 of 3 per hour passes 0.83 at a 5% miss rate and 0.47 at 10%, as r4 had it. |

## Job 2: breaking round 5

### launchd under `StartCalendarInterval` (measured)

Plist `StartCalendarInterval = {}` (every minute, the densest calendar trigger), job `r5rev/job.sh`: logs pid, pgid and `XPC_SERVICE_NAME`, starts `sleep 400 &`, sleeps 100 s. Bootstrapped 19:44:54 UTC, booted out about 19:49.
- Starts at 19:45:03 and 19:47:03. Each run lasted 100 s (ends 19:46:43, 19:48:43). The :46 and :48 ticks fired inside a run and started nothing; no tick was queued for the moment the run ended (the next start was the next minute's tick, 20 s later). One instance at all times.
- `XPC_SERVICE_NAME` equalled the label in the job; the job was its own group leader (pgid = pid).
- The `sleep 400` child was gone after the run ended (checked at 19:47:00, 17 s after; pid 94518 absent).
- Not measured: the real `Minute: 40` hour boundary (the mechanism is the same entry type), a tick across system sleep, and a `kickstart -k`.
- Consequence the plan does not state: one instance per label also means a worker that never exits blocks every later hour (must_fix 1).

### `faulthandler` as the deadline

- A C call that ignores it: the watchdog thread needs no GIL and no signal; the plan measured `recv` and a GIL-held regex, and I found nothing contradicting it. It does not fire in a stopped or uninterruptible process, and writes its dump before `_exit`, so a hung dump file would hold the exit; both are unmeasured and unlikely on a local cache directory.
- The CLI child outliving it: closed above. The worker's `_exit(1)` ends the main process, launchd kills the group, and the real CLI and its helpers are in it.
- The case the plan does not cover is the clean exit. See must_fix 1.

## must_fix

### 1. A cancelled deadline plus a surviving non-daemon thread gives a worker that never exits, and launchd then starts no later hour (agent plan, "The run", Deadline and Synchronous calls; A4)
Claim: "A clean exit cancels the timer and deletes the empty file", and the MLflow upload "runs in a thread joined with a 20 s timeout". A thread joined with a timeout is still alive when the join gives up. Python waits for non-daemon threads (and for `ThreadPoolExecutor` workers) at interpreter exit, with the timer already cancelled, so nothing bounds that wait. The run row is written, the process stays, and launchd's one-instance rule (A1, measured) skips every following :40. The plan says every wait has a named bound; this one has none, and `test_deadline.py` and `test_tracing_optional.py` only test a stuck main thread and a hung upload before the row is written.
Command (measured on darwin, Python 3.12): `python3 scratch-r5rev/exithang.py thread dl.txt` and `... pool dl.txt` (script in the session scratchpad `r5rev/exithang.py`: `dump_traceback_later(3, exit=True, file=f)`, a thread or pool task sleeping 60 s, `cancel_dump_traceback_later()` as the last line). Both still running at 15 s (`timeout 15` rc 124). Control, same script with no cancel: exits at 4.16 s, `dl.txt` holds `Timeout (0:00:03)!` and the thread's stack.
Fix direction: leave the timer armed until the process is gone (`os._exit(rc)` after flushing the log and deleting the file is the last act), or make every worker thread `daemon=True` and say so; add a `test_deadline.py` leg with a non-daemon thread blocked after the run row, expecting exit by the deadline.

### 2. The 502/503/504 fallback cannot fire on the real CLI inside the 150 s turn bound (agent plan, "Route and fallback"; A2b; `test_fallback.py` leg c; crewkit "Gateway failure after the prompt")
Claim: a turn that ends with 502, 503 or 504 and no submitted date falls back to `plan`. The CLI retries server errors with backoff before it returns a result. Measured with the real bundled CLI 2.1.326 on a local server that answers every POST with the given status (`r5rev/r503.py <status> <timeout>`):

| Status | Requests seen | `ResultMessage` |
|---|---|---|
| 401 | 3 | `is_error` true, `api_error_status` 401 at 6.5 s |
| 404 | 2 | 404 at 1.4 s |
| 503 | 9 at 2.0, 2.6, 3.7, 5.9, 10.5, 20.2, 39.1, 76.6, 110.2 s | none by 121.9 s (my timeout) |

The gateway turn is bounded at 150 s, and the retry schedule was still going at 110 s. The turn-bound expiry that results is, in the plan's own list, "not gateway failure", so a gateway that dies after the preflight gives an all-`llm_incomplete` hour on route `gateway`, no fallback, and the soak counts no `direct_fallback` by code for 5xx. `test_fallback.py` leg c passes because the fake returns 503 at once. Whether the CLI would return a 503 result at some later point (about 190 s on this schedule if it caps at ten attempts) is not measured; it would still be past the 150 s bound.
Command: `repro4/.venv/bin/python r5rev/r503.py 503 120` (prints `TIMEOUT at 121.9` and the nine request times); `... 401 45` and `... 404 45` return their statuses.
Fix direction: either drop 502/503/504 from the list and say the preflight is the only 5xx guard, or add a bound the plan measures (a first-assistant-message deadline with zero submitted dates, shorter than the retry schedule), and make leg c's fake model the CLI's retry delay so it can go red.

## should_fix

1. **"`ps -E` did not show a same-user child's planted variable" is false on this Mac** (crewkit "What this does not do", "The token sits in the child's environment"; agent out.md; crewkit probe table row 7). `r5rev/psenv.py` connects the real CLI with `ANTHROPIC_CUSTOM_HEADERS="X-Canary: CANARY_TOKEN_93117"` in `options.env` and runs, against the child's pid: `ps -E -ww -p` shows the canary, `ps eww -p` shows it, `ps -ww -o command=` does not (argv clean). So the token is in no argv, no plist and no log the design writes, which is the stated contract, but any same-user process reads it from the child's environment for the child's life (the same user can read the keyring, so the exposure is not new). State it as measured, and drop the "did not show" sentence.
2. **No test puts a canary token through the whole worker.** `test_gateway_token` checks exceptions; `test_gateway_child_env` checks the parent's `os.environ`. Nothing asserts the token absent from `agent.log`, `runs.jsonl`, `deadline-*.txt`, `agent_runs.error` and the MLflow span. Add one process-layer test with a JWT-shaped canary that scans those files after a fallback hour and an `auth_refused` hour. MLflow's `patched_claude_sdk_init` on master records SDK messages, not `options` (read from `mlflow/anthropic/autolog.py` on master, not the pinned 3.18.0, not run), so the span is likely clean; the test would show it.
3. **Budget gaps, none past the 1260 s hard deadline.** (a) `gateway_turn_s()` is a fixed 150 s; only the fallback is clamped to what is left. The sum 900+15+10+20+30+150+75 = 1200 checks, and 17 calls x 8.4 s = 142.8 s fits 150, but a poll or Connect read that overruns its figure (Connect's own first result is 120 s, plan "Run") moves the turn's end to about 900+120+60+150+75 = 1305 s, so the deadline kills the worker mid-turn and no hold rows are written for that hour. Clamp the gateway turn as the fallback is: `min(150, 1200 - elapsed - 75)`, and add the leg to `test_budget.py`. (b) `fallback_turn_s` is computed before the fallback's own `connect` (bound 30 s) and does not subtract it: at an elapsed of 1005 s the plan's 120 s turn ends at 1005+30+120+49 = 1204 s in the worst case, and the "stays at 1200 s by construction" sentence is off by that margin. Subtract `connect_s`, or reword.
4. **401, 403 and 404 can be Anthropic's, not the gateway's** (plan "Route and fallback", "the statuses only the gateway produces"). The relayed route forwards Anthropic's own status; a lapsed subscription token returns 401 from upstream, and the direct fallback then hits the same 401. Expected from the relay description, not measured (the probe above only shows the CLI passes a status through). It costs a second connect and puts a non-gateway failure under a gateway code in the soak. 502/504 can also arrive after the upstream call was billed; the plan's "unknown buys no second call" does not hold for them. Fold both into the status-list fix of must_fix 2.

## Nits

- `--as-of` "writes only to `dev` or `--dry-run`" has no named mechanism in the plan (an allowlist on the catalog name, as for the eval table). Name it and test it.
- A1d: if the deadline file cannot be opened, no `started` line may exist yet, so "next run records `crashed`" has nothing to read; write the `started` line first or say the hour leaves no record.
- The gate's "relayed" read is a check, not a lock: the plan states the seconds-long window honestly. The recorded `llm_route` is `gateway` until the usage row is read an hour later; the stage 6 query covers it, and `LEFT JOIN` without a `WHERE u.event_time IS NOT NULL` returns every run, so the soak's "fails the soak" reads on the null rows.

## Checks that held

- Token never in argv: `ps -ww -o command=` on the CLI child (above); the plan's token fetch runs `databricks auth token` with a profile name only (measured by the plan, `tok.py`); both GETs build the header in the call.
- Billing gate order: the relayed read precedes any spawn in the plan's step 3g, and `Refused` is not a gateway failure.
- Route per row: `llm_route` is bound from the route taken, with a mutation named (`test_merge_params`); it depends on the foundation's change 12 landing.
- Budget sum and the eval arithmetic recompute as stated.

## Measured vs read

Measured on darwin, this session: `StartCalendarInterval` single instance, group kill, `XPC_SERVICE_NAME`; real CLI process group (zero prompts); `ps -E` and `ps eww` canary; the CLI's behaviour on local 401, 404, 503 servers; the non-daemon exit hang with the timer cancelled and its control; the eval table by two routes of calculation.
Read, not run: `faulthandler` behaviour on a hung dump file; MLflow autolog source on master; Linux behaviour of any of it (the process tests' linux leg); the crewkit `check` rule and every crewkit test; real gateway turns (none sent).
