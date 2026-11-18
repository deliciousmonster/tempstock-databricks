# wmt-fetch: reproduce_must_fix, break round 1

Separate skeptic, fresh detached worktree at `a3f37b3` (removed after), Engineer's venv read-only with
`PYTHONPATH` on the scratch `src`. Fake transports and in-memory stores only; no vendor call, no
Databricks write, no `backfill`, PID 55737 untouched. Round number for `reviewRounds`: 1.

## M1: REPRODUCED
`repro-r1/repro_validate.py` (run from the worktree root):

```
control full:              Verdict(ok=True)
1 null close on 1998-11-30 -> Verdict(ok=True)
2 all closes null          -> Verdict(ok=True)
3 Saturday bar             -> Verdict(ok=True)
```

## M2: REPRODUCED
`repro-r1.../mut.sh` (paths repointed at the scratch tree and its `tests/` and `seed/` copied in), six
backfill/history/validate/session test files. Control 59 passed; mutant `src.fetch(ticker,
HISTORY_START, end)` 59 passed; mutant `validate.history(..., HISTORY_START)` 59 passed. Both survive.
`repro_validate.py` case 4: SPY body from 1993-01-04 against start 1993-01-29 -> `Verdict(ok=True)`.

## S2: NOT must-fix
The real `~/.local/state/weather-signal/history.json` (copied, read-only) holds CDW, SPY, XLK, each
`landed` with `landed_path: None` (no key at all); WMT and XLP are absent. `_in` returns False for a
None path, so nothing is trusted. Run on the copy with a fake store and Yahoo, tickers SPY, WMT, XLP:
log "SPY: landing gone from the volume, fetching again"; calls `['SPY','WMT','XLP']`; SPY lands at
`yahoo/1993/01/29/...`, WMT at `1991/01/01`, XLP at `1998/12/22`. The 1991 goal holds for all three.
The synthetic hazard in `repro_stale.py` is real (a 2013 `landed_path` present on the volume makes no
call) but needs a state file with a path, and the real one has none. A should-fix, not blocking.

## S4: NOT must-fix
`backfill.plan()`: today 11-24 gives ERA5 tail `2026-06-24..2026-11-10` (150.0 weighted); 11-25 gives
`2026-06-24..2026-11-17` (157.5). Same start, end 7 days later (the `ERA5_TAIL_GRID_DAYS` weekly grid,
`backfill.py:84`). The key is new, so it is a new send, and it re-requests the 139 overlapping days, a
re-fetch of data already landed under the old key, about 150 weighted. It is the designed weekly cost
of a moving tail, not lost or corrupted data, and the 37th send is within quota. A plan note, not a
blocker.
