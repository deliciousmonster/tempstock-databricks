# gate-dryrun (2026-11-20, main 8dcc1e4)

`dryrun.py` reads `~/Developer/tempstock/data/manifest.json` and `raw/` only, with no network, and
calls the package's `seed.load`, `seed.kept`, `seed.absent_tickers`, `backtest.sessions`,
`gate.judge` and `train.require_complete`. Output is in `output.txt`; runtime 0.2 s, measured on
darwin at 13:32 MST.

## What the archive holds

- Prices: Yahoo full histories for CDW, SPY and XLK (2013-06-27..2026-11-17) and one Alpha Vantage
  compact SPY file (2026-06-26..2026-11-16). No WMT and no XLP in any form. `seed.kept` skips CDW
  and XLK as outside `config.TICKERS`, so the seed lands SPY alone.
- ERA5: 1961-01-01..1985-12-31, 1987-01-01..2011-12-26, 2013-06-27..2026-11-10. The gaps are 1986
  and 2011-12-27..2013-06-26, not the calendar years 2011 and 2012 whole.
- `tests/fixtures/av-wmt-compact.json` holds 100 WMT sessions (2026-07-01..2026-11-19); the seed
  never reads fixtures, and 100 sessions cannot drive a walk from 1991-01-10.

## What bootstrap does with it (read from the source, not run)

1. `seed` uploads the archive's SPY, ERA5 and Previous Runs files.
2. `catchup` runs the ingest job with `catch_up=true`: `catchup._prices` finds no Yahoo WMT or XLP
   envelope and SPY ending before the due session (2026-11-19), so it fetches each full history from
   Yahoo (WMT 1991-01-01, SPY 1993-01-29, XLP 1998-12-22, to today). The weather plan refetches the
   ERA5 gaps within its budget, deferring what exceeds it.
3. `train` walks and gates whatever WMT history that fetch landed.

So the gate's outcome is decided by Yahoo's WMT response during `catchup`, which this run may not
make. From the archive alone, `backtest.sessions` finds 0 sessions, `gate.judge([])` gives total 0,
p95 0.0, n 0, trades 0, passed False, and `train.require_complete` raises `TrainRefused` (WMT closes
end at None, the fit needs 2026-11-18). Nothing is registered, the `train` phase stops the deploy as
"still not done after its run", and with no `@champion` (or the old one with no `period_through`)
every target holds `no_champion`.

## Divergences from the deployed path

- No WMT or XLP prices exist locally, so no gate figure, champion, threshold or `est_price` could be
  computed for the case where the Yahoo fetch succeeds. That case is unpredicted.
- The index, anomalies, labels and the walk were not reproduced: with zero WMT sessions the walk
  never reaches them.
- Price rows were parsed here from the envelopes (UTC date of each Yahoo timestamp, AV close), not
  by the pipeline's transforms; only their count and span are used.
- After a failed WMT fetch, `jobs/ingest.py` raises `CatchUpFailed` and the ingest run ends FAILED,
  so the deploy is expected to stop at `catchup` before `train` (read, not run). Either way no
  champion is set and every target holds `no_champion`.
