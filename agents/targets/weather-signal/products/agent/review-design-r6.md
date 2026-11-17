# Design review, round 6: weather-signal agent and crewkit agent-sdk auth

Reviewer: fresh developer-reviewer, scoped by the owner (decisions.md, last four lines) to confirm that r5 must_fix 1 and 2, r5's should-fix items and the owner's rules (`CREW_LLM_ROUTE`, the agent principal with fallback) are closed. No new lines of attack. Read: `plan.md` (agent, round 6) and the crewkit `plan.md` (round 6), `repro-round5.md`, `review-design-r5.md`. Own check script in the session scratchpad `r6rev/exit6.py`. Darwin, Python 3 system. Claude calls: 0. Databricks: not touched. No commits, nothing outbound.

## Verdict

Must-fix: none. Both r5 must-fixes are closed in the plan, and each named test goes red on its case. Three nits, none a stated item left open.

## r5 must_fix 1: closed (agent plan, lines 83, 141, 436-479, A4 at 771, A13 at 780)

Plan: the deadline is never cancelled; `main` ends `logging.shutdown()`, `runs.jsonl` synced, deadline file deleted, `os._exit(rc)` (lines 465-472). An escaping exception takes the same four steps with rc 1 (line 475).

My check (`python3 r6rev/exit6.py <mode> <thread|pool> <run|block>`; `faulthandler.dump_traceback_later(4, exit=True)` armed, a 60 s non-daemon thread or a 60 s pool task, a log line, then the exit sequence). Measured:

| Exit sequence | Blocker | Result |
|---|---|---|
| round 6 (`os._exit(0)` after flush, file unlinked, timer armed) | thread | rc 0 at 0.51 s |
| round 6 | pool task | rc 0 at 0.50 s |
| round 5 (cancel, fall off the end) | thread | still running at 20 s (rc 124), dump file left empty |
| round 5 | pool task | still running at 20 s (rc 124) |
| round 6 with the main thread then stuck after arming | thread, pool | rc 1 at 4.2 s, dump 586 and 912 bytes: the deadline still bounds a hang |

Would the named test go red: `test_deadline.py` leg (c) (line 951) runs the worker with a non-daemon thread and a pool task that block forever, deadline at 30 s, and asserts rc 0 within 5 s of the run line, the row full, the file gone, the test's own bound 10 s. The plan's mutation list names the cancel (hangs past 10 s, my rc 124 row) and `sys.exit(rc)` with the timer armed (rc 1 at 30 s, non-empty dump, past the 5 s bound). Both go red on my measurements. Leg (d) arms after the `started` line (closes r5 nit, line 455). The plan's claim of "no atexit, no thread join" holds as `os._exit` semantics; what it skips (SDK reaper, Connect session release) is argued at lines 470-473 and the child is already closed by crewkit's context.

## r5 must_fix 2: closed (agent plan lines 94-97, 272-283, 496-533, 535-570; crewkit plan 395-400, 699-701)

Fallback: `except DatabricksGatewayUnavailable` only (line 278), which crewkit raises only from the three pre-checks before a child starts (crewkit 395-400). `Refused`, plain `Unavailable`, a `ResultMessage` status and a bound expiry keep the route's outcome (lines 507-519). Round 5's status list is gone from both plans (line 1155, crewkit 699).

Budget `min(cap, 1200 - E - pre - 75)`, `None` under 30 s. Recomputed (`pre` 60 gateway, 30 direct):

| Case | E | Turn | End |
|---|---|---|---|
| r5's 1305 s (Connect read 120 s) | 1020 | 45 | 1020+60+45+75 = 1200 (r5: 1305) |
| r5's 1204 s (pre-check failure) | 1005 | 90 | 1005+30+90+75 = 1200 (r5: 1204) |
| gateway 503 on every prompt | 900 | 150, bound fires inside the CLI's roughly 180 s retry schedule, no fallback | 900+60+150+75 = 1185 |
| E 1035 and 1036, gateway | | 30 and `None` | 1200 and no connect |

A sweep of E from 0 to 1260 in 1 s steps, both sizings, finds no end past 1200 s. The plan's table matches (lines 561-564).

A gateway that answers 503 for the whole turn: the CLI is still retrying at 150 s (repro r5: returns at 178.9 s), the bound fires, `interrupt()` and `disconnect()` took 0.56 s in the plan's n=1 probe, rows bind `llm_incomplete` or `llm_unavailable`, route `databricks-gateway`, no second spawn (A7, line 774).

Would the named tests go red:
- `test_route.py` (945): 502, 503, 504 with zero submitted dates must be false; the mutation "503 with nothing submitted goes direct" flips that row. Each `DatabricksGatewayUnavailable` code true, plain `Unavailable` false, so the subclass test needs the order the table fixes.
- `test_fallback.py` (953): leg (c) 503 with no submission expects no second spawn (red on round 5's list, which spawns twice); leg (d) plays the CLI's retry schedule with `turn_s=4`, the result only after the bound (red on a fallback after expiry, and it is the leg r5 said leg c could not be); leg (f) clock at 1100 s expects no direct spawn.
- `test_budget.py` (946): rows E 1020 gives 45, E 1005 direct gives 90 and an end of 1200, E 900 gives 150, E 1036 gives `None`, plus the 30 s boundary. The fixed-150 mutation goes red at E 1020 (150 against 45), the omitted-`pre` mutation at E 1005 (120 against 90), the dropped floor at E 1036. The 1 s sweep property is satisfied by the formula by construction, so the rows carry the proof, not the sweep.

## r5 should_fix: closed

| Item | Where | Test |
|---|---|---|
| sf1 `ps -E` claim | line 1156; sentence corrected in "does not do" and crewkit | none, a claim corrected |
| sf2 canary through the worker | line 1157 and `test_token_scan.py` (956), four hours, positive control | the control is the red leg |
| sf3 (a) 1305 s, (b) 1204 s | "Budget" above | `test_budget.py` |
| sf4 401 to 404 are not a gateway verdict | line 1159, lines 519-522, status list dropped | `test_route.py` |
| nits: `--as-of` write mechanism, `started` first, LEFT JOIN null read | `started` line closed (A1d, leg d); I did not re-read the other two against the plan, they were nits | |

## The owner's rules: closed

- Route: crewkit plan lines 58-72, 216-217, 270-284: `CREW_LLM_BACKEND` stays `auto|api|plan`, `llm.BACKENDS` unchanged; `CREW_LLM_ROUTE=direct|databricks-gateway`, unset means `direct`, `databricks-gateway` under `auto` is `Refused("route_needs_backend")`, `api` on it is `route_not_built:api`, and round 5's `gateway` value is refused. The agent plist pins `CREW_LLM_BACKEND=plan` and `CREW_LLM_ROUTE=databricks-gateway` (line 581). Red on: `test_resolve_route` (let `auto` take the gateway, add a value to `llm.BACKENDS`, accept `api`) and `test_launchd_plist.py` (backend or route changed, the service pointed at `claude_subscription`). `llm_route` is bound from the route taken, not the variable (`test_merge_params`, 937).
- Principal: plan lines 305-335 and change 14. Reads `gold`, `MODIFY` on `gold.recommendations` and `gold.agent_runs` only; the gateway token stays the owner's (the relayed sign-in). Stage 5 tries once and records each step; on any failure or unknown, the runner's profile if it works, else the owner's, the plist's `WEATHER_SIGNAL_PROFILE` carries the choice, `test_launchd_plist` pins it, the README names the gap (lines 329-336, 1060). `test_agent_identity.py` (963) goes red when `MODIFY` is granted on `gold.signal` (the INSERT must fail) or Connect runs on the owner's profile (`current_user()` assertion). It is macos-local and skips under the fallback identity by design; the fallback is then covered by the plist pin and the README line, not by a permission test.

## Nits (not must-fix, none a stated item)

1. A7 (line 774) and line 515 say `api_error_status` is recorded on every held hour. On a bound expiry inside the CLI's backoff the CLI has returned no status, so the field is null; say so, as `test_route.py` "the recorded `api_error_status` per case" will need a null row there.
2. Order inside the exit sequence: a deadline that fires between the `runs.jsonl` sync and the file's deletion leaves a non-empty `deadline-<id>.txt` for a completed hour, and the next run would record `deadline_killed` over a written row. Read from the plan, not run; the window is the fsync and `unlink`. Delete the file before `logging.shutdown()` or let reconciliation skip a run id that has a row.
3. The 1 s sweep in `test_budget.py` is a tautology of the formula; keep it for the `None` boundary, and state that the rows are the proof.

## Measured vs read

Measured on darwin this session: `r6rev/exit6.py`, six runs (both exit sequences, both blockers, and the stuck-main case); the budget recomputation and sweep (plain Python). Read, not run: every test row, the crewkit plan, the identity section, `test_agent_identity`, the CLI retry timing (taken from repro r5). Not re-measured: launchd, real gateway turns, Free Edition's principal grants.
