# research-3 results: UNG on CPC 6-10 and 8-14 day temperature outlooks

Measured 2026-11-23 under `prereg.md` here (commit 1f94173, sha256 8879b841...), which is not
repeated. Code and UNG closes in b1c5a25; the tilt, the search and the frozen pick in a3e4af3,
before the holdout ran once (`holdout.log`, 23:14 MST). Commands, from the worktree root, with
`E=agents/evidence/2026-11-23/research-3`:

    uv run --extra agent python -m weather_signal.research.r3_study closes  --dir $E
    uv run --extra agent python -m weather_signal.research.r3_study tilt    --dir $E
    uv run --extra agent python -m weather_signal.research.r3_study search  --dir $E
    uv run --extra agent python -m weather_signal.research.r3_study holdout --dir $E --prior agents/evidence/2026-11-23/research-2

Outputs: `cpc_tilt.csv` and `tilt_log.json` (missing, late and unreadable files, equal-chances
share), `search.json` (all 24 candidates with refits, own p95 and p, the 200 shuffle maxima),
`picks.json` with `picks.sha256` (c9203f13...), `holdout.json` (the pick's holdout walk, raw p of
all 47 tests, both Holm sets).

## Data

- **CPC.** `https://ftp.cpc.ncep.noaa.gov/GIS/us_tempprcpfcst/`, the official issued 6-10 and 8-14
  day temperature outlooks as daily shapefile zips (polygons, NAD83 longitude and latitude, fields
  `Fcst_Date`, `Prob`, `Cat`). The archive runs from **2012-09-11**, so issue dates before 2019 are
  readable. One listing GET (21:11 MST) and 8,010 zip GETs (21:15 to 21:53 MST), every one in
  `cpc_requests.tsv`; 4.1 GB in `data/raw/`, ignored by git. All returned 200 except
  `610temp_20221031.zip` and `814temp_20221031.zip` (403); not retried.
- Tilt rows: **3,999 (6-10) and 4,000 (8-14)** issue dates, 2015-12-01 to 2026-11-23. Excluded:
  9 files modified after 20:00 UTC on the day after issue (2018-06-16, 2018-11-17, 2019-12-04,
  2020-04-19, 2022-01-05), 2 unreadable (the 403s). Missing issue days in all: 12 (6-10), 11 (8-14),
  listed in `tilt_log.json`. No zip's `Fcst_Date` disagreed with its name. Equal chances held
  6.2% (6-10) and 6.3% (8-14) of metro-days. Tilt range -58.7 to +63.4 points (6-10), mean +11.5,
  sd 19.4; -48.1 to +57.3 (8-14), mean +10.7, sd 15.6.
- **UNG.** One GET at 21:14 MST, HTTP 200, 260,622 bytes, sha256 be0e9857...; body in `data/raw/`,
  `data/ung_closes.csv` committed. Nasdaq returned **2,513 sessions, 2016-11-23 to 2026-11-23**,
  whatever the `fromdate`. Nasdaq's close is the traded close, **unadjusted for distributions**
  (read from the field, not measured). Measured: no close-to-close ratio above 2 or below 0.5, so no
  split sits in the series and no row was dropped for one. Levels run 126.88 (2016-11-23) to 9.86,
  which points to UNG's reverse splits being back-applied; that is inference, not checked against a
  second source.
- **SPY.** research-1's `s7_prices_extract.csv.gz`, sha256 90061d47..., as research-2 used it.
- **Dev: no SELECT run.**

## Deviations

- None from the prereg's rules. Two consequences it foresaw: UNG starts 2016-11-23, so the
  search's 2016 holds and 2017 holds too (26 daily or 6 weekly training rows, short of 30 trades).
  **The search trades only in 2018.** The search spans 3 calendar years, so its shuffles are month
  blocks; the holdout keeps `gate.judge`'s year blocks (2019-2026, 8 years).
- Code: `r1_walk.walk` and `Candidate` take the signs the fit may choose (`coefs`, default both),
  and `r1_study` exposes `record`, `score` and `holdout_walk`, which research-3 calls. research-1's
  and research-2's searches, rerun into scratch on this branch, give byte-identical `picks.json`
  and research-2 `search.json`; research-1's `search.json` matches once research-2's `blocks` field
  is set aside, as research-2 recorded.

## The family

Net is the walk's net P&L summed over rows (returns as fractions), at 0.001 per position-day (a
5-day row 0.005). "5 bps" is the same walk at 0.0005 per unit change of position.

| | Search, 2016-11-23 to 2018-12-28 | Holdout, 2019-01-02 to 2026-11-20 |
|---|---|---|
| Best setting | 6-10 level, UNG next-day, `k` 1.5 (t 27.9 points) | same, frozen; refit t 19.1 to 29.0, coef -1 |
| n (rows with a label and a present x) | 527 | 1,978 of 1,984 rows |
| Trades | 63 (all in 2018) | 717 |
| Gross / net / 5 bps | +0.186 / **+0.123** / +0.168 | +1.743 / **+1.026** / +1.554 |
| Shuffle p95 | +0.534 (maxima of 200 month-block grids) | +0.668 (200 year-block shuffles) |
| Percentile | **25.0** | 98.0 |
| p | 0.751 (family) | 0.0249 |
| Bar | **fails** | passes `gate.judge` |

- Holm across this family's 25 tests: the holdout's adjusted p is **0.572** (smallest adjusted p in
  the family 0.373). Holm across the 22 prior tests and these 25, 47 in all: **1.0** (smallest
  adjusted p of all 47 is 0.701).
- **Verdict: fails.** The search misses its bar and both Holm p are far above 0.05. The holdout
  pass doesn't rescue it under the prereg, which needs all four.

## Every candidate (search window), nulls included

Name is lead : feature : hold : target. Rows include missing-x rows, which hold.

| Candidate | n | Trades | Gross | Net | 5 bps | Own p95 | p |
|---|---|---|---|---|---|---|---|
| 610:level:1d:UNG | 527 | 63 | +0.186 | +0.123 | +0.168 | -0.046 | 0.015 |
| 610:level:1d:UNG-SPY | 527 | 226 | +0.100 | -0.126 | +0.072 | -0.030 | 0.159 |
| 610:level:5d:UNG | 109 | 0 | 0 | 0 | 0 | 0 | 0.388 |
| 610:level:5d:UNG-SPY | 109 | 43 | +0.309 | +0.094 | +0.298 | 0 | 0.015 |
| 610:d1:1d:UNG | 526 | 0 | 0 | 0 | 0 | +0.272 | 0.652 |
| 610:d1:1d:UNG-SPY | 526 | 0 | 0 | 0 | 0 | +0.439 | 0.776 |
| 610:d1:5d:UNG | 109 | 0 | 0 | 0 | 0 | 0 | 0.617 |
| 610:d1:5d:UNG-SPY | 109 | 0 | 0 | 0 | 0 | +0.130 | 0.697 |
| 610:d5:1d:UNG | 525 | 129 | +0.010 | -0.119 | -0.037 | +0.314 | 0.453 |
| 610:d5:1d:UNG-SPY | 525 | 129 | +0.029 | -0.100 | -0.018 | +0.352 | 0.433 |
| 610:d5:5d:UNG | 107 | 38 | +0.014 | -0.176 | -0.016 | +0.029 | 0.348 |
| 610:d5:5d:UNG-SPY | 107 | 38 | +0.201 | +0.011 | +0.171 | +0.203 | 0.179 |
| 814:level:1d:UNG | 527 | 167 | +0.010 | -0.157 | -0.009 | -0.091 | 0.114 |
| 814:level:1d:UNG-SPY | 527 | 167 | +0.016 | -0.152 | -0.004 | -0.206 | 0.025 |
| 814:level:5d:UNG | 109 | 35 | -0.163 | -0.338 | -0.174 | 0 | 0.199 |
| 814:level:5d:UNG-SPY | 109 | 35 | +0.025 | -0.150 | +0.014 | 0 | 0.095 |
| 814:d1:1d:UNG | 524 | 43 | -0.018 | -0.061 | -0.058 | +0.479 | 0.781 |
| 814:d1:1d:UNG-SPY | 524 | 43 | -0.004 | -0.047 | -0.044 | +0.405 | 0.731 |
| 814:d1:5d:UNG | 109 | 0 | 0 | 0 | 0 | 0 | 0.721 |
| 814:d1:5d:UNG-SPY | 109 | 51 | -0.711 | -0.966 | -0.737 | 0 | 0.866 |
| 814:d5:1d:UNG | 525 | 0 | 0 | 0 | 0 | +0.276 | 0.647 |
| 814:d5:1d:UNG-SPY | 525 | 0 | 0 | 0 | 0 | +0.290 | 0.587 |
| 814:d5:5d:UNG | 107 | 49 | -0.180 | -0.425 | -0.209 | 0 | 0.731 |
| 814:d5:5d:UNG-SPY | 107 | 49 | +0.016 | -0.229 | -0.013 | +0.169 | 0.701 |

Seven candidates never traded: their 2018 fit found no threshold with 30 trades and gross above 0.

## Hit rate, beside always-buy and the random band (holdout, traded rows)

53.4% of 717 calls against always-buy 44.5% over the same days; random calls at the same buy share
have a mean of 52.5% and a 95% band of 49.7% to 55.2%. Inside the band. Beating always-buy here
says little: UNG rose on only 44.5% of these traded days, and the pick mostly sells.

## Read

Nothing survives under the prereg. The search had one traded year and its best setting sat at the
25th percentile of the shuffled grids' maxima, so the pick came out of noise by the bar's own
measure.

The holdout is the one figure in four families' worth of nulls that clears `gate.judge`: the frozen
6-10 day level, trading UNG next-day against a warm or cold tilt beyond about 1.5 sd, netted +1.026
over 717 calls at 0.001 a position-day, above 98% of its year-block shuffles. It shouldn't be read
as an edge. It was one of 47 tests and Holm leaves it at 1.0, and its own search failed. It also
sits on a short bias: the median tilt is warm, so a cold-buys rule mostly sells. The random band's
mean puts its buy share near 27% (inferred from the band, not measured from positions, which would
mean walking the holdout again). UNG lost 89% over the holdout (97.96 to 10.56), so short exposure
pays. Measured over the same 1,984 days, always-sell grosses +0.973 and nets -1.011. The pick
grossed +1.743 on 36% of the days, so its gain isn't all exposure. The year-block shuffle keeps each
year's sell share, which covers part of that. A fresh preregistered test on data after 2026-11-23,
with the sign and threshold fixed now, is the only clean way to check it; nothing here licenses a
product change.
