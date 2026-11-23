# research-2 results: families A and B on XLU

Measured 2026-11-23 under research-1's preregistration,
`agents/evidence/2026-11-23/research-1/prereg.md` (commit fbac8ab), which is not repeated here.
Families A and B were preregistered there and couldn't run because Yahoo refused TLS from this Mac.
The owner ruled on 2026-11-23: "Yes, Nasdaq, evidence only (Recommended)". Code, closes, the search
and B's frozen pick were committed in 6277e74 before B's holdout ran; the holdout ran once
(`holdout.log`, 09:21 MST). Commands, from the worktree root:

    uv run --extra agent python -m weather_signal.research.r2_study closes  --dir agents/evidence/2026-11-23/research-2
    uv run --extra agent python -m weather_signal.research.r2_study search  --dir agents/evidence/2026-11-23/research-2
    uv run --extra agent python -m weather_signal.research.r2_study holdout --dir agents/evidence/2026-11-23/research-2 --r1 agents/evidence/2026-11-23/research-1

Outputs: `search.json` (every candidate, refits, its 200 shuffle totals' p95 and p), `picks.json`
with `picks.sha256` (4cb049b2...), `holdout.json` (B's holdout walk, all 22 raw and Holm p,
verdicts).

## Data

- XLU: one GET at 09:16 MST to
  `https://api.nasdaq.com/api/quote/XLU/historical?assetclass=etf&fromdate=1999-01-01&todate=2026-11-23&limit=20000`,
  with a generic desktop-browser User-Agent and no personal data. HTTP 200, 267,746 bytes, sha256
  6cee4799...3881. The body sits in `data/raw/`, ignored by git; `data/xlu_closes.csv` (date, close)
  is derived from it by the `closes` stage and committed. No other external call.
- First date returned: **2016-11-21**, not 1998-12. Nasdaq gave 2,514 sessions to 2026-11-20 whatever
  the `fromdate`; `totalRecords` in the body is 2,514.
- The closes are **unadjusted for dividends**: Nasdaq's "Close/Last" is the traded close (read from
  the field, not measured). They do look split-adjusted. Levels run 23.39 (2016-11-21) to 42.69
  (2026-11-20), about half the prices XLU traded at over that span as I remember them, which points to
  a back-applied 2:1 split; that comes from memory and isn't checked against a second source. Measured:
  no day-to-day move above 8% outside 2020-03-12..26, so no unadjusted split sits inside the series.
  This is the same basis as the prereg (split-adjusted, not dividend-adjusted).
- Dev: **no SELECT run**. The index, normals, lead-6 forecast and SPY extracts are research-1's, taken
  from its data folder (pulled 08:50 MST today) and ignored here as there: sha256 `s2_normals` 0e6b053c,
  `s5_index_extract` 9c11586b, `s6_forecast6_extract` 82e4c213, `s7_prices_extract` 90061d47. SPY
  runs 1993-01-29 to 2026-11-20.

## Deviations from the plan

- XLU starts 2016-11-21. The prereg's split is kept, as the brief says: B searches 1999-01-01 to
  2018-12-31, which here is 2016-11-21 to 2018-12-31. Its first calendar year (2016) holds, and 2017
  holds too, since 28 daily (6 weekly) training rows are short of 30 trades. **B's development walk
  trades only in 2018.** n below.
- Month-block shuffles replace year blocks for the search, as the Workato commodity lane did
  (`workato/agents/evidence/2026-11-23/research-commod/PREREGISTRATION.md`), because both families
  span fewer than 8 calendar years: A 2021-2026 (6), B 2016-2018 (3). A block is the rows of one
  calendar month; each draw permutes each calendar month's blocks among the years that have it
  (`random.Random(0)`, months 1 to 12 in order per draw), and row j of a block takes the `x` of row j
  of its source block, wrapping when that block is shorter (missing `x` travels). One draw is shared
  by every candidate in the family, and the whole grid is rewalked per draw. In B most months have
  only two years (2017, 2018) to swap, so B's null is coarse. B's holdout keeps `gate.judge` and its
  year blocks (2019-2026, 8 years), unchanged from the prereg.
- A's window now starts at each candidate's first present `x`, which is what the prereg's "first
  lead-6 row (2021-03)" says. research-1's `window()` kept A's rows from the start of the price
  history, so a shuffle could swap empty pre-2021 blocks into 2021 on. Fixed with
  `test_window_a_starts_at_the_first_lead6_row`, which fails on `main` and passes here. C and D are
  untouched: research-1's search, rerun into scratch with this branch's code, gives byte-identical
  `search.json` (bar the new `blocks` field) and `picks.json`.
- Holm covers all 22 preregistered tests. research-1's 9 raw p are read from its `search.json` and
  `holdout.json` (read, not rerun); research-2's 13 (A 4, B 8, B's holdout 1) are measured here.

## One row per family

Net is the walk's net P&L summed over rows (returns as fractions), at 0.001 per position-day (a
held week is 0.005). "5 bps" is the same walk at 0.0005 per unit change of position. A's search is
its holdout: its window lies wholly after 2019-01-01.

| Family | n (search) | Search walk: best candidate, trades, gross, net, 5 bps | Shuffle max p95 | Percentile | n (holdout) | Holdout: trades, gross, net vs p95, 5 bps, percentile | Holm p | Verdict |
|---|---|---|---|---|---|---|---|---|
| A, XLU on degree-day surprise, 2021-03-30 to 2026-11-19 | 1,401 days | daily surprise on XLU-SPY; 992; +0.095; **-0.897**; -0.173 | -0.315 | 16.0 | (search is holdout) | | 1.0 | fails |
| B, XLU on anomaly level and change, 2016-11-21 to 2018-12-28 | 529 days | daily change on XLU; 52; +0.086; **+0.034**; +0.047 | +0.156 | 72.5 | 1,982 days | 1,251; +0.343; **-0.908** vs -0.583; -0.271; 79.5 | 1.0 | fails |

Family p from the search (share of the 200 shuffle maxima at or above the best, counting the real
run): A 0.841, B 0.279. B's holdout p 0.209. With all 22 tests, C's and D's Holm p stay 1.0.

## Every candidate (search window), nulls included

| Candidate | n | Rows | First | Last | Trades | Gross | Net | 5 bps | Own shuffle p95 | p | Holm p (22) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A daily surprise, XLU | 1,401 | 1,419 | 2021-03-30 | 2026-11-19 | 830 | -0.441 | -1.271 | -0.702 | -0.499 | 0.821 | 1.0 |
| A daily surprise, XLU-SPY | 1,401 | 1,419 | 2021-03-30 | 2026-11-19 | 992 | +0.095 | -0.897 | -0.173 | -0.367 | 0.587 | 1.0 |
| A weekly surprise, XLU | 289 | 293 | 2021-04-09 | 2026-11-13 | 176 | -0.112 | -0.992 | -0.161 | -0.479 | 0.512 | 1.0 |
| A weekly surprise, XLU-SPY | 289 | 293 | 2021-04-09 | 2026-11-13 | 173 | -0.796 | -1.661 | -0.844 | -0.668 | 0.896 | 1.0 |
| B daily level, XLU | 529 | 529 | 2016-11-21 | 2018-12-28 | 250 | -0.054 | -0.304 | -0.084 | -0.044 | 0.657 | 1.0 |
| B daily level, XLU-SPY | 529 | 529 | 2016-11-21 | 2018-12-28 | 167 | +0.069 | -0.098 | +0.028 | +0.029 | 0.274 | 1.0 |
| B daily change, XLU | 529 | 529 | 2016-11-21 | 2018-12-28 | 52 | +0.086 | +0.034 | +0.047 | -0.020 | 0.025 | 0.547 |
| B daily change, XLU-SPY | 529 | 529 | 2016-11-21 | 2018-12-28 | 124 | -0.040 | -0.164 | -0.122 | -0.110 | 0.100 | 1.0 |
| B weekly level, XLU | 109 | 109 | 2016-11-25 | 2018-12-21 | 51 | +0.058 | -0.197 | +0.044 | -0.021 | 0.711 | 1.0 |
| B weekly level, XLU-SPY | 109 | 109 | 2016-11-25 | 2018-12-21 | 37 | -0.024 | -0.209 | -0.037 | -0.078 | 0.383 | 1.0 |
| B weekly change, XLU | 109 | 109 | 2016-11-25 | 2018-12-21 | 29 | +0.001 | -0.144 | -0.024 | +0.148 | 0.532 | 1.0 |
| B weekly change, XLU-SPY | 109 | 109 | 2016-11-25 | 2018-12-21 | 51 | +0.003 | -0.252 | -0.027 | +0.001 | 0.557 | 1.0 |

n is rows with a label and a present `x`; rows include missing-`x` rows, which hold (the 2024-01-10..23
forecast gap among them for A). Refits per year are in `search.json`.

## Hit rate, beside always-buy and the random band (B's holdout, traded rows)

B: 49.5% of 1,251 calls against always-buy 52.4% over the same days; random calls at the same buy
share have a mean of 49.2% and a 95% band of 46.4% to 51.9%. Inside the band, below always-buy.
A's hit rate isn't reported: its search records don't keep positions, and recomputing them would
walk the 2019-on rows a second time.

## Read

Nothing survives. A fails its search bar (the search is its holdout) and Holm; B fails its search
bar, its holdout and Holm. Across all 22 preregistered tests the smallest Holm p is 0.547.

A loses at every cost and in every form. Its best candidate, the daily surprise on XLU over SPY,
sits at the 16th percentile of the month-block shuffle maxima: real surprise timing did worse than
most draws of shuffled surprise. Its refits flip and wander (thresholds from 0 to 1.1, coef mostly -1),
which is what a fit on noise does.

B's one candidate with a small p, the daily change on XLU (own p 0.025), came from a single traded
year: 52 trades in 2018 off a fit on 2017 alone. Holm takes it to 0.547 and the family bar to the
72.5th percentile. Walked forward from 2019 with the same rule, it kept coef -1 every year and lost
0.908 net on 1,251 calls; at 5 bps a side it still loses 0.271. Its gross of +0.343 over eight years
paid for about a quarter of its 1.251 in costs at 0.001 a position-day.

A and B are tested and null, with the caveat that B's development has two years of usable XLU
rows where the prereg planned twenty.
