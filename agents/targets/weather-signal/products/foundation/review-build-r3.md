---
slug: foundation
target: weather-signal
task: break_change
round: 3
read_against: f62c67f (branch foundation-r2; 8265e9e..f62c67f = 47c3330 tests, f62c67f fix)
written: 2026-11-17
---

# Break review, build round 3

Scratch clone `<scratch>/ws` at f62c67f (`git clone -b foundation-r2`, `uv sync`); `<scratch>/base` is 8265e9e `src/` and `pipelines/` with the f62c67f `tests/`;
`<scratch>/mut` is a third clone for mutations. Probes are in `scratch/review-build-r3/` beside this file; run each from the clone root as
`PYTHONPATH=. .venv/bin/python <path>/cN.py` (`c5.py` takes `old_history.py` as its argument; Spark probes need `PYSPARK_PYTHON=$PWD/.venv/bin/python`).
Fakes only. Every ledger and state path in a probe is a temp file; `~/.local/state/weather-signal/` was neither read nor written, no network call was made
(`c4.py` replaces the transport with one that fails the probe if called), no Databricks object was touched.

## What ran

- Clean install, `uv run pytest tests/unit tests/contract tests/spark`: 285 passed (measured, darwin). `tests/integration` not run (writes `dev_*`).
- Fails-on-base: 8265e9e `src/` with f62c67f `tests/`, `PYTHONPATH=<base>/src` (checked: `weather_signal.__file__` resolves into base). 24 unit tests fail
  (13 `test_backfill_send`, 5 `test_history_command`, 6 `test_validate_backfill_chunk`); the Engineer's log says 23. On Spark, `test_era5_backfill_known_at_does_not_follow_the_session_zone`
  fails on its own assertion (`663346800 == 663379200`, nine hours early under Asia/Tokyo); the other Spark failures on that tree are the helper signature, as in round 2, and prove nothing.
- Mutations: 23 one-line edits to the new code against the tests that name them (`mut.py`): 20 killed (one by a hang on a blocking `flock`, killed at the 60 s timeout), 3 survived: see S-5.
- Not run: `developer gates fails-on-base` and `test-layers`, second opinion, operator-experience lens, release gates. The one-sentence reasons: this task is the break lens, and no key file was checked.

## r2 closure

| r2 | Closed by | Fails on 8265e9e | Verdict |
|---|---|---|---|
| M-1 retries in one ledger entry | `test_every_server_call_is_in_the_ledger_before_it_goes`, `test_a_failed_chunk_does_not_hold_the_next_one_back` | yes | closed. `c1.py` line 1: a 503 makes `1` server call and two ledger rows (391.07, then a cost-0 `failed` outcome). Mutation "ONE_SHOT dropped" killed. |
| M-2 invalid chunk blocks `--limit` | `test_an_invalid_chunk_is_recorded_and_sent_after_the_fresh_ones`, 6 malformed-body params, `test_era5_body_missing_a_variable...` | yes | closed. `c1.py` line 2: `['1991-01-01','1992-01-01','1993-01-01','1991-01-01','1991-01-01']` for A invalid, B and C fresh. The Engineer keeps invalid sends inside `--limit`; that is the safer reading. |
| M-3 validators vs the chunk | `test_validate_backfill_chunk.py` x6 | yes | closed for the cases named (length, `time[0]`/`time[-1]`, lead null everywhere); residue in S-5, and chunks already landed are not rechecked (S-4). |
| M-4 two runs at once | `test_a_second_sender_is_refused...`, `test_a_busy_sender_exits_temporary_failure...`, `test_a_second_history_pass_is_refused...` | yes | closed, new build against new build. `c4.py`, a real second process holding the lock: line 1 `Busy`; line 3 `backfill exit 75`, `history exit 75`, one `not sent:` line each. Mutations "blocking flock", "lock not taken in send/history", "exit 75 to 1" killed. |
| S-1 state per target | `test_state_is_kept_per_target` | yes | half closed. A dev pass no longer hides a prod pass (`c5.py` 5: prod made 2 calls). A landed ticker is still never checked against the volume (`c5.py` 4: volume emptied, same target, `calls: []`). |
| S-2 save per ticker | `test_a_ticker_that_landed_keeps_its_state_when_a_later_one_raises` | yes | closed; mutation killed. |
| S-5 tail key changes daily | `test_the_tail_chunks_keep_their_keys_for_a_week` | yes | closed, with a side effect: S-2 below. |
| S-6 session zone | spark zone test | yes (measured above) | closed for `era5_known`. `c3`-style run of `b7.py` under UTC, America/Los_Angeles, Asia/Tokyo and Pacific/Kiritimati: 1991-01-09T00:00Z each. Same class remains elsewhere (S-6). |
| S-8 exit code, jitter | `test_exit_code_is_red_until_every_ticker_lands`, `test_the_backoff_carries_up_to_ten_percent_jitter` | exit code yes; the jitter test passes on base (it pins existing behaviour) | closed; the jitter mutation is now killed. |

## Must-fix

None reproduced. No state found where an unknown or an unconfirmed absence authorizes a destructive act: an unreadable body, a failed fetch, an unknown PUT and a crash between the ledger line and
its outcome each leave the chunk unlanded and resent later (`c1.py` lines 1, 3, 4), and a killed lock holder leaves nothing stale (`c4.py` line 2).

## Should-fix

- S-1. The migration drops a live backoff. A pre-change `history.json` is kept under `untargeted` and never read, so a ticker that was throttled with a 6 h step and a `next_at` five hours away is called at once and restarts at 10 min.
  `c5.py` line 1: `yahoo calls after migration: ['SPY', 'XLK']` with XLK not due for 5 h. The Engineer's "3 Yahoo calls once" understates it: each throttled ticker climbs the 10 min ladder again.
  Adopt the `untargeted` entries that are not `landed` into the first target that runs (a delay can only hold a call back); keep not honouring `landed`, since the old file never knew its volume.
  The owner can also wrap the file by hand before the first pass, for the target's `Names(...).raw` path.
- S-2. The weekly tail grid opens a hole in Previous Runs history. The chain's Previous Runs end is `today - 2`; the grid now drops up to six more days, and the steady job's `past_days=1` covers only valid times from yesterday.
  `c3.py`: on 2026-11-18 the last chunk ends 2026-11-10, so valid days 11-16 November sit in nobody's span; they stay missing until another `backfill --send` extends the tail (the next weekly key). The README's "the steady jobs cover the days after it" holds only if the
  steady job has already been running for those days. Previous Runs costs 50 weighted at 14 days and at 9, so a daily tail key costs 50, not 400: keep the grid for ERA5 (347) and cut Previous Runs at `today - 2` as before.
  ERA5 keeps a smaller version of the same exposure: the tail now ends as early as `today - 14` against the steady job's 14-day window, a margin of one day where round 2 had seven.
- S-3. A chunk that is invalid every time is resent on every pass with no cap. `c1.py` line 2b: with only the invalid chunk left, three `--limit 1` passes make three calls at 391 weighted each. It is paced by the ceilings, so it is a budget drain
  and not a breach; a cap of a few attempts per slot, after which the chunk waits for the operator, would stop a systematic rejection from spending the day ceiling.
- S-4. Chunks already landed are never rechecked. The new validators run at landing only; the owner's chain has landed chunks under the round-2 checks, which accept the bodies M-3 listed. A read-only
  `backfill --verify` that reads each landed envelope through `Files.read` and runs `bf.check` would say whether any exist. Read from `send`/`exists`, not run.
- S-5. The validators still pass a body whose `time` holds the right first and last value and length but a swapped or duplicated middle (`c2.py`: two swapped dates, a duplicated date, a swapped hour pair), and a column of strings or 1e308. Compare `time` with the generated span.
  Mutation survivors agree: dropping the hours-count check in `previous_runs_backfill` passes all 28 tests, and reversing the retry order (oldest first to newest first) passes all 28; neither has a test.
- S-6. Same class as the fixed one, in code the round-2 review did not name: `transform.py:96` (`F.to_timestamp("t")` on Open-Meteo's zone-less hourly strings) and `transform.py:213` (`date.cast("timestamp") + 5 days` in `era5_bound_ok`) both read the session zone.
  Latent on serverless UTC, as before; read from the source, not run. `era5_bound_ok` errs toward accepting an early `known_at` under a zone east of UTC.
- S-7. Version seams. The lock binds new build against new build only; a still-running 8265e9e process takes none. An 8265e9e reader of the new `history.json` raises
  `TypeError: TickerState.__init__() got an unexpected keyword argument 'untargeted'` (`c5.py` line 3), so a rollback needs the file restored.
- S-8. Carried from round 2 and untouched, as the Engineer says: S-3 (summary stale within an hour), S-4 (a truncated `history.json`), S-7 (`RepairRefused` under a traceback), S-9 (`c1.py` line 5: a torn ledger line raises `JSONDecodeError` from every send).
  A torn line also gets the next append glued to it, which turns one bad line into two lost entries; not run.

## The Engineer's open items

- Steady jobs retry inside one envelope: accept. A steady call weighs 50, three attempts 150, hourly, from Databricks addresses and not the Mac's, against ceilings of 400, 4000 and 7000. The retry is what keeps the live signal fresh through a 5xx.
  Not measured: whether Open-Meteo bills a 5xx. The design note already says it.
- About 400 weighted resend after the fast-forward: accept. Under 6 % of the day ceiling, one landing each, and silver takes the earliest `known_at` per day (the plan's `era5_first_seen` rule, tested). If the owner's chain has not reached the tail yet, no resend happens at all.
- Three Yahoo calls after the fast-forward: not accept as written; S-1.

## Review checks applied

No `UPSTREAM-PRACTICE.md` for this target; the plan's failure semantics and I1/I2 served. F2/F5 (unknown never counts as landed) holds on the send and Yahoo paths. The F8 ledger rule (every call in the file before it goes) now holds on retries (one attempt)
and on concurrent new-build runs; a crash between the ledger line and its outcome leaves a counted call with no outcome, which is the safe direction. I1 for backfilled ERA5 holds under any session zone (measured on local Spark); the Previous Runs `known_at` is unchanged.
Operator lens not run; one measured README claim: "exit 75 with one line while another run holds it" holds for both commands (`c4.py` line 3).
