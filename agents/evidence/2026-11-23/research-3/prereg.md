# research-3 preregistration: UNG on CPC 6-10 and 8-14 day temperature outlooks

Written and committed 2026-11-23 before either source was pulled and before any feature or return
was computed. Ruled by the owner on 2026-11-23 (`agents/state/decisions.md`, the last two lines of
that day): "One more: gas on 6-14 day outlooks", then "Yes, CPC plus Nasdaq UNG (Recommended)".
The bar is research-1's (`agents/evidence/2026-11-23/research-1/prereg.md`) with research-2's
month-block rule for a short search span (`agents/evidence/2026-11-23/research-2/results.md`,
Deviations). Nothing below changes after the commit; a deviation found later is recorded in
`results.md` beside the figure it touches.

Read before writing this, and only this: the directory listing of
`https://ftp.cpc.ncep.noaa.gov/GIS/us_tempprcpfcst/` (file names, sizes and modification times,
kept in `data/raw/listings/`, logged in `requests.tsv`). It lists `610temp_YYYYMMDD.zip` and
`814temp_YYYYMMDD.zip` for every issue day from 2012-09-11 to 2026-11-23, about 4,975 a lead, with
modification times at about 19:00-20:40 UTC, which is 3 pm ET.

## Data

- **CPC outlooks.** One pull of `610temp_YYYYMMDD.zip` and `814temp_YYYYMMDD.zip` from that
  directory, issue dates 2015-12-01 to 2026-11-23 (the UNG request starts 2016-01-01; the extra
  month feeds the 5-day changes). These are CPC's official issued 6-10 and 8-14 day temperature
  outlooks as shapefiles: polygons with a category (above, below, near normal) and a probability.
  Raw zips sit in `data/raw/`, ignored by git. Every request is logged in `requests.tsv`.
- **UNG.** One GET of
  `https://api.nasdaq.com/api/quote/UNG/historical?assetclass=etf&fromdate=2016-01-01&todate=2026-11-23&limit=20000`
  with a generic desktop-browser User-Agent and no personal data. The body sits in `data/raw/`; the
  committed `data/ung_closes.csv` (date, close) is derived from it. Nasdaq's close is unadjusted
  for distributions; UNG pays none in practice, but a split would show as a jump. A close-to-close
  ratio above 2 or below 0.5 is treated as a split: every return spanning it is set missing, and
  it is reported.
- **SPY.** research-1's dev extract `s7_prices_extract.csv.gz` (sha256 90061d47...), copied, not
  committed, not re-queried. No dev SELECT is planned; the ceiling is 15, read-only.
- **Metros.** `src/weather_signal/seed/metros.csv` (sha256 ab4d681a...): 50 metros, each a point
  (`latitude`, `longitude` of its `point_place`) and a population `weight` (sum 1.0).
- No other external call.

## The outlook tilt

For each issue date `d` and lead `L` in {610, 814}:

- Each metro's point is located in the outlook's polygons (even-odd ray cast over every ring, in
  the shapefile's own coordinates, read as longitude and latitude). In several polygons, the one
  with the highest probability counts; in none, it is equal chances.
- From category and probability `p` (percent): above gives `P(a) = p`,
  `P(b) = max(66.67 - p, 3.33)`; below the mirror; near normal and equal chances give
  `P(a) = P(b)`. This is CPC's stated convention for the two categories it doesn't map.
- `tilt_L(d) = sum over metros of weight * (P(a) - P(b))`, in percentage points. A metro in both an
  above and a below polygon makes that `d` missing.
- An issue date is missing when its zip is absent, unreadable, or its listed modification time is
  later than 20:00 UTC on `d + 1` (after the decision below could have seen it).
- Committed: `data/cpc_tilt.csv` with `issue_date, lead, tilt` (`lead` 610 or 814).
- CPC's categories are against CPC's own normals of the time (1981-2010, then 1991-2020), fixed in
  the forecast as issued; no repo normal enters, and no scored year feeds anything fitted here
  except through the walk's own past-only refits.

## Features, timing and targets

- Features on the calendar series of issue dates: level `tilt_L(d)`; 1-day change
  `tilt_L(d) - tilt_L(d-1)`; 5-day change `tilt_L(d) - tilt_L(d-5)`. A missing term is missing.
- Timing: the outlook issued on calendar day `t-1` is traded at the close of session `t`, the first
  session after the issue day, at least a full day after issue. A missing `d = t-1` holds; there is
  no fallback to an older issue.
- Next-day: row on every session `t`, `x` from `d = t-1`, return close `t` to close `t+1`, cost
  0.001 per row held (research-1's `rd.daily_rows` with `kind = level` on the feature series).
- 5-day: row on the last session `t` of each ISO week, `x` from `d = t-1`, return close `t` to the
  close of the next week's last session, non-overlapping, cost 0.005 per row held (five
  position-days; a four-session week is still charged five).
- Excess: UNG's return minus SPY's over the same closes, one position, one cost.
- Also reported for every walk: net at 5 bps a side, 0.0005 per unit change of position.

## Model and walk

research-1's walk (`research/r1_walk.walk`) unchanged except for the sign: **cold tilt means buy**,
so `coef` is fixed at -1 (buy when `-x > t`, sell when `-x < -t`, else hold), for levels and
changes alike, and only the threshold is fitted. Refit at the first row of each calendar year on
every earlier row whose label was known by then, `t = k * sd(x)` with `k in {0, 0.25, 0.5, 1.0,
1.5}`, most gross return with at least 30 trades and gross above 0, else hold the year. The first
calendar year of every walk holds.

## Grid (one family, 24 candidates)

lead {610, 814} x feature {level, 1-day change, 5-day change} x hold {next-day, 5-day} x target
{UNG, UNG minus SPY}. Thresholds as above. Nothing else is searched.

## Windows

- Search: UNG's first session to the last row whose label is known before 2019-01-01. If Nasdaq
  returns UNG only from late 2016, as it did XLU, the search's first year holds and the second may
  too (fewer than 30 trades to fit); the trading n is stated in `results.md`.
- Holdout: 2019-01-01 to the last label, touched once, after the pick is frozen.

## The bar

- Net P&L at 0.001 per position-day (0.005 a 5-day row).
- 200 shuffles from `random.Random(0)`, rerunning all 24 walks per draw and keeping the best net.
  The search spans fewer than 8 calendar years, so blocks are calendar months, as research-2 drew
  them (`r1_walk.month_orders`, one draw shared by every candidate); with 8 or more, year blocks.
- The search passes only if its best candidate's net is above the 95th percentile of the 200
  shuffle maxima (`gate.percentile`) and above 0. Percentile: share of the maxima below the real
  best, times 100.
- Holdout: the best candidate frozen in `picks.json` (sha256 in `picks.sha256`) and committed
  before the holdout runs, walked across all rows with yearly refits, judged on the rows from
  2019-01-01 with `gate.judge` (200 year-block shuffles of its positions, above p95 and above 0).
- p for each test is `(1 + #{shuffles >= real}) / 201`: each candidate against its own 200 shuffle
  totals (24), and the holdout (1). Holm (`metro_holdout.holm`) across these 25 gives the family's
  Holm p, the adjusted holdout p. Holm across the 22 prior tests (raw p read from
  `research-2/holdout.json`, `raw_p`) plus these 25, 47 in all, gives the all-tests Holm p.
- The family survives only if the search passes, the holdout passes `gate.judge`, and both Holm p
  are below 0.05.
- Hit rate on the holdout's traded rows is reported only beside always-buy over the same rows and
  the random band (`metro_holdout.random_band`, same buy share).
- Every candidate is recorded, nulls included: n (rows with a label and a present `x`), trades,
  gross, net, 5-bps net, and `k` per refit. Also recorded: missing issue dates per lead, files
  excluded as late, and the share of metro-days in equal chances.

## Code

`src/weather_signal/research/r3_cpc.py` (shapefile read, point location, tilt) and `r3_study.py`
(stages `closes`, `tilt`, `search`, `holdout`), with tests in `tests/unit/test_r3_*.py`, reusing
`r1_walk`, `r1_data`, `r2_study.nasdaq_closes`, `signal/gate` and `metro_holdout`. The walk gains a
`coefs` argument whose default keeps research-1's and research-2's results unchanged.
