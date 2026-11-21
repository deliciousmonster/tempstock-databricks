# catchup-unavailable (2026-11-20, from main 6612fab)

proof-3 stopped at bootstrap's `catchup` phase: Previous Runs 2024-01-10..2024-01-23 came back
well-formed with `temperature_2m_previous_day6` null at every location, the loader refused it, and
`CatchUpFailed` failed the ingest run (`../proof-3/catchup-failure.md`). `proof run` then went on
into verify and polled for over an hour.

## Fix 1: a span empty at source is marked, not failed

- `validate.previous_runs_backfill` gives the verdict "`<col>` null at every location" the flag
  `unavailable_at_source`. Every other refusal keeps its old verdict.
- `backfill.fetch_checked` puts that reason in `Report.unavailable` and counts it neither invalid
  nor failed. An HTTP error, a timeout and a malformed body still count failed.
- `catchup.run` writes the span to the ledger, one entry per span at
  `<ledger>/unavailable/<source>/<slot>.json` holding `reason`, `marked`, `last_checked` and
  `rechecks` (`ingest/unavailable.py`). It goes in the ingest report under
  `catch_up.unavailable`, one line per span with its recheck count. A mark that can't be written
  counts failed, with the path in `left`.
- Rechecks, per the coordinator's change: a marked span is skipped until 7 days after its last
  check, then refetched, 3 rechecks at most; after the third it stays unavailable for good. A
  recheck that is still empty bumps `rechecks` and `last_checked`, and one that lands deletes the
  mark. A skipped span counts in neither `planned` nor `deferred`.
- The update deletes the entry and then creates it, since the volume has no overwrite. A run
  stopped between the two leaves no mark, so the span comes up as new on the next run: one extra
  call, and its recheck count restarts at 0. That's accepted for the POC.

The ledger is archived and restored whole by the proof (`proof_archive`, "every ledger file"), so
a mark survives a teardown. Read from the source; not run against a deployed dev.

Not fixed: the whole envelope is withheld, so leads 0 to 5 and 7, which held values, are lost for
those 14 days too. Landing it with a flag instead would be a validator change that needs its own
decision. The ERA5 checks are unchanged.

## Downstream of the 14 missing days (read from the source, not run)

- `forecast_points`, `fill_quarantine` and `quarantined_days` work only on landed rows. With no
  envelope there are no rows for 2024-01-10..23 at any lead: nothing is quarantined, nothing
  raises, and the days are missing from `forecast_daily` and `forecast_index`.
- `features.build` sets the forecast feature to NaN when there's no row. The backtest
  (`backtest.py:116`) then takes the observed ERA5 anomaly for that session (`use_observed`), and
  ERA5 holds January 2024. A session held for want of both inputs counts against
  `MAX_MISSING_SHARE` (1%). Ten sessions in a backtest of about 9,000 rows (proof-3 archived 9,031)
  is about 0.1%, even if every one were held.

## Fix 2: `proof run` stops after a failed bootstrap

`proof._locked` hands a non-zero bootstrap exit to `proof_verify.bootstrap_failed`. That writes
`verify.md` and `verify.json` with the bootstrap phases check (FAIL, naming the stopped phase) and a
note carrying the resume command, prints `To finish: <bootstrap argv with --ledger-from>`, and
returns the bootstrap's exit code. It doesn't poll.

## Tests

- `tests/unit/test_catchup_unavailable.py` (13 cases): the verdict, the mark and its report line,
  the recheck boundaries (1 and 6 days skip, 7 days refetches, 7 days at 2 rechecks makes the
  third, 30 days at 3 skips), a landed recheck clearing the mark, 503 and malformed bodies still
  failing with no mark, an unwritable mark failing.
- `tests/unit/deploy/test_proof.py::test_a_failed_bootstrap_ends_the_run_with_its_report_and_the_way_back`.
- Control, measured on darwin: with `validate.py`, `backfill.py` and `catchup.py` reverted to
  6612fab (the new module left in place so the file collects), every case that drives catch-up
  fails. The fetch-error cases fail only on the missing `unavailable` field, since they guard
  behaviour main already had; the unparseable-mark case tests the new module alone. The proof test
  fails with `assert 0 == 1`: main returned verify's 0.

## Why tonight planned 53 against 23

The 23 in `../catchup-holes/notes.md` was one catch-up over the data folder as it stood then. Most
of that run's 1978 weighted units went to four ERA5 chunks at 391 and 196, so the budget bought few
calls. Tonight's seed was different: Previous Runs ended 2025-05-13 (`../proof-3/bootstrap.log`,
the `archive:` line), so the tail was about 40 Previous Runs chunks at 50 units each, and the same
2000-unit budget bought 33 Open-Meteo calls (1 ERA5 tail at 50, 1986 at 391, 31 Previous Runs at
50: 1991 units). The budget caps weight, not calls. On top of that, the job ran the ingest task
twice, and the second catch-up planned the 13 deferred spans plus the failing hole again. Each
run's `planned` also counts the 3 Yahoo tickers, which made no fetch, so 36 + 17 = 53 is at most 47
Open-Meteo calls. The arithmetic matches the report's figures; it wasn't re-run, because
`count.py` reads the data folder, which now holds through 2026-11-16 and plans 3 calls (measured
just now). Why the ingest task ran a second time isn't established: `ingest.job.yml` sets no
`max_retries`. The counter wasn't changed.
