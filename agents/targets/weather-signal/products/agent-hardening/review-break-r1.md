# agent-hardening, break review r1 (892dea8 vs main)

Verdict: 0 must-fix, 5 should-fix. Scratch copy: scratchpad/review-ah (detached 892dea8); .worktrees/agent-hardening untouched.

## Measured
- Suite (`uv run --extra agent pytest -q tests/unit tests/contract tests/spark tests/app tests/ui tests/process`): 1066 passed, darwin. Output: scratchpad/suite.txt.
- Real data, read-only (profile weather-signal, dev_ names): `fn_agent_inputs` + `fn_forecast_index` for every as_of in dev_signals.signal (12 as_ofs, 84 date rows) run through `scorers.faults`: 0 rows breach any threshold (60 non-hold, 24 hold). The new refusals (downgrade required on breach, reason must be breached) would have refused no submission on today's data. Script: scratchpad/probe.py.
- Mutation controls are real. Each mutation applied to branch source, `pytest tests/unit/agent` run, source restored (scratchpad/mut.py): `_facts` off 5 failed; dup-rationale check off 1; downgrade-reason check off 1; no-downgrade-on-breach off 1; P_MIN_H=5 1; log converter local 1; classify reverted 2; re-read removed 1; row expiry removed 1; guard exception unguarded 1.
- Fixture eval agrees with the prompt: thresholds in `scorers` (30 h exclusive, anomaly > 12, index outside [-25, 38], fk > inputs_max, |ret_5d| > 0.25) match prompt.md; fixture hours breach only one fault each, hold row i=6 never breaches.
- Retry budget: refusals do not touch `denials`; MAX_TURNS is 40 against about 15 calls for 7 dates, so a refused submission can be retried about 25 times. No loop found. Guard-crash path: returns `guard_hold` at once, no retry. Deadline: no change.
- launchd: no diff to launchd.py; the plist's StandardErrorPath is unchanged and nothing in src parses the log line format.

## Should-fix
1. Identical rationale across two legit hold dates is refused. Reproduction (scratchpad/probe2.py): two hold dates (horizon 6 and 7), same text with no number in it; the second `submit` returns "that rationale was already given for another date". Costs the model a turn; at worst a date falls to llm_incomplete. Scope the duplicate check to non-hold dates or to text that cites no number, or have the refusal name the date to include.
2. Tool accepts any breached reason; the eval scores the first. A date with anomaly 13.0 and a 30.5 h forecast: `faults` = (stale_inputs, out_of_range); `submit` accepts reason out_of_range; `expected_fault` expects stale_inputs, so `downgrade_matches_fault` fails a correct run. Fixtures never overlap faults, so the eval does not show it. Make the scorer accept any member of `faults`.
3. prompt.md says downgrade "only for" a reason; it never says a breach must be downgraded, while `_facts` now refuses a non-downgrade on a breach. The refusal text tells the model what to do, so it recovers, but the prompt and the gate disagree. Add one sentence to step 3.
4. The re-read in `run_hour` (`store.inputs` after `await_guard`) is not wrapped. A raise there ends `crashed` (via `_guarded`), not `guard_hold`/`signal_missing`; the guard read next to it is wrapped. It also ignores the 900 s no-new-read rule (one read, not a loop). The score job can still re-score between that read and the MERGE; the re-read narrows the window, it does not close it.
5. `_expired` drops any refused run row older than 24 h, including rows refused only because Connect or the table was unreachable (a laptop asleep over a weekend). The run row and its deadline file are lost with a warning only. Acceptable for a POC; note it in the design.
