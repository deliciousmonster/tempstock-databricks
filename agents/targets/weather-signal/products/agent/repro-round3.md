# Reproduction, round 3: weather-signal agent and crewkit agent-sdk auth

Reproducer: fresh developer-reviewer, who did not write `review-design-r3.md`. Scratch: `scratch/repro3/` (`arith.py`, `sig.py`, `ac.py`). Model calls: none. Prompt-free `get_server_info` probes: 5, dummy key only. Nothing committed or sent; no process left running. Round number for `reviewRounds`: 3.

## must_fix 1: eval bar denominator. Reproduced.

Plan text, `plan.md` lines 362-363: "Twelve fixture hours ... three clean, three stale, three out of range, three inconsistent". Line 383: "Each fixture hour runs three times". Line 386-387: "`downgrade_matches_fault` on at least 34 of 36 faulted runs". Line 388: "34 passes give a Wilson 95% lower bound near 0.82".

`python3 scratch/repro3/arith.py` (computed): faulted runs 27, clean runs 9, total 36, rows 252. 34 of 27 cannot be met. Wilson lower bound: 34/36 0.819, 25/27 0.766, 27/27 0.875, 10/12 0.552. The stale counts also stand: line 549 "# 12 Haiku turns" (36 turns per line 384) and line 629 "five code scorers" (line 370 says four). The 36 total runs and 252 rows are right; only the faulted denominator is wrong. The rerun rule: grep for "rerun" or "retry" near the bar finds none (read, not run); the pass-probability figures were not recomputed.

## must_fix 2: `check()` cannot see `auth_conflict`. Reproduced.

Crewkit `plan.md` line 132: `def check(account: object, backend: Backend, cli_version: object) -> Verdict`. Line 171: step 7 calls `check(info.get("account"), backend, info.get("claude_code_version"))`. Line 183 and line 273 (`test_check_plan`) require refusing on a top-level `auth_conflict`. `Verdict` (lines 117-124) has no field for the `api` mode's "recorded in the verdict" (line 190).

`python3 scratch/repro3/sig.py` (a stub with the plan's signature and call): `auth_conflict` is not in the arguments, so the rule cannot be written without changing the signature. Read from the text, then confirmed on the stub.

Shape probe (`ac.py`, prompt-free, signed-in Mac, dummy key via `options.env`), measured on darwin: subscription, no key: `account` keys `{apiProvider, email, organization, subscriptionType}`, no `auth_conflict`. Key: `account` keys `{apiKeySource, apiProvider, tokenSource: "claude.ai"}` and top-level `auth_conflict` with keys `{api_key_source, token_source}`, 2 of 2. Fresh `HOME` with the key: `tokenSource: "none"`, no `auth_conflict`. In the routes where it appears, `apiKeySource` already refuses on the exact key set.

One caveat: the very first key probe returned the subscription shape (no key seen, no `auth_conflict`); two repeats did not. Cause not found; recorded as one unexplained cold-start result, and it does not touch the signature defect.

## Not run

Rerun probabilities in must_fix 1, all should_fix and simplify items, the MERGE and scorer logic, and launchd behaviour were not reproduced; the task covers must_fix 1 and 2 only.
