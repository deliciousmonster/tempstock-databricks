---
slug: foundation
target: weather-signal
task: design_review
round: 6
reviewer: developer-reviewer (fresh)
reviewed: 2026-11-17
plan: products/foundation/plan.md (round 6, 1251 lines, 48 test rows)
scope: owner's "Round 6, then build": R5-1, R5-2 and the six r5 should_fix only
verdict: build; no must-fix
must_fix: 0
---

# Design review, round 6: weather-signal foundation

Scope held to the stated items. No network, no Databricks, no commits, nothing outbound, no second-opinion run.
Measured: `python3 -I scratch/design6/ledger6.py` reruns to output identical to `ledger6.out` (diff empty), and
`python3 -I scratch/review6/check6.py` (my own, 33 lines, independent logic, output in `check6.out`). Read, not run:
the guard text and the test rows for the six should_fix; the plan's `RESTORE` after `VACUUM` and `UNDROP` claims are
labelled unmeasured in the plan itself.

## must_fix

None. Both R5 items are closed in the text, and no fix breaks its own contract.

## R5-1 and R5-2

| Item | Plan line | Result |
|---|---|---|
| R5-1 | `plan.md:543-552` "Spacing is from the previous day's recorded `sent_at`"; F5 `:915`; row `:1235` | Closed. Mine, 60 days at a fixed `:05` start with 0 to 60 s jitter: old rule 30 of 60 calls; new rule 60 of 60, every gap at least 24 h. `ledger6.py`: 365 of 365 at 0 to 120 s, max wait 125 s, never more than 24 in a 24 h window; seven days at `:05:30 ± 30 s` give 7 (old: 1 or 4). Failure legs hold: missing result file anchors on claim + 5 min; a 7 min late run gives one `not_sent` day then a day with no wait. |
| R5-2 | `plan.md:500-512` "Owed tickers"; table `:405-406`; row `:1236` | Closed. Mine, lag 0, 1 and 2.5 h: winter 22/1/1, summer (close 20:00) 22/1/1, summer half (17:00) 22/1/1, winter half (18:00) 22/1/1. `ledger6.py` old rule: 21/2/1, 20/2/2, 20/2/2, so the case goes red under the close-based rule. Saturday 24/0/0 as stated. |

Would the test go red: `test_av_ledger` (`plan.md:1048`) names the seven-day `:05:30 ± 30 s` case and the summer, winter,
summer half and winter half days with the old counts, and lists the mutations "space from the claim (24 h 5 min)",
"owed from the close" and "base slot always calls its ticker". Each old rule gave a different count in both scripts
above, so the stated cases distinguish them. The test itself does not exist yet (no code); that it goes red is shown
for the rule, expected, not measured, for the test.

## The six r5 should_fix

| Item | Plan line | Test that goes red |
|---|---|---|
| S1 act matching | `:130-165` step 3 and "The guard's own acts": appends and maintenance set aside, rest equal by name, `operationParameters`, `userName` | `test_table_guard` `:1072`: a `MERGE` inside an act's range still matches; same `ADD CONSTRAINT` with other text or user does not; mutations "match acts by name only", "require the act's range to hold nothing else" |
| S2 unknown sets no hold | step 4 and "What holds writes meanwhile": `pre_`/`post_verified_as_of`; not-found is `replaced` (step 1) | `test_table_guard` (unknown read leaves both fields, writer refuses; mutation "set `verified_as_of` on an unknown"); `test_tamper_detection` case A with `check` unreadable |
| S3 one flag | "What holds writes meanwhile": hold read from every row of `ops.guard_state` | `test_check_report` `:1074`: tampered `gold.signal`, clean `gold.recommendations` holds the agent; mutation "read the writer's own table's row only" |
| S4 repair reach | "Repair's reach": 30-day retention set by `setup`, held by step 2, window stated, `--rebuild` fallback | `test_setup_ddl` (omit retention), `test_table_guard` (shortened to 1 day; mutation "skip the retention check"), `test_guard_repair` (`RESTORE` failing leads to rebuild; mutation "rebuild from current rows alone") |
| S5 `replaced` repair | repair for `replaced`, `ack --adopt-id` | `test_guard_repair` (valid row moves to the original; `--adopt-id` refuses while step 2 fails; mutation "leave the replacement's rows behind") |
| S6 `UNSET` | step 3 lists it as act-only; properties judged from `operationParameters` | `test_table_guard` (recorded `{'properties': '["delta.appendOnly"]'}` fails outside an act; mutations "leave `UNSET TBLPROPERTIES` off both lists", "pass every unknown operation") |

Each test row names a case that fails under the rule it defends, read from the text; none runs, because no code
exists.

## Not blocking

- The plan's S4 rebuild and the retention window are designed, not measured, and the plan says so.
- `test_features_parity` quotes SPY landing at 02:05 for a summer half day at 7.5 h lag; `ledger6.py` gives the same.
