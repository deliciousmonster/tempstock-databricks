# Backfill send path and Yahoo history command, 2026-11-17

Built on `foundation` after 6ff283f. Tests first (75ec6ea): 12 fail on 6ff283f (`fails-on-6ff283f.log`), each on
the missing send mode, `history.attempt_for`, `run_command` or the CLI mode. The archive-edge test was added after
the first live send and failed on the strict chunk validator before the fix.

## Live sends into dev (profile weather-signal, `/Volumes/workspace/dev_bronze/raw`), all from the Mac

| UTC | Chunk | Outcome | Weighted cost (header) |
|---|---|---|---|
| 21:59:35 | open-meteo-era5 1991-01-01..1991-12-31 | landed | 391.07 |
| 22:00:35 | open-meteo-previous-runs 2021-03-24..2021-04-06 | invalid: null at lead 2 2021-03-24T00:00 (runs before the archive start) | 50 |
| 22:03:40 | open-meteo-previous-runs 2021-03-24..2021-04-06 | landed, flag interior_null | 50 |
| 22:04:37 | open-meteo-era5 1992-01-01..1992-12-30 | landed (the resume check skipped 1991, then `--limit 1` sent the next chunk; one send past the brief) | 391.07 |

Open-Meteo total: 4 calls, 882 weighted, every call in `~/.local/state/weather-signal/om-ledger.jsonl` before it
went. The driver held the second send 60 s for the minute ceiling (391 + 50 > 400), read from that file.
Yahoo 0, Alpha Vantage 0. No pipeline update, no table written.

## Not fixed by this change

- The pipeline gives ERA5 backfill days `known_at = first fetch` (today), not `date + 8 d`
  (`asof.known_at_era5_backfill` has no caller in `transform`), so landed 1991 days are invisible to a backtest
  until that is wired. Previous Runs history is unaffected: its `known_at` comes from valid time and lead.
- The ledger is the local file alone; envelopes the Mac landed are not re-read, and `X-RateLimit-Remaining` is
  not consulted for the minute window.
- `history` is one pass per invocation; the :20 launchd cadence that repeats it is not installed.
