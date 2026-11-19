# agent-hardening-r2, break review r1 (b6f68c6 vs main 4d850c3)

Verdict: 0 must-fix, 4 should-fix. Scratch copies: scratchpad/review-ah2 (detached b6f68c6) and review-ah2m (mutations, restored); .worktrees/agent-hardening-r2 untouched. The branch is rebased on main (merge-base equals main).

## Measured (darwin)
- Suite `uv run --extra agent pytest -q tests/unit tests/contract tests/spark tests/app tests/ui tests/process`: 1089 passed. Output: scratchpad/suite-r2.txt. The branch's suite.txt says 1073 passed; stale count, not a defect.
- Mutations on tests/unit/agent (script scratchpad/mut2.py, output mut2.txt), each caught: S1 facts compare always-differ, S1 horizon not excluded, S1 dup check off; S2 eval back to expected_fault; S4 :55 check off, 900 s check off, except removed, re-read dropped; S5 any-error expiry, no refusal test, row not recorded, CONSTRAINT token removed.
- S4 "late" check on the wall clock (`datetime.now`): unit tests pass, tests/process fail 3 (scratchpad/mut-wall.txt). The process leg is the control for that line, as the design says.
- Prompt: stale 30 h exclusive, anomaly > 12, index outside [-25, 38], fk > inputs_max, |ret_5d| > 0.25 all match `scorers.faults`. The new sentence and `_facts` agree. "Never reuse another date's text" (step 2) is stricter than the tool now is; no refusal conflicts.
- Input rows carry no date key (`INPUT_KEYS`, `join`), so `_facts_of` compares only facts. The 11-24/25 case (different action and score) still refuses. Equal facts apart from horizon may share text; the echo still checks horizon.
- A legitimate hour held by the re-read: the late-start check (`LATE_S`) runs first, a normal :40 start reaches :55 at about 900 s, so both limits agree. Only a guard that goes ok on the last read after about 900 s is now held; that is the specified behaviour.

## Should-fix
1. Mutation control for the `FileNotFoundError` fix is not real. Remove `tmp.touch()` from `_drop_inserted`: tests/unit, contract and app give 982 passed. No test reaches `mine == []`. In a real hour the `started` line for `h.run_id` is written first, so the branch is unreachable there; add a test (all rows moved aside, no line for the current run) or drop the claim.
2. A refusal outside the three tokens retries for ever and the log grows. Reproduction: scratchpad/probe3.py (run with `uv run --extra agent python` in review-ah2): a 30-day-old row refused with `[CAST_OVERFLOW]` or `[DATATYPE_MISMATCH.X]` stays, and each later hour's row joins it (runs.jsonl lines: bad, now0, now1, now2; refused file 0); with `[DELTA_VIOLATE_CONSTRAINT_WITH_VALUES]` the rows are moved aside. Outages are meant to stay, but nothing bounds a permanent refusal the token list misses. Cap by age (say 7 days) for any error, or add the other table-error classes.
3. The :55 check reads `started_at + budget.elapsed()`, and `Budget` is `time.monotonic`, which on macOS stops during sleep (`get_clock_info`: mach_absolute_time). `_next_wait` uses the wall clock. After a sleep across :55 inside the guard wait, the re-read still passes. Read from source, not run; effect is one read past :55, low.
4. UNRESOLVED_COLUMN and CONSTRAINT rows are moved aside for good after 24 h, but both can be cured by a schema deploy that lags a day (`insert_run` projects to the table's columns, so the column case is unlikely; a new `outcome` against an old CHECK is not). Nothing replays `runs-refused.jsonl`. Acceptable for a POC; say so in the design.

## Not found
Lost run row: the refused file is appended before `_drop_inserted`, so a crash between them duplicates rather than loses. Only a failing append (disk full) escapes `_reconcile` and crashes the hour; not reproduced. NaN inputs on two hold dates still compare unequal and still refuse shared text; same as before, not worse.
