# catchup-holes (2026-11-20, from main 9116176)

Tonight's catch-up makes 23 Open-Meteo calls, weighted 1978 of the 2000 budget, where main makes 2.
Measured by `count.py`, which loads every envelope the archive manifest
(`~/Developer/tempstock/data/manifest.json`, read only; the brief's `data/raw/manifest.json` does
not exist) into the unit tests' `FakeStore` and runs `catchup.run` at 2026-11-21T00:05Z (17:05 MST)
with `fetch_checked` and Yahoo's `attempt_for` faked. No network.

## The change

`catchup.run` now also fills holes inside each weather source's history, from its start (ERA5
1961-01-01, Previous Runs 2021-03-24, the data folder's `backfill.py` starts) to its newest end.
`spans` reads the days each landed envelope holds, `missing` returns the uncovered runs, and
`holes` cuts them with backfill's own chunk shape (ERA5 365 days, Previous Runs 14). The plan is
the tail first, then the holes oldest first, cut to the same `BUDGET` and sent through the same
paced `Driver` and `Ledger`. A hole past the budget counts in `deferred`, not `failed`, as the
tail's overflow does; a fetch that fails counts in `failed`, as the tail's does, so it fails the
ingest run. Each hole chunk is listed in the report's `holes` and each landing is logged.

Yahoo: a ticker is skipped only when one landed history spans its `start_for` to the last close.
The seed's histories start 2013-06-27, so they are refetched whole even when current, and the
report lists `yahoo <t> from <start>`.

## Tonight's calls, in order

| Source | Slot | Weighted |
|---|---|---|
| ERA5 tail | 2026-11-11..2026-11-13 | 50 |
| Previous Runs tail | 2026-11-17..2026-11-19 | 50 |
| ERA5 hole | 1986-01-01..1986-12-31 | 391 |
| ERA5 hole | 2011-12-27..2012-12-25 | 391 |
| ERA5 hole | 2012-12-26..2013-06-26 | 196 |
| Previous Runs hole | 2022-10-05..2023-06-13, 18 chunks | 900 |

90 Previous Runs chunks (2023-06-14..2026-11-15) are deferred; each 03:05 UTC run takes about 38
more, so the hole closes on the third night. Yahoo makes 3 calls (WMT, SPY, XLP), as on main.

## What it does not fix

- Holes inside one landed Yahoo history are invisible: the slot is the only record read.
- A hole chunk that Open-Meteo cannot serve fails the ingest run every night, as a tail chunk does.
- The 1961-1990 holes are cut in 365-day spans, not the data folder's calendar years; only 1986 is
  missing, and it is exactly one year, so its key matches the data folder's.

## Risks, expected and not measured

- Time: 1978 weighted units under the 400-per-minute ceiling pace for about five minutes, plus
  the fetches; the ingest task's timeout is 900 s.
- A failed hole fetch tonight fails bootstrap's `catchup` phase.
- Normals: with 1986 and 2011-12-27..2013-06-26 landed, the normals should read 1961-1990
  (REQ-008); not run through the pipeline here.
