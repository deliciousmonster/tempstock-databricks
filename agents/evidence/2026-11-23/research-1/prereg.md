# research-1 preregistration

Written and committed 2026-11-23 before any data was read or any model fitted. Lane agreed with the
Workato Lead and ruled by the owner on 2026-11-23 (`agents/state/decisions.md`, last line of that
day). Nothing below changes after the commit; a deviation found later is recorded as a deviation
in `results.md`, beside the figure it touches.

## Data

- Dev, read-only, warehouse `5614ef5d495acf76`, profile `weather-signal`, SELECT only, at most 30
  statements, every one logged in `statements.json` and `queries.sql`:
  `dev_signals.temp_index_daily` (the population-weighted ERA5 index, 1961 on),
  `dev_signals.normals` (period 1961-1990), `dev_signals.forecast_index` at `lead_days = 6`
  (Previous Runs, 2021-03 on, a known gap 2024-01-10..23), `dev_daily.prices_daily` for WMT, SPY
  and XLP.
- External, owner-approved, saved under `data/` here: one Yahoo daily chart pull for XLU (the URL
  the repo's `sources.YAHOO` names, 1998-12-01 to today); WMT quarterly earnings release dates from
  SEC EDGAR 8-K filings (and Walmart's own release pages only if EDGAR leaves a gap). The Yahoo body
  is gitignored; only a derived `xlu_closes.csv` (date, close) is committed. No other external call.
- Prices are Yahoo/Alpha Vantage `close` as the repo holds them (split-adjusted, not dividend
  adjusted); XLU uses Yahoo's `close` on the same basis.

## Features

- Anomaly `a(d) = index_c(d) - normal_c(dayofyear(d))`, normals as dev holds them (1961-1990, Spark
  day-of-year keying; Dec 31 of a leap year has no normal and is missing). The normals end before
  every scored row, and no scored year feeds them.
- Degree days `DD(T) = |T - 18.333|` (HDD + CDD at 65 F on the daily mean index). Surprise
  `S(d) = DD(index_c(d)) - DD(f6(d))`, where `f6(d)` is the lead-6 forecast index for day `d`
  (null or quarantined is missing). Both are GMT days.
- Daily row for session `t`: weather of calendar day `t-1`. Level `a(t-1)`; change `a(t-1) - a(t-2)`;
  surprise `S(t-1)`.
- Weekly row for the last session `t` of each ISO week: the window is the 7 calendar days ending
  `t-1`. Level is the window's mean `a`; change is that mean minus the previous 7 days' mean;
  surprise is the window's mean `S`. A window with any day missing is missing.
- Timing assumption, stated: a decision at close `t` uses weather through day `t-1`. That day is
  observable by then from station data, but not from the pipeline's ERA5 feed (known at date + 8
  days). A pass here is a market-reaction finding; trading it needs a same-day realized source.

## Targets and costs

- Next-day: close `t` to close `t+1`, cost 0.001 per row held (one position-day).
- Weekly (A's "5-day" and B's and C's "weekly"): close of week `w`'s last session to close of week
  `w+1`'s last session, non-overlapping, cost 0.005 per row held (five position-days; a four-session
  holiday week is still charged five).
- Excess over SPY: the XLU return minus SPY's over the same closes (one cost, as one position).
- D, earnings reaction: close of the session before release date `R` to close of `R` (Walmart
  releases before the open; if `R` is not a session, the next session), cost 0.001.
- Also reported for every walk: net at 5 bps a side, 0.0005 per unit change of position between
  consecutive rows (entry and exit both charged; D's events are each a separate round trip).

## Model and walk (every candidate)

The rule mirrors `signal/backtest_fit` (`threshold_wf` v2): score `s = coef * x`; buy when `s > t`,
sell when `s < -t`, else hold. Refit at the first row of each calendar year on every earlier row
whose label was known by that row's decision close and whose `x` is present, choosing
`coef in {+1, -1}` and `t = k * sd(x of those rows)`, `k in {0, 0.25, 0.5, 1.0, 1.5}`, for the most
gross return, with at least `MIN_TRADES` trades and gross above 0; otherwise hold that year.
`MIN_TRADES` is 30 for daily and weekly rows, 8 for D. The threshold is scaled by the training sd
(not the fixed 0.5-3 C grid) because the features differ in scale; the sd uses past rows only.
A missing `x` holds. The first calendar year of every walk holds (nothing earlier to fit).

## Families and grids

| Family | Window searched | Candidates (x, target) | Count |
|---|---|---|---|
| A, utilities on degree-day surprise | first lead-6 row (2021-03) to the last label; the whole span lies after 2019-01-01, so this one run is also A's holdout touch | daily `S(t-1)` on XLU next-day and XLU-SPY next-day; weekly mean `S` on XLU weekly and XLU-SPY weekly | 4 |
| B, utilities on anomaly level and change | 1999-01-01 to 2018-12-31 | daily level, daily change on XLU next-day and XLU-SPY next-day; weekly level, weekly change on XLU weekly and XLU-SPY weekly | 8 |
| C, WMT weekly | 1991-01-01 to 2018-12-31 | weekly level, weekly change on WMT weekly (raw) | 2 |
| D, WMT earnings-day reaction | first release date to 2018-12-31 | `x` = mean anomaly over the three calendar months ending at the last month-end before `R`; pooled over all releases, and separately for each release season (quarter ending Jan, Apr, Jul, Oct), each on WMT's raw reaction | 5 |

Out of scope (Workato's): next-day and 5-day WMT signals, WMT excess over XLP or SPY. A's n is
short: about 4.7 years of rows from 2021-03, of which the first calendar year holds; the n is stated
in `results.md`.

D also reports, descriptively and outside the tests, the sign and n of the in-window correlation
between `x` and the reaction for each season.

## The bar (shared with Workato)

- Walk-forward fit as above; net P&L at 0.001 per position-day.
- 200 year-block shuffles, drawn as `signal/gate.shuffle_totals` draws them (`random.Random(0)`,
  one shuffle of the calendar-year block order per draw). Each shuffle reorders the year blocks of
  every candidate's `x` (missing values travel with them) against the unchanged returns and reruns
  the family's whole grid, walk included, keeping the best candidate's net total.
- The family's search passes only when its best candidate's net total is above the 95th percentile
  of the 200 shuffle maxima (`gate.percentile`, linear) and above 0. Percentile reported: share of
  the 200 maxima below the real best, times 100.
- Holdout, 2019-01-01 to the last label, touched once at the end, for every family whatever its
  search said: the best candidate of B, C and D, frozen (its spec hashed in `picks.json` before the
  holdout runs), walked forward across the holdout with yearly refits on all labels known by then.
  It is judged with `gate.judge` on the holdout rows (200 year-block shuffles of its positions,
  above p95 and above 0), with `p = (1 + #{shuffle totals >= real}) / 201`.
- Every test, one p each, `p = (1 + #{shuffles >= real}) / 201`: each candidate's net total against
  its own 200 shuffle totals in its family's searched window (4 + 8 + 2 + 5 = 19), and the holdout
  test of B, C and D (3). Holm over all 22 (`research/metro_holdout.holm`).
- A family's Holm p: A, the smallest Holm-adjusted p among its candidates; B, C, D, the Holm-adjusted
  holdout p.
- A family survives only if its search passes the bar, its holdout passes `gate.judge` (A: the
  search is the holdout), and its Holm p is below 0.05.
- Hit rate is reported only beside always-buy over the same rows and the random band
  (`metro_holdout.random_band`, same buy share).
- Every candidate is recorded, nulls included, with n (rows with a label and a present `x`), trades,
  gross, net, 5-bps net, coef and k per refit.

## Code

`src/weather_signal/research/r1_*.py`, with unit tests in `tests/unit/test_r1_*.py`, reusing
`signal/gate` (cost, shuffle draw, percentile, judge) and `research/metro_holdout` (holm, random
band). The vectorised walk is tested equal to `signal/backtest_fit.fit` on the fixed grid.
