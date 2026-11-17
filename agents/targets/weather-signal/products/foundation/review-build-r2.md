---
slug: foundation
target: weather-signal
task: break_change
round: 2
read_against: 8265e9e (branch foundation; 6ff283f..8265e9e)
written: 2026-11-17
---

# Break review, build round 2

Scratch clone `<scratch>/ws` at 8265e9e (`git clone -b foundation`, `uv sync`). Probes in `scratch/review-build-r2/` beside this
file; run each from the clone root as `.venv/bin/python <path>/bN.py` (they import `tests.*` fakes, no network, no Databricks).
A must-fix binds only once a separate skeptic reproduces it from the command given.

## What ran

- Clean install; `uv run pytest tests/unit tests/contract tests/spark` 259 passed (measured, darwin). `tests/integration` not run (writes `dev_*`).
- Fails-on-base: `src/` and `pipelines/` from 6ff283f with `tests/` from 8265e9e. Every r1 must-fix and should-fix has a test that fails there
  (table below). Spark tests failed wholesale on that tree because `tests/spark/helpers.py` gained a `slot` argument, so for S1 only
  `test_a_fresh_row_without_verification_holds` is evidence; the Engineer's own log `backfill-known-at/fails-on-8b5e2cd.log` is the one for known_at.
- Mutations: 24 one-line edits to the new code, each run against the tests that name it (`mut.py`): 23 killed, 1 survived (the 0 to 10 % jitter in the
  Yahoo backoff is not asserted).
- Pacing fuzz (`b6.py`): 3000 random ledgers, `Ledger.earliest_send` against a one-second brute-force scan of the minute, hour and day ceilings:
  0 unsafe answers, 0 later than necessary. The ledger arithmetic is sound; the findings below are about what feeds it.
- External calls: none. Databricks: none touched, no `review_brk2_*` created. `om-ledger.jsonl` and `history.json` read nothing and written nothing
  by this review (no test or probe references `LEDGER_PATH` or `STATE_PATH`).
- Not run: second opinion, release gates, operator-experience lens, the real `guard repair` against UC.

## r1 must-fix closure

| r1 | Closed by | Fails on 6ff283f | Verdict |
|---|---|---|---|
| M1 send path | `test_backfill_send.py`, `test_history_command.py` (12 tests) | yes, `AttributeError` on `bf.send` | closed as to existence; M-1..M-4 below are about its safety |
| M2 setup rerun adopts replacement | `test_setup_ddl.py` x2 | yes, `DID NOT RAISE` | closed; mutations 18, 19 killed |
| M3 champion | `test_champion.py` x4 | yes, signature | closed; mutations 16, 17 killed; dev run read from `dev-redeploy-2/` (not rerun, workspace not touched) |
| M4 AV landed | `test_av_landing.py[unknown-not_landed]` | yes | closed; mutation 15 killed |
| M5 rename-away | `test_guard_repair.py` x5 | yes | closed in the catalog fake; the operator still meets a traceback (S-7) |
| S1 hold view | `test_guard_hold_view.py` | first test yes | closed; mutation 20 killed |
| S2, S3 | `test_guard_repair.py`, `test_table_guard.py` | yes | closed |

## Must-fix

### M-1. `backfill --send` retries inside one ledger entry; the ledger undercounts up to 3x and the minute ceiling is broken

`backfill.send.one` writes one ledger line, then `sources.open_meteo` calls `http.fetch` with `OPEN_METEO` (3 attempts, 2 s and 8 s waits, retries 429, 5xx
and timeouts). Each attempt costs the chunk's weight at the server; the ledger holds one. README states "writes each call there before sending it".

```
cd ws && .venv/bin/python <scratch>/review-build-r2/b1.py     # prints the b1 line (b2 and b3 lines follow)
```
Measured: `b1 server calls: 3 weighted sent: 1173.2 ledger rows: 1 ledger weighted: 391.1 span s: 12.1 minute ceiling 400` for a 503 on every attempt.
Whether Open-Meteo bills a 5xx or a 429 is not measured here; a timeout that the server finished is billed. Use `ONE_SHOT` for the backfill fetch (the driver
retries on the next pass, paced), or ledger each attempt before it goes.

### M-2. A chunk that comes back invalid, fails to fetch, or makes a validator raise is sent first on every `--limit N` pass; the chain does not advance

`Driver.run` counts every send toward `limit` and the work order is fixed; only a landed chunk is skipped. The Engineer's test
`test_an_invalid_chunk_...is_sent_next_run` asserts the resend. With `--limit 1` the same chunk is fetched, charged (50 to 391 weighted) and rejected on each
invocation, and the next chunk never sends. Separately, a body missing a key makes `check` raise (`KeyError`, `TypeError`) after the ledger line was written, which
aborts the whole `send` rather than counting an `invalid`.

```
cd ws && .venv/bin/python <scratch>/review-build-r2/b1.py     # b2 line
cd ws && .venv/bin/python <scratch>/review-build-r2/b4.py     # RAISED lines
```
Measured: `b2 calls with --limit 1 x3: ['1991-01-01', '1991-01-01', '1991-01-01'] landed: 0`; b4: `temperature_2m key absent`, `one location null`, `a variable absent` each `RAISED`.
Keep an invalid or failed chunk out of the pass after it fails once (record it in the local file or skip chunks whose last attempt is invalid), count it
against the budget but not against `limit`, and make every validator return a `Verdict` for any JSON.

### M-3. The chunk validators accept bodies that do not match the chunk, and the landing is permanent

`previous_runs_backfill` and `era5_steady(days=...)` check the location count and `len(time)` only. The steady `previous_runs` catches a short lead column through
`zip(strict=True)`; the chunk path does not. Landing is `put_if_absent` by span key and resume treats the key as done, so a bad chunk is never fetched again.

```
cd ws && .venv/bin/python <scratch>/review-build-r2/b4.py
```
Measured `ok=True` for: a lead column of 10 values against 336 hours; `temperature_2m` of 100 against 336; an ERA5 `mean` column of 50 against 365; ERA5 `time`
holding 2001 dates for a 1991 chunk; lead 7 null at every location (flagged `interior_null`, lands). Check each column's length against `time`, and `time[0]`, `time[-1]`
against `chunk.start`, `chunk.end`; reject a lead column that is null at every location.

### M-4. Two runs at once share no pacing; the minute ceiling is exceeded (and two `history` passes make two Yahoo calls)

Each `send` loads the ledger file once at start (`Ledger.load([], ledger_path)`) and appends only at its own sends. There is no lock. A second invocation that loads
the file before the first one's next append sends in the same minute. This is the state the owner-approved chain is in whenever a manual `--limit 1`, a rerun or a
launchd tick overlaps it.

```
cd ws && .venv/bin/python <scratch>/review-build-r2/b3.py
```
Measured: `sends: [(01:00:00, 1992-01-01), (01:00:00, 1991-01-01)]`, `weighted inside one minute: 782.1 (minute ceiling 400)`. Take an exclusive `flock` on the ledger file for
the whole `send` (and on `history.json` for `history`), or reload the file before each send inside the lock.

## Should-fix

- S-1. `history.json` is keyed by ticker, not by target. After a dev pass lands SPY, a pass with `--schema-prefix ""` makes 0 Yahoo calls and lands nothing
  (`b5.py`, line `a)`: `calls for dev: 1 calls for prod pass: 0`). A landed status is also never checked against the volume. Key the state by volume root, or check `exists` before skipping.
- S-2. An exception from one ticker's attempt skips `save`: SPY landed, its state is lost, the next pass fetches Yahoo again (`b5.py` `b)`: `state file exists: False`). Save in a `finally` or per ticker.
- S-3. The summary is `put_if_absent` per hour, so a second pass in the same hour leaves the first pass's summary (`b5.py` `c)`: state `landed`, summary `pending`). Nothing in `src/` reads
  `ledger/yahoo/`; if the check is meant to, it will see stale pending days.
- S-4. A truncated `history.json` raises `JSONDecodeError` on every pass (`b5.py` `e)`); `TickerState(**v)` also raises on any added field. Fail-safe, but not an operator-readable message.
- S-5. The plan's last ERA5 and Previous Runs chunks change slot each day, so a chain that crosses 00:00 UTC resends them. Measured with `bf.plan`: a day later
  `('open-meteo-era5', '2025-12-23..2026-11-11', 347.1)` and `('open-meteo-previous-runs', '2026-11-11..2026-11-17', 50.0)` are new keys. About 400 weighted spent twice per day crossed; the README's "skips every chunk already in the volume" does not hold for the tail.
- S-6. `transform.era5_known` casts `date` to timestamp in the session time zone. Measured with `b7.py <zone>`: UTC gives 1991-01-09T00:00Z; America/Los_Angeles 08:00Z; Asia/Tokyo
  1991-01-08T15:00Z, nine hours before the plan's constant, which is the unsafe direction for I1. Serverless sessions default to UTC and no time zone is set in the repository, so latent;
  build the instant in UTC (`to_utc_timestamp`) as `asof.known_at_era5_backfill` does.
- S-7. `cli.main` catches nothing: `RepairRefused` from `setup` or `guard repair` prints as a Python traceback with the rename-back hint on the last line. The refusal exists now; the operator reads it
  under a stack. Read from `cli.py`, not run (the fake catalog's table names do not match the CLI's short names, so the probe stopped at "no guard_state row").
- S-8. `cmd_history` returns 0 whatever the tickers did, so a launchd job never shows red; the jitter in `history.step` is not asserted (mutation 14 survived).
- S-9. A bad line in `om-ledger.jsonl` (a torn append) makes `Ledger.load` raise on every send. Fails closed, but the message is a `JSONDecodeError`.

## Tried and held

- Send resume: unknown presence sends nothing for that chunk (mutation 0 killed); `--limit`, resume and ledger-before-send are each defended by a test that fails when removed.
- A fetched body whose PUT answers unknown is counted `unknown`, exit 1, and is not marked landed; the same for the Yahoo landing (`throttled`, retried).
- Yahoo backoff: 10, 22, 43, 82, 168, 334, then about 385 minutes (6 h cap with jitter); a landed ticker is not refetched; invalid waits for 04:20 UTC and logs once.
- known_at: backfill day = date + 8 d, steady envelope = fetch, the earlier wins; leap-year chunks (`1992-01-01..1992-12-30`) and the slot test (`..`) hold; a steady slot is an ISO instant and never contains `..`.
- M3 split: a missing alias or model answers `RESOURCE_DOES_NOT_EXIST` and scores AlwaysHold; any other answer (`ConnectionError`, `TEMPORARILY_UNAVAILABLE`, a failed import) raises `TaskFailed: no_champion` before any write
  (`score_task` calls `champion` before `write_signal`). No state found where an unknown or an unconfirmed absence authorizes a write.
- Repair: a stranger restored by UNDROP is set aside and the replacement put back; a failed UNDROP leaves the live name as found.

## Review checks applied

No `UPSTREAM-PRACTICE.md` for this target; the plan's Failure semantics table and I1/I2 served. Answers: F2/F5 (unknown never counts as landed) holds on the send path and the Yahoo path; I2 detection of a
dropped table holds through `setup`; the F8 ledger rule ("every call in the file before it goes") fails on retries (M-1) and on concurrent runs (M-4); I1 for backfilled ERA5 holds on a UTC session (S-6).
