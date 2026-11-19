# agent-hardening: design

Branch `agent-hardening`, base `ui` 4d31caa. One section per item of the wrap-up brief. Evidence is in
`agents/evidence/2026-11-19/agent-hardening/`: `fails-on-base.txt` (branch tests on base source, then
mutation controls on branch source), `suite.txt`, `gates.txt`.

## 1. A bind carried another date's facts

What the rows show (read-only SQL on `workspace.dev_signals`, warehouse 5614ef5d495acf76). At as_of
2026-11-19 11:30Z the 2026-11-24 row has `signal_action = buy`, `action = buy`, no downgrade, and a
rationale identical to the 2026-11-25 row's ("Signal is hold with reason horizon_unavailable at
horizon_days 6 ..."). The 10:30Z row for 11-24 also calls the signal hold. `fn_agent_inputs` at 10:30Z
and 11:30Z returns the right values for both dates (11-24 buy, horizon 5, score 0.581; 11-25 hold,
horizon 6), and `signals.signal` agrees. So the reads and the join were right.

Where the pairing lives. `tools.submit` keys each proposal by the `target_date` the model sent;
`proposal.fill` binds `proposals[d]` to `d`; `merge.bind` turns it into markers; the MERGE sources the
action from `signals.signal` for `(as_of, target_date)`. Nothing checked that the text and the downgrade
the model sent for `d` were about `d`. The model read 11-25, then submitted that text under 11-24, and
under that hour's 6 h prompt it should have downgraded 11-24 as `stale_inputs`.

Invariant: a submission is accepted for date `d` only when it describes `d`'s own inputs, and a bound
value is written only under the date it was made for.

- `submit_recommendation` now requires `signal_action` and `horizon_days`, echoed from `get_inputs`; a
  mismatch with `d`'s row is refused with "call get_inputs for d". The 11:30Z submission would have sent
  hold/6 for a buy/5 date.
- The downgrade is checked against `scorers.faults(row, as_of)`, the prompt's own thresholds: no
  downgrade on a breaching date is refused, and a downgrade naming a reason the row does not breach is
  refused. The refusal goes back to the model as a tool error; a date it never gets right falls to
  `fill` as `llm_incomplete` and is held.
- A rationale identical to one already accepted for another date is refused.
- `MergeParams` carries `target_date`; `fill` raises when a proposal's date differs from its key, and
  `bind` raises when the params' date differs from the date bound. Both hold by construction today; they
  turn any future regression into a crash rather than a wrong row.

Tests: `test_submit_tool.py::test_another_dates_facts_are_refused` replays the 11:30Z pair step by step
(wrong echo, then missing stale downgrade, then the duplicate text, then the date's own text accepted);
`test_facts_must_be_the_dates_own`; `test_proposal.py::test_a_proposal_for_another_date_is_never_bound`;
`test_merge_params.py::test_values_for_another_date_are_refused`. Mutation controls: `_facts` returning
`None` fails 5; removing either date check fails 1 each.

Not fixed: the rationale's prose is not parsed against the facts beyond the duplicate check. A model that
echoes 11-24's facts correctly but writes "the signal is hold" in its own words passes. The eval's
`cites_numbers` and `no_contradiction` scorers still measure that; they do not gate the hour. The prompt
text changed, so the next eval records a new `prompt_sha`.

## 2. Inputs re-read after the guard wait

`run_hour` reads `fn_agent_inputs` again once `await_guard` returns ok, and ends `signal_missing` if that
read is empty. A re-score of the same as_of during a wait of up to 15 min is explained from the new read.
Test: `test_guard_wait.py::test_inputs_are_read_again_once_the_guard_verifies` (fails on base: the
explained inputs are read 1).

## 3. The :55 no-read stop

`test_a_worker_started_at_50_stops_reading_at_55` drives `hour.datetime` from the same fake clock as the
budget, starts the worker at :50, and asserts six reads, the last at :55, before 900 s. The behaviour
existed on base, so this test passes there by design; the control is a mutation that pins `left` large,
which fails it. Removing the `left <= 0` clause outright makes the fake clock run backwards and hangs.

## 4. A guard read that raises

`await_guard` catches the read's exception and returns `unreadable (<Class>: <first line>)`; the hour ends
`guard_hold` with `error = "v_guard_hold: unreadable (...)"`, written to `agent_runs` the same hour. No new
outcome value, so the `outcome_valid` CHECK is unchanged. It holds at once rather than retrying, as an
open incident does. Test: `test_a_guard_read_that_raises_holds_the_hour` (fails on base: the exception
escapes `run_hour`).

## 5. The `guard_ok` shim

Removed from `Guarded` in `test_guard_wait.py`. The base record it served is in the agent-timing evidence.

## 6. `run_eval.py` and the UTC pin

`evals/agent/run_eval.py` opens Connect through `weather_signal.connect.session("weather-signal")`, so
`pin_utc` runs first. Test: `test_connect_utc.py::test_the_eval_opens_connect_through_the_utc_pin` loads
the script, runs `main` against a fake Connect that has no eval table (it refuses with rc 2 before any
write), and checks that a collected TIMESTAMP reads as UTC under a Denver process zone. Fails on base.

## 7. Log lines in UTC with `Z`

`worker.log_formatter()` formats `asctime` with `time.gmtime` as `YYYY-MM-DDTHH:MM:SS.mmmZ`;
`setup_logging` installs it on the stderr handler. Lines before and after `pin_utc` now read the same
zone. Test: `test_log_utc.py` formats a record under `TZ=America/Denver` (fails on base).

## 8. forecast-stale break r1 should-fix

- S1: `scorers.P_MIN_H = 19`; `test_scorers.py::test_p_hours_keeps_the_bound_sound` asserts
  `config.P_PROVISIONAL_H >= P_MIN_H` and runs the 48 h sweep at `P_MIN_H`. Guarded, not derived: deriving
  the bound would change it for today's P = 30. `--p-hours` on the command line is still unchecked; that
  flag is in `jobs.py`/`ingest`, outside this lane.
- S2: `products/agent/plan.md` line 400 now states 30 h with the refuted 6 h premise named, and line 943
  says 30 h.
- S3: `test_a_missed_daily_step_is_stale` renamed `test_scorer_flags_a_row_a_day_behind`, with a docstring
  saying it checks the scorer only.
- S4: the `scorers.py` comment says "while P >= P_MIN_H" and points at the test.

## 9. Remaining agent should-fix

| Source | Item | Status |
|---|---|---|
| agent-timing r1 | S1 re-read after verify | fixed (item 2) |
| agent-timing r1 | S2 test :55 | fixed (item 3) |
| agent-timing r1 | S3 raising guard read | fixed (item 4) |
| agent-timing r1 | S4 `guard_ok` shim | fixed (item 5) |
| agent-guard-tz r1 | S1 `run_eval` session | fixed (item 6) |
| agent-guard-tz r1 | S2 mixed zones in logs | fixed (item 7) |
| agent-guard-tz r1 | S3 test passes without `tzset` | fixed: `test_pin_utc_calls_tzset` records the call; mutation without `tzset` fails it |
| agent r3 | S1 brace check on line 1 only | fixed: `test_primary_ticker.py` asserts no `{` anywhere in the prompt |
| agent r2 | S1 rejected row retried for ever | fixed: `_reconcile` drops a refused row whose `started_at` is over 24 h old, with a warning, and its deadline file; `test_a_row_refused_for_a_day_is_dropped` |
| agent r1 | S3 all submitted but turn ended badly is `partial` | fixed: `classify` returns `ok` when every date was submitted; the turn's error stays in `error`; `test_every_date_submitted_is_ok_whatever_ended_the_turn` |
| agent r1 | S1 `recommendations_eval` created nowhere | not applicable here: still open, a DDL change for the bootstrap lane. `run_eval.py` checks `dev_gold.recommendations_eval` while the MERGE targets `signals`; the Lead should route both to that lane |
| agent r1 | S2 UI selects `detail` | not applicable: `src/weather_signal/ui/`, UI lane |
| agent r1 | S5 suite command names `--extra agent` | not applicable: README is outside this lane; the brief's suite command carries it |
| agent r1 | S6 deadline file deleted after the run row | not applicable: already closed. `reconcile` takes the first full line over a dump (`test_run_log.py::test_full_line_beats_a_late_dump`), so a kill in that window cannot record `deadline_killed` over a written row |

## Round 2: break r1 should-fix

Branch `agent-hardening-r2` from main 62a662d. Evidence: `agents/evidence/2026-11-19/agent-hardening-r2/`.

- S1, shared text on equal facts. The duplicate-rationale refusal now fires only when the earlier date's
  inputs differ from this date's, `horizon_days` aside (a date's place in the outlook, which shared hold
  text leaves unsaid; the echo still checks it). Two `horizon_unavailable` holds may share text; the
  2026-11-24/25 pair still cannot, since their action and score differ.
  `test_two_hold_dates_with_the_same_facts_may_share_text`.
- S2, eval scorer. `downgrade_matches_fault` takes every breached reason, and `run_eval.score_run` passes
  `scorers.faults(...)`, so a hold for any reason the tool accepts scores as a match.
  `test_any_breached_reason_scores_as_a_match` runs `score_run` on a stale and out-of-range row held as
  `out_of_range`.
- S3, prompt. Step 3 now says a non-hold date that breaches a threshold must be downgraded with one
  breached reason, as `_facts` enforces. `test_prompt_requires_a_breach_to_be_downgraded`. The prompt sha
  changes again.
- S4, the re-read. `hour.reread` reads once more only while elapsed <= 900 s and before :55, and catches a
  raise; either way the hour ends `guard_hold` with `error = "inputs re-read: ..."`. Tests: a raising
  re-read, and a verify landing past 900 s (started :35) and past :55 (started :50), each with one input
  read. The :55 test reads the worker's own clock (`started_at` plus the budget's elapsed time), not
  `datetime.now`: the first cut used the wall clock and held every `--seams` process hour (three
  process tests failed, measured), since those start at a fixed past time. `_next_wait` still uses the
  wall clock; under launchd the two agree. The window between this read and the MERGE stays open; the MERGE still takes its action from
  `signals.signal` at write time, so a re-score inside it pairs a fresh action with the earlier rationale.
  Not fixed here.
- S5, outages. A refused run row is moved aside after 24 h only when the error names a table refusal
  (`CONSTRAINT`, `CAST_INVALID_INPUT`, `UNRESOLVED_COLUMN`), and it goes to `runs-refused.jsonl` in the
  cache, not only to a warning. Any other error (Connect, a warehouse asleep) keeps the row retryable
  indefinitely with its deadline file. `_drop_inserted` now writes an empty log when no line is left,
  which the outage test found raising `FileNotFoundError` on main.

## Round 3: break r2 should-fix

Branch `agent-hardening-r3` from main 6083385. Evidence: `agents/evidence/2026-11-19/agent-hardening-r3/`.

- S1, the empty-log prune. `test_a_log_left_with_no_line_is_rewritten_empty` moves the only row aside
  with no line for the current run, so `_drop_inserted` reaches an empty list. In a real hour the
  `started` line is written first, so this path only matters to a caller like the test; the test passes
  on main because the fix is there, and removing `tmp.touch()` fails it.
- S2, every error class capped. A row a table refusal token names (`CONSTRAINT`, `CAST_INVALID_INPUT`,
  `UNRESOLVED_COLUMN`) leaves `runs.jsonl` after 24 h; any other error, `CAST_OVERFLOW`,
  `DATATYPE_MISMATCH` or an outage, after 7 days (`KEEP_ANY`). Each row moved aside goes to
  `runs-refused.jsonl` with its error. A laptop asleep for more than a week loses its run rows from
  `runs.jsonl` into that file, where S4 replays them.
- S3, one clock across sleep. `Hour.now()` is the wall clock plus `skew`, the `--seams` start time
  minus the wall clock at start (zero under launchd). `_next_wait` and `reread` both take :55 and the
  900 s line from it. `time.monotonic` stops while macOS sleeps; the wall clock does not. The turn
  budget and the faulthandler deadline still run on monotonic time, which is unchanged here.
  `test_a_mac_asleep_across_55_holds_the_reread` sleeps the fake wall clock 20 min while monotonic
  advances 60 s; main re-reads, the branch holds.
- S4, replay. `python -m weather_signal.agent replay-refused` reads `runs-refused.jsonl`, skips run ids
  the table already has, inserts the rest and rewrites the file with the rows still refused, exiting 1
  if any remain. It is run by hand after a schema deploy; nothing runs it hourly. Chosen over an hourly
  retry keyed on a schema change because that needs a schema fingerprint the agent does not keep.
