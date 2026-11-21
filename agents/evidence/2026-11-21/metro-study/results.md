# Metro study on WMT, rerun on the rebuilt dev (2026-11-21)

TASK-037, REQ-014. Measured 2026-11-21 between 1:44 pm and 2:50 pm MST at main `18b9040`, with
`src/weather_signal/research/metro_study.py` unchanged, against dev as proof-3 rebuilt it (ERA5
1961-2026, 1961-1990 normals). The first run, on CDW, is
`agents/evidence/2026-11-18/metro-analysis/report.md`; it is the before column below. Every figure
here was measured unless marked expected.

## Verdict

No metro and no combination of metros carries a signal on WMT that survives. The real search
scored below the median placebo in every correlation family: the best single metro came out at |r| 0.069, where
59% of the 200 placebo searches scored as high or higher, and the best triple at 0.078, where 67%
did. Every metro's Holm-adjusted share is 1.00. On the 2013-2026 holdout, every one of the 12
frozen picks hit inside its random band, no correlation's 95% interval excludes zero, and the
smallest Holm-adjusted p is 0.47 (Chicago). The owner's New York + Miami + Arkansas combination
(Memphis stands in for Arkansas) hit 50.2% against an always-buy 49.2% and a random band of
48.1-51.4%, with r = +0.014 (-0.049 to +0.071) and Holm p 1.00.

The CDW conclusion holds on WMT with a longer training span, a holdout more than twice as long and
30-year normals. On WMT the in-sample correlation search fits less than the median placebo, where
on CDW it fitted about what placebos did.

## Before and after

| | Before: CDW, 2026-11-18 | After: WMT, 2026-11-21 |
|---|---|---|
| Stock, benchmarks | CDW against SPY and XLK | WMT against SPY and XLP |
| Normals | per metro, 1991-2007, 17 years | per metro, 1961-1990, 30 years for every metro |
| Training | 2013-07-03..2020-12-23, 1,884 rows | 1998-12-22..2012-12-21, 3,523 rows |
| Holdout | 2021-01-04..2026-11-10, 1,471 rows | 2013-01-02..2026-11-13, 3,489 rows |
| Best single metro, share of null at or above | 0.114, 0.179 | 0.069, 0.592 |
| Best triple, share of null at or above | 0.115, 0.428 | 0.078, 0.662 |
| LASSO | kept no metro; CV R² -0.0015, share 0.811 | kept 5 at coefficients under 0.0003; CV R² -0.00015, share 0.100 |
| Picks inside their random band | 11 of 11 tested | 12 of 12 |
| Smallest Holm p, holdout | 0.58 | 0.47 |
| Owner's combination, holdout | 51.0% vs always-buy 53.8%, r +0.003 | 50.2% vs always-buy 49.2%, r +0.014 |
| Picks file sha256 | `0a9dfe7a...95c0fc` | `922dfadc025144785d95fb710bc6b420d772a351db2bcb6c846610536aec0703` |

The LASSO is the one row that moved toward the hypothesis: 10% of placebos beat its CV R², against
81% on CDW. Its CV R² is still below zero, so the model predicts worse out of fold than the training
mean does, and in the holdout it hit 51.0% against a random band of 48.6-51.8% with Holm p 1.00.

## Data

- Read from dev with six read-only statements on warehouse `5614ef5d495acf76`, profile
  `weather-signal`; `queries.sql` holds the five texts, `statements.json` each execution with its
  statement id. Nothing on dev was written.
- `s1_weather_coverage.json`: `dev_daily.weather_observed_daily` holds 50 metros x 24,060 days,
  1961-01-01 to 2026-11-15, 1,203,000 rows, no null `t_mean`; 547,850 rows fall before 1991.
- `s2_prices_coverage.json`: WMT 9,038 closes from 1991-01-02, SPY 8,512 from 1993-01-29, XLP
  7,022 from 1998-12-22, each to 2026-11-20, no null close.
- `s3_normals_period.json`: `dev_signals.normals` reads one period, 1961-1990, 366 days valued. The
  study builds its own per-metro normals from the same rows (dates before 1991-01-01), so the two
  windows agree.
- The extracts (`weather_*.csv.gz`, `prices_*.csv.gz`, split at 2013-01-01) stayed in the lane's
  scratch directory and are not committed; s4 and s5 rebuild them.

## Method

Unchanged from the CDW run, whose report gives it in full: day-of-year anomalies against each
metro's smoothed normal, six targets (WMT's 1-day and 5-day return, and WMT minus SPY and minus XLP
over both, beta 1), lags 0-5 of the level and its one-day change, a screen of 3,600 tests, every
pair and triple (749,700 tests), a LASSO on WMT over SPY next-day return chosen by 5-fold
contiguous-block CV, and the whole search rerun on 200 circular-shift placebos (seed 0). Twelve
picks frozen to `picks.json` before the holdout stage ran, which refuses a file whose hash differs.

The windows were fixed in `metro_study.py` before any WMT data was read: training starts at XLP's
first session, the normals cutoff is the project's `HISTORY_START` (1991-01-01), and the holdout
runs from 2013-01-01. The last training session is 2012-12-21 because the 5-day targets need a
close within the window; the last holdout session is 2026-11-13 for the same reason.

## Null distribution (training, 200 placebo searches)

| Family | Real best | Null median | Null 95th | Null max | Share of null at or above |
|---|---|---|---|---|---|
| screen | 0.0686 | 0.0708 | 0.0949 | 0.1164 | 0.592 |
| size2 | 0.0771 | 0.0794 | 0.1075 | 0.1299 | 0.572 |
| size3 | 0.0777 | 0.0829 | 0.1083 | 0.1341 | 0.662 |
| combo | 0.0777 | 0.0829 | 0.1092 | 0.1341 | 0.667 |
| lasso CV R2 | -0.00015 | -0.00076 | 0.00019 | 0.00212 | 0.100 |

The per-metro table (all 50, with each one's best specification, null share and Holm) is in
`tables.md` and `per_metro.csv`. The lowest per-metro null shares are San Francisco 0.060, Chicago
0.075 and San Diego 0.075; with 50 metros, about 3 at or under 0.075 is what chance gives (expected,
not measured). Six of the top ten single-metro specifications are a lag-1 or lag-2 one-day change
against WMT's own next-day return, with a negative sign, in neighbouring Northeast and Midwest
metros (Chicago, Detroit, Hartford, Philadelphia, Cleveland, New York): one cold-snap pattern
counted many times.

## Top combinations (training)

The top combinations are San Francisco, San Diego and Phoenix against WMT minus SPY over five days
at lag 0 (|r| 0.072-0.078), with Boston or Hartford plus Miami on the 5-day return at lag 2 next;
`top_combos.csv` and `tables.md` list them.

## Holdout (2013-01-02..2026-11-13, frozen picks only)

| Pick | Family | Metros | Kind, lag | Target | Train | Hit | Always-buy | Random band | Corr | 95% CI | p (shift) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P01 | screen | Chicago | change, 2 | stock_1d | -0.0686 | 0.502 | 0.526 | 0.482-0.515 | -0.0311 | -0.069 to +0.005 | 0.039 | 0.474 |
| P02 | screen | San Francisco | level, 5 | xs_spy_5d | -0.0670 | 0.497 | 0.492 | 0.489-0.518 | -0.0123 | -0.072 to +0.033 | 0.322 | 1.000 |
| P03 | screen | San Diego | level, 0 | xs_spy_5d | -0.0653 | 0.505 | 0.492 | 0.488-0.518 | -0.0154 | -0.076 to +0.037 | 0.288 | 1.000 |
| P04 | screen | Detroit | change, 2 | stock_1d | -0.0625 | 0.500 | 0.526 | 0.482-0.515 | -0.0260 | -0.066 to +0.011 | 0.063 | 0.698 |
| P05 | screen | Hartford | change, 1 | stock_1d | -0.0609 | 0.498 | 0.526 | 0.482-0.516 | -0.0156 | -0.053 to +0.020 | 0.184 | 1.000 |
| P06 | combo | Phoenix + San Diego + San Francisco | level, 0 | xs_spy_5d | -0.0777 | 0.505 | 0.492 | 0.486-0.518 | -0.0046 | -0.061 to +0.043 | 0.422 | 1.000 |
| P07 | combo | San Diego + San Francisco | level, 0 | xs_spy_5d | -0.0771 | 0.504 | 0.492 | 0.489-0.518 | -0.0066 | -0.069 to +0.042 | 0.379 | 1.000 |
| P08 | combo | Los Angeles + Phoenix + San Francisco | level, 0 | xs_spy_5d | -0.0725 | 0.504 | 0.492 | 0.487-0.518 | -0.0023 | -0.061 to +0.047 | 0.448 | 1.000 |
| P09 | combo | Phoenix + San Francisco | level, 0 | xs_spy_5d | -0.0719 | 0.503 | 0.492 | 0.486-0.517 | +0.0031 | -0.049 to +0.048 | 0.534 | 1.000 |
| P10 | combo | Charlotte + Phoenix + San Diego | level, 0 | xs_xlp_5d | -0.0716 | 0.494 | 0.529 | 0.476-0.509 | -0.0130 | -0.067 to +0.038 | 0.307 | 1.000 |
| P11 | lasso | LASSO (Riverside, San Diego, Baltimore, Miami, Virginia Beach) | | xs_spy_1d | -0.0001 | 0.510 | 0.486 | 0.486-0.518 | +0.0070 | -0.028 to +0.043 | 0.321 | 1.000 |
| P12 | owner | New York + Miami + Memphis | level, 2 | xs_spy_5d | +0.0561 | 0.502 | 0.492 | 0.481-0.514 | +0.0135 | -0.049 to +0.071 | 0.308 | 1.000 |

- Hit rate: every pick falls inside its random band. The three next-day picks (Chicago, Detroit,
  Hartford) sit 2.4 to 2.8 points under always-buy, which on that target is 52.6% because WMT rose
  over 2013-2026.
- Correlation: the two Midwest change picks kept their training sign, Chicago at raw p 0.039 and
  Detroit at 0.063, and the interval of each includes zero. After Holm across 12 picks the smallest
  is 0.47. These two are the same cold-snap pattern, so they do not corroborate each other. Every
  combination pick fell to |r| 0.013 or less.
- The owner's combination was chosen in training at r = +0.056 (level, lag 2, WMT minus SPY over
  five days); the holdout kept the sign at +0.014 and lost the size.

## What this does not cover

- The same gaps as the CDW run: nonlinear or thresholded rules, forecasts rather than observations,
  four or more metros, and a fitted beta. Each would need the same null.
- At lag 0 the holdout uses observed weather a trading system would not have had on the day, which
  is generous to the hypothesis.
- The training span uses observed ERA5 only; no forecast archive reaches before 2021-03-24.

## Files

- `run_sql.py`: the read-only runner. The first run crashed on the CSV header in chunk 0 and the
  second on a cut download, so s4 executed twice; the kept result was re-read by statement id with
  fresh links and its row count checked against the manifest. Six statements in all.
- `search.json`, `per_metro.csv`, `top_combos.csv`, `picks.json` (+ `picks.sha256`), `holdout.json`,
  `search.log`: the study's own output.
- `tables.py` writes `tables.md` from those files; the tables above are copied from it.

## Reproduce

    UV_PROJECT_ENVIRONMENT=<repo>/.venv uv run --no-sync python agents/evidence/2026-11-21/metro-study/run_sql.py <dir> s4_weather_extract s5_prices_extract
    uv run python -m weather_signal.research.metro_study search --out <dir> --null 200   # 65 min here
    uv run python -m weather_signal.research.metro_study holdout --out <dir>
