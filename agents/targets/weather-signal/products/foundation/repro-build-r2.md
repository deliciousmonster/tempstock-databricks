---
slug: foundation
target: weather-signal
task: reproduce_must_fix
round: 2
read_against: 8265e9e (branch foundation)
written: 2026-11-17
---

# Reproduction, build round 2

Fresh scratch clone of `foundation` at 8265e9e (`git clone -b foundation`, `uv sync`). Own probes in `scratch/repro-build-r2/` beside this file, written
before `scratch/review-build-r2/` was read; run from the clone root as `PYTHONPATH=<scratch>/repro-build-r2 .venv/bin/python <probe>.py`
(`s6.py` also needs `PYSPARK_PYTHON=$PWD/.venv/bin/python`). Fakes only (`tests.unit.fakes`, a recording transport, temp-dir ledger and state files).
No network, no Databricks, `~/.local/state/weather-signal/` neither read nor written (every probe passes its own temp path). Round: 2.
After my probes ran, `b1.py`, `b3.py` and `b4.py` of the first Reviewer were run too; they print the same figures.

## Must-fix

| Item | Result | My output (measured, darwin) |
|---|---|---|
| M-1 retries inside one ledger entry | reproduced | `m1.py`: `server calls: 3 weighted sent: 1173.2 ledger rows: 1 ledger weighted: 391.1` for a 503 on every attempt |
| M-2 invalid chunk resent first on every `--limit 1`; validators raise | reproduced | `m2.py`: `calls per --limit 1 pass: ['1991-01-01','1991-01-01','1991-01-01'] landed puts: 0 ledger rows: 3`; `KeyError` or `TypeError` from `bf.check` on six malformed-but-valid-JSON bodies; a raising body aborts `bf.send` (`ledger rows after: 1`, the line already written) |
| M-3 validators accept bodies that do not match the chunk | reproduced | `m3.py`: `ok=True` for a lead column of 10 against 336 hours, `temperature_2m` of 100 against 336, an ERA5 `mean` of 50 against 365, ERA5 `time` of 2001 for a 1991 chunk; lead 7 null everywhere lands with `flag='interior_null'`; the 2001-dated body lands, the second `send` finds it present and fetches nothing (`run2 landed/present/fetches: 0 1 1`) |
| M-4 concurrent runs share no pacing | reproduced | `m4.py`: two `send` calls, both having loaded the ledger before either appended; `sends` at `01:00:00` for `1991-01-01` and `1992-01-01`, `weighted in one minute: 782.1`, no sleep taken by either |

Scope of M-4 as run: the two threads share one process and one file; a barrier on `Ledger.load` stands in for the start-up race, so the interleaving is forced, not observed
between two real processes. The code has no lock (`grep -n flock src` finds none; read, not a probe), so two processes can interleave the same way. Two runs on the same work
list would both send the first unlanded chunk, a duplicate call as well as a ceiling breach; not run. Whether Open-Meteo bills a 503 in M-1 is not measured here, as in the review.

## Should-fix, reproduced

`s1.py`, `s3.py`, `s6.py`, plus `s9.py` for S-9.

- S-1 reproduced. `history.json` is keyed by ticker. A dev pass lands SPY; a pass with `Names("workspace","")` over the same state file makes `0` Yahoo calls, the prod
  volume holds only the summary, and the state says `landed`. Emptying the dev volume and rerunning also makes 0 calls (`calls: 0 files: 1`): `landed` is never checked against a volume.
- S-2 reproduced. A `RuntimeError` on the second ticker leaves SPY's landing in the volume and no state file (`state file exists: False`).
- S-3 reproduced. Throttled at 04:20, landed at 04:50: state `landed`, the only summary `04.json` says `pending`.
- S-4 reproduced. A truncated `history.json` raises `JSONDecodeError`.
- S-5 reproduced by `bf.plan` on two dates: a day later the last ERA5 chunk (`2025-12-23..2026-11-10`, 346.1) and last Previous Runs chunk (`2026-11-11..2026-11-16`, 50.0) are new keys.
- S-6 reproduced on local Spark (`s6.py`): plan constant `1991-01-09T00:00Z`; session zone UTC gives the same, `America/Los_Angeles` +8 h, `Asia/Tokyo` `1991-01-08T15:00Z`, 9 h early.
  No `timeZone` appears in `databricks.yml`, `resources/` or `src/` (`grep`); the pipeline is `serverless: true`, which defaults to UTC (expected from Databricks behaviour, not measured here).
- S-9 reproduced. A torn last line in the ledger file raises `JSONDecodeError` from `Ledger.load`.
- S-7 and S-8 not run. S-7 read from `cli.main` (`return int(a.fn(a))`, no handler); S-8 read from `cmd_history`, which ends `return 0`.

## Ranking of the should-fix items for taking the load live

Must be fixed before live, with M-1..M-4:

1. S-2. State saved only after the whole loop. The load is long-running and throttled; one exception from a Files API call loses every ticker's backoff and `landed` flags,
   so the next pass hits Yahoo again at once, the behaviour the backoff exists to prevent. Save per ticker or in a `finally`.
2. S-1. Silent and permanent: `landed` for a target that holds nothing, and nothing in `src/` ever corrects it. It bites only if one state file serves two targets (a dev pass,
   then prod); the owner's run is safe if it has used one target throughout. Key the state by volume root, or check `exists` before honouring `landed`.

Fix in the same change, not blocking on their own:

3. S-6. One line (`to_utc_timestamp`). Latent on serverless UTC; unsafe for I1 if a non-UTC zone is ever set. The silver table is rebuilt from bronze, so a late fix recomputes it.
4. S-8. A launchd job never shows red; cheap, and the operator reads nothing otherwise during a multi-day load.
5. S-5. About 400 weighted spent twice per midnight crossed; a budget cost and a duplicate landing, not a correctness hazard.

After go-live:

6. S-3 (nothing reads the ledger summary yet), S-4, S-7, S-9 (all fail closed; the operator reads an exception, not a message), then the Yahoo jitter assertion in S-8.

Not measured: the owner's running load and its state; whether it runs the build at 8265e9e or an earlier one; what Open-Meteo bills for a retried 503.
