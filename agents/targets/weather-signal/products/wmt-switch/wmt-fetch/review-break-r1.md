# wmt-fetch: break_change, round 1

Branch `wmt-fetch` at `a3f37b3`, off `ui` `9f88ad9`. Read and run on a detached scratch worktree at
`a3f37b3` (`.../scratchpad/rv-fetch-r1`), using the Engineer's Connect venv read-only with
`sys.path`/`PYTHONPATH` pointed at the scratch `src`. No vendor was called: sends used a fake
transport and an in-memory store; the dev volume was listed with `databricks fs ls` (read-only,
profile `weather-signal`). PID 55737 was alive throughout and was not touched.

Reproducers are in `wmt-fetch/repro-r1/`; each runs from the scratch worktree root as
`<connect venv>/bin/python <path>` (`repro_send.py` takes the volume listing as its argument).

## Must-fix

### M1. `validate.history` accepts a null-close session and a bar on a non-session day

`src/weather_signal/ingest/validate.py:190-203@a3f37b3` (`history`) counts a session as present when
its timestamp is, and `:213` (`_no_split`) drops null closes before comparing. Nothing checks that a
dated bar has a close, or that a dated bar is a session.

```
cd <scratch worktree at a3f37b3>
<venv>/bin/python ~/Developer/tempstock/databricks/agents/targets/weather-signal/products/wmt-switch/wmt-fetch/repro-r1/repro_validate.py
```

Measured output (synthetic WMT body, every session 1991-01-02 to the latest closed):

```
control full:                      Verdict(ok=True)
1 null close on 1998-11-30      -> Verdict(ok=True)
2 all closes null                -> Verdict(ok=True)
3 Saturday bar (1995-07-01)      -> Verdict(ok=True)
```

Consequence, read from the source and not run: a landing is final (`history.step` never refetches a
`landed` ticker whose file is on the volume, `history.py:70-72`). Case 1 and 2: the pipeline's
`close_positive` expectation drops the bar (`pipelines/weather_signal.py:192`), so a missing session
reaches silver silently, the opposite of `docs/design.md:43-46@a3f37b3` ("every session ... a bad
body is refused at landing"). Case 3: `transform._per_source` left-joins `sessions`, so `close_utc`
is null and `in_calendar` is `expect_or_fail` (`pipelines/weather_signal.py:212`), which fails every
dev pipeline update until the file is deleted. Whether Yahoo emits either shape for 1991-2012 was
not measured (no sends).

Ask: a session whose close is null counts as missing; a timestamp date that is not in `cal` is
invalid. A test for each, and one for the all-null body.

### M2. The per-ticker start is not defended where it matters: two mutants survive, and a wrong-start body is accepted

`src/weather_signal/ingest/history.py:167@a3f37b3` (`src.fetch(ticker, start, end)`) and `:170`
(`validate.history(..., start)`). `tests/unit/test_history_command.py:37-39@a3f37b3` (`full`) builds
one body from `HISTORY_START` (1991) for every ticker, so SPY, whose start is 1993-01-29, is
validated and landed from a body that begins two years early, and no test sees the request's own
start.

```
cd ~/Developer/tempstock/databricks/agents/targets/weather-signal/products/wmt-switch/wmt-fetch/repro-r1
./mut.sh src/weather_signal/ingest/history.py 'src.fetch(ticker, start, end)' 'src.fetch(ticker, HISTORY_START, end)' m3
./mut.sh src/weather_signal/ingest/history.py 'v = validate.history(resp.body, resp.fetched_at, cal, start)' 'v = validate.history(resp.body, resp.fetched_at, cal, HISTORY_START)' m1
```

(`mut.sh` copies the scratch tree to `scratchpad/mut` and runs the six backfill/history/validate/
session test files; set its `cd` paths to a live scratch tree to rerun.) Measured: both mutants give
`59 passed`. The other six mutants tried fail a test: params/key on `HISTORY_START` (1 failed), XLP
date +1 day (1 failed), start check removed (2 failed), guard 0.5 (1 failed), recent start +1 day
(3 failed). With m3 the request goes out from 1991 while the envelope, slot and landing key say
1993. With m1, a real SPY body from 1993-01-29 would be refused forever as "after the first session
1991-01-02", three Yahoo calls a day until held. Separately, `validate.history` only refuses a body
that starts late (`validate.py:198`); repro case 4 in `repro_validate.py` shows a SPY body from
1993-01-04 accepted against start 1993-01-29.

Ask: per-ticker fixture bodies that begin at `start_for(t)`, an assertion on the transport's
`period1` for the call, and a refusal (or an explicit decision to allow it) for a body starting
before the first session.

## Should-fix

### S1. The volume is the only guard against a re-cut; `--plan` and `--limit 0` show nothing of it

`backfill.py:259-265@a3f37b3` (`exists`) consults the volume only. Against the real dev raw volume
(31 ERA5 files listed, all under `open-meteo-era5`) with today 2026-11-18, `repro_send.py` measured:

```
limit 0, volume holds the 31 landed -> Report(landed=0, present=0, ...) | calls 0
send,    volume holds the 31 landed -> Report(present=31, failed=36)    | calls 36
send,    volume empty                -> Report(failed=67)                | calls 67
```

So nothing already on dev is re-cut (the 31 computed landing paths match the 31 listed files, 0
orphans), and `--limit 0` reports `present=0` because the driver breaks before `exists` runs;
`--plan` (`cli.py:58-63`) never reads the volume. A recreated dev raw (the retire step) followed by
`--send` would request all 67 slots, about 25,773 weighted, though `om-ledger.jsonl` records every
one of them as sent. Plan order keeps the fetch before the retire; nothing in the code does.
Suggest `--plan` print present/absent per chunk from `files.exists`, and `send` refuse a slot the
ledger shows sent when the volume says absent unless a flag allows it.

### S2. A `landed` history state from the old start is trusted

`history.py:201-203@a3f37b3` (`_in`) checks only that `landed_path` exists. `repro_stale.py`: a state
with SPY `landed` at a 2013-06-27 path present on the volume makes no Yahoo call and keeps the 2013
landing. The default `~/.local/state/weather-signal/history.json` carries no `landed_path`, so it is
refetched, and the plan's fresh `--state` avoids it; the hazard is any state file written by the
code at `9f88ad9`. Compare the path's slot date with `start_for(t)` before trusting it.

### S3. Locks: the noted gap holds, and one more way past the quota ledger

Confirmed by `repro_lock.py`: a second `history` on another state file runs while the first holds
its lock; `history` runs while the Open-Meteo sender lock is held. `history` sends no Open-Meteo
request, so no Open-Meteo quota is at risk; the exposure is doubled Yahoo traffic (429s) on two
state files. `backfill --ledger <other path>` (`cli.py:197`) takes a different lock and starts from
zero spend, so a stray path bypasses the 7,000 ceiling. Not run: any `backfill` while PID 55737 is
between passes exits 75, which `agents/tools/backfill-then-archive.sh` treats as "locked; stop" and
exits, ending the chain. `--limit 0` is a `backfill` and takes that lock.

### S4. The tail slot is re-cut from 2026-11-25

Measured with the scratch `plan()` against the 31 listed files: today 2026-11-18, 11-20 and 11-24
plan the landed tail `2026-06-24..2026-11-10` (31 on volume, 36 to send, 13,891.1 weighted); today
2026-11-25 plans a different tail, leaving 30 on volume, 1 orphan, 37 to send (+157.5).
`test_backfill_plan.py` pins `TODAY = 2026-11-20`, so no test covers the drift. The ledger already
shows 6,983.9 spent for UTC 2026-11-18, so the 36 chunks take two further UTC days; a slip past
2026-11-24 changes the claim "14 landed 2013+ slots verbatim". By design (weekly grid), not a defect;
say so in the plan.

### S5. `docs/design.md:48-50@a3f37b3` still describes the 2008-2013 gap

"1991 to 2007 plus 2013 to 2020 once landed: 25 from 27 June, 24 before it" is the pre-change
account; with the gap planned, `n_years` is 30 for every day with a 1991-2020 window. Lane 2 may
own it; the line sits in a lane-1 edit.

### S6. Not verified

`BENCHMARK_FIRST` (`config.py:13`, SPY 1993-01-29, XLP 1998-12-22) was not checked against Yahoo
(no sends); a wrong date for XLP is one `invalid` per day until held, with no quota cost. The 40%
guard's literal in the pipeline expectation (`pipelines/weather_signal.py:208`) is a string, not
`SPLIT_GUARD`; they agree today.

## What ran and found nothing

- Landed-slot list against the ledger, not the evidence: `LANDED_1991` (17) and `LANDED_2013` (14),
  copied into `tests/unit/test_backfill_plan.py:13-44@a3f37b3`, equal the 31 distinct ERA5 sends in
  `~/.local/state/weather-signal/om-ledger.jsonl` (read-only) and the 31 files on the dev volume.
  The ledger holds 17 old sends with no `outcome` line; the volume holds the bodies.
- Plan arithmetic: 67 ERA5 slots (30 + 17 + 6 + 14), every day 1961-01-01 to the tail in exactly one
  chunk for today 2026-11-18, -20, -24 and 2027-03-01; 30,000+ weighted for none; largest chunk 392.14
  (seven leap-year chunks, 1964 to 1988) against the 400 per-minute ceiling (`om_ledger.py:15`),
  365-day chunks 391.07; ledger history peaks at exactly 400 per minute and 3,996 per hour.
- `seed/sessions.csv`: `build_sessions.py` regenerates it byte-identical (exchange_calendars 4.13.3),
  11,577 rows from 1990-01-02; 1991-01-01, 2001-09-11 to 14 and 1994-04-27 are not sessions.
- `pytest tests/unit` on the scratch worktree: 480 passed.
- A real 45% step after a null close is still refused by `_no_split`.
- UPSTREAM-PRACTICE.md: the target folder records none, so no target review check applied.
