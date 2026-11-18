# Metro study: does any metro, or combination of metros, predict CDW?

2026-11-18. Branch `analysis` of weather-signal (off `ui` 1c0499d), code in
`src/weather_signal/analysis/metro_*.py`. Every number below was measured on the dev tables
unless marked expected. Raw output is beside this file: `search.json`, `per_metro.csv`,
`top_combos.csv`, `picks.json` (+ `.sha256`), `holdout.json`.

## Verdict

No metro and no combination of metros carries a signal that survives. The best in-sample
correlation from searching every metro, pair and triple came out where 200 placebo searches on
time-shifted returns land (the triple search scored 0.115; 44% of placebos scored as high or
higher). The LASSO kept no metro. On the 2021-2026 holdout none of the frozen picks beat its
random band on hit rate, none beat always-buy by more than noise, every correlation's 95% interval
crosses zero, and the smallest Holm-adjusted p is 0.58. The owner's New York + Miami + Arkansas
combination (Memphis standing in for Arkansas) scored 51.0% against an always-buy 53.8% on its
target, with a correlation of +0.003. It's the national index's result again, metro by metro.

Metros that carry signal: none. Four metros (San Francisco, Boston, Providence, Hartford) had a
per-metro placebo share under 0.06 in training, which is what about 3 of 50 do by chance at that
level; after Holm across the 50 metros every one is 1.00, and the four that went to the holdout as
picks showed nothing there.

## Data

- Weather: `workspace.dev_silver.weather_observed_daily` (ERA5 daily mean temperature per metro,
  one row per metro and day, 50 metros, 1991-2007 and 2013-06-27 to 2026-11-10). Prices:
  `workspace.dev_silver.prices_daily` closes for CDW, SPY and XLK, 2013-06-27 to 2026-11-17. Read
  with two SELECTs over Databricks Connect, profile `weather-signal`; nothing was written to the
  workspace.
- Arkansas: no Arkansas city is in our 50-metro list (neither Little Rock nor Fayetteville). The
  only metro that reaches into the state is Memphis (TN-MS-AR), so it stands in.

## Method

1. **Anomalies.** Each metro's daily anomaly is its mean temperature minus its own day-of-year
   normal: the 1991-2007 mean for that day, smoothed over a 15-day circular window, Feb 29 folded
   onto Feb 28. Only data dated before 2013-06-27, the start of the training window, goes into it;
   it rests on 17 years for every metro (measured). The holdout uses the same normal, so a frozen
   threshold means there what it meant in training.
2. **Targets.** From session close t: CDW's 1-day and 5-day return, and CDW minus SPY and CDW minus
   XLK over the same horizons (beta taken as 1, no fit). Six targets.
3. **Features.** The anomaly on the calendar day 0-5 days before the session (level), and its
   one-day change. Lag 0 uses the day's own observed weather, which ERA5 does not publish until
   about five days later; it stands in for a perfect forecast and is generous to the hypothesis.
4. **Split.** Search and fit on sessions 2013-07-03..2020-12-23 (1,884 rows; the first days lack
   lagged weather, and 5-day targets stop where the next close would fall in 2021). Holdout
   2021-01-04..2026-11-10 (1,471 rows; ends where ERA5 ends). The extract wrote training and holdout
   to separate files and the search stage opens only the training ones.
5. **Search, training only.** Score is |Pearson correlation|.
   - Screen: 50 metros x 2 kinds x 6 lags x 6 targets = 3,600 tests.
   - Every pair (1,225) and triple (19,600) as the equal-weight mean of level anomalies, x 6 lags x
     6 targets = 749,700 tests.
   - LASSO on CDW-over-SPY next-day return, 300 columns (50 metros x lags 0-5, levels), penalty
     chosen by 5-fold contiguous-block cross-validation over 12 values; score is out-of-fold R².
6. **Null.** The whole search, screen, pairs, triples and LASSO with its cross-validation, rerun on
   200 placebos. Each placebo rotates all six target series together by one random offset of 30 to
   1,854 rows, which keeps each series' autocorrelation (including the overlap in 5-day returns)
   and breaks its alignment with the weather.
7. **Frozen picks.** The top 5 distinct metros from the screen, the top 5 combinations, the LASSO
   model, and the owner's combination at its best lag and target in training: 12 picks, each with
   its sign and a threshold (the training median of the feature). Written to `picks.json`, sha256
   `0a9dfe7a786696722336f6b86d2c4cf4d81bda28408c1286d882027de195c0fc`, before the holdout stage ran;
   that stage refuses a file whose hash differs.
8. **Holdout.** Each pick buys when sign x (feature - threshold) > 0 and sells otherwise. Hit rate
   against the sign of its target; always-buy; a random band (2.5-97.5 percentiles of 1,000 random
   call sequences at the pick's buy share); the correlation with a 95% moving-block bootstrap
   interval (blocks of 20 rows, 2,000 draws); a one-sided p in the frozen direction from 2,000
   circular shifts of the holdout target; Holm across the picks tested.

## Null distribution (training, 200 placebo searches)

Share of null at or above counts the real run as one of the 201.

| Family | Real best | Null median | Null 95th | Null max | Share of null at or above |
|---|---|---|---|---|---|
| screen | 0.1137 | 0.0949 | 0.1294 | 0.1561 | 0.179 |
| size2 | 0.1100 | 0.1058 | 0.1405 | 0.1654 | 0.443 |
| size3 | 0.1154 | 0.1118 | 0.1482 | 0.1770 | 0.428 |
| combo | 0.1154 | 0.1119 | 0.1482 | 0.1770 | 0.438 |
| lasso CV R2 | -0.00153 | -0.00075 | 0.00200 | 0.00647 | 0.811 |

Null percentiles (5/25/50/75/95): screen 0.072/0.085/0.095/0.108/0.129; triples
0.086/0.099/0.112/0.125/0.148; LASSO CV R² -0.0031/-0.0013/-0.0008/-0.0001/+0.0020. Searching
20,825 subsets on shuffled data finds |r| near 0.11 as a matter of course; the real data found
0.115. At its best penalty the real LASSO zeroes every coefficient. A quarter of placebo LASSOs (24%)
did better than that, so it isn't even an unlucky draw.

## Per-metro results (training, sorted by in-sample score)

Best |r| is each metro's maximum over 2 kinds x 6 lags x 6 targets (72 tests). Null share compares
it with the same metro's maximum in each placebo search; Holm adjusts across the 50 metros. The
`xs_spy_1d lag 0` column is one fixed specification for every metro, with no selection.

| # | Metro | Best abs corr | Sign | Kind | Lag | Target | xs_spy_1d lag 0 | Null share | Holm |
|---|---|---|---|---|---|---|---|---|---|
| 1 | San Francisco | 0.1137 | + | level | 5 | xs_xlk_5d | +0.0347 | 0.030 | 1.00 |
| 2 | Boston | 0.1059 | - | level | 0 | xs_xlk_5d | -0.0423 | 0.025 | 1.00 |
| 3 | Providence | 0.1035 | - | level | 0 | xs_xlk_5d | -0.0412 | 0.040 | 1.00 |
| 4 | Hartford | 0.0976 | - | level | 0 | xs_xlk_5d | -0.0402 | 0.055 | 1.00 |
| 5 | New York | 0.0815 | - | level | 0 | xs_xlk_5d | -0.0326 | 0.124 | 1.00 |
| 6 | Portland | 0.0801 | - | level | 3 | xs_spy_5d | +0.0254 | 0.100 | 1.00 |
| 7 | Jacksonville | 0.0785 | - | change | 2 | cdw_1d | -0.0323 | 0.119 | 1.00 |
| 8 | Orlando | 0.0767 | - | level | 0 | xs_spy_5d | -0.0335 | 0.169 | 1.00 |
| 9 | Denver | 0.0729 | + | level | 0 | cdw_1d | +0.0534 | 0.294 | 1.00 |
| 10 | Virginia Beach | 0.0725 | - | level | 0 | xs_xlk_5d | -0.0224 | 0.244 | 1.00 |
| 11 | Tampa | 0.0721 | - | level | 0 | xs_spy_5d | -0.0367 | 0.224 | 1.00 |
| 12 | Atlanta | 0.0710 | - | level | 0 | cdw_5d | -0.0218 | 0.294 | 1.00 |
| 13 | Seattle | 0.0707 | + | change | 2 | xs_spy_1d | +0.0196 | 0.224 | 1.00 |
| 14 | Nashville-Davidson metropolitan government (balance) | 0.0701 | - | level | 1 | cdw_5d | -0.0114 | 0.299 | 1.00 |
| 15 | Kansas City | 0.0696 | - | level | 1 | xs_spy_5d | +0.0064 | 0.318 | 1.00 |
| 16 | Milwaukee | 0.0691 | - | level | 1 | xs_xlk_5d | +0.0142 | 0.318 | 1.00 |
| 17 | Birmingham | 0.0678 | - | level | 0 | cdw_5d | -0.0225 | 0.294 | 1.00 |
| 18 | Louisville/Jefferson County metro government (balance) | 0.0671 | - | level | 1 | cdw_5d | -0.0091 | 0.378 | 1.00 |
| 19 | St. Louis | 0.0649 | - | level | 1 | cdw_5d | -0.0052 | 0.388 | 1.00 |
| 20 | Salt Lake City | 0.0646 | + | level | 1 | cdw_1d | +0.0519 | 0.343 | 1.00 |
| 21 | Oklahoma City | 0.0643 | - | level | 1 | cdw_5d | +0.0025 | 0.433 | 1.00 |
| 22 | Chicago | 0.0642 | - | level | 1 | xs_spy_5d | +0.0137 | 0.413 | 1.00 |
| 23 | Cincinnati | 0.0636 | - | level | 1 | cdw_5d | -0.0062 | 0.428 | 1.00 |
| 24 | Las Vegas | 0.0622 | + | change | 1 | cdw_1d | +0.0397 | 0.428 | 1.00 |
| 25 | Memphis | 0.0613 | - | level | 1 | cdw_5d | -0.0137 | 0.438 | 1.00 |
| 26 | Grand Rapids | 0.0613 | - | level | 1 | xs_xlk_5d | +0.0041 | 0.453 | 1.00 |
| 27 | Philadelphia | 0.0611 | - | level | 0 | xs_xlk_5d | -0.0142 | 0.423 | 1.00 |
| 28 | San Antonio | 0.0597 | - | level | 0 | xs_spy_5d | -0.0275 | 0.522 | 1.00 |
| 29 | Charlotte | 0.0595 | - | level | 2 | xs_spy_1d | -0.0201 | 0.517 | 1.00 |
| 30 | Detroit | 0.0592 | - | level | 1 | xs_xlk_5d | +0.0052 | 0.498 | 1.00 |
| 31 | Cleveland | 0.0589 | - | level | 1 | xs_xlk_5d | -0.0058 | 0.502 | 1.00 |
| 32 | Phoenix | 0.0586 | + | level | 0 | cdw_5d | +0.0327 | 0.498 | 1.00 |
| 33 | Baltimore | 0.0586 | - | level | 0 | xs_xlk_5d | -0.0112 | 0.458 | 1.00 |
| 34 | Austin | 0.0583 | - | level | 0 | xs_spy_5d | -0.0242 | 0.532 | 1.00 |
| 35 | Riverside | 0.0580 | + | change | 2 | cdw_1d | +0.0211 | 0.478 | 1.00 |
| 36 | Indianapolis (balance) | 0.0575 | - | level | 1 | xs_spy_5d | -0.0015 | 0.577 | 1.00 |
| 37 | Raleigh | 0.0573 | - | level | 2 | xs_spy_1d | -0.0191 | 0.522 | 1.00 |
| 38 | Dallas | 0.0566 | - | level | 1 | cdw_5d | -0.0060 | 0.602 | 1.00 |
| 39 | San Jose | 0.0560 | + | change | 4 | xs_xlk_1d | +0.0306 | 0.527 | 1.00 |
| 40 | Minneapolis | 0.0556 | + | change | 0 | cdw_1d | +0.0262 | 0.632 | 1.00 |
| 41 | Columbus | 0.0545 | - | level | 1 | cdw_5d | -0.0078 | 0.657 | 1.00 |
| 42 | Pittsburgh | 0.0534 | - | level | 1 | xs_spy_5d | -0.0148 | 0.647 | 1.00 |
| 43 | Richmond | 0.0515 | - | level | 2 | xs_spy_1d | -0.0080 | 0.672 | 1.00 |
| 44 | San Diego | 0.0508 | + | change | 2 | cdw_1d | +0.0234 | 0.692 | 1.00 |
| 45 | Fresno | 0.0490 | + | level | 1 | cdw_1d | +0.0481 | 0.811 | 1.00 |
| 46 | Miami | 0.0488 | - | level | 0 | cdw_5d | -0.0289 | 0.716 | 1.00 |
| 47 | Houston | 0.0487 | - | level | 0 | cdw_5d | -0.0300 | 0.766 | 1.00 |
| 48 | Los Angeles | 0.0485 | + | change | 2 | cdw_1d | +0.0130 | 0.697 | 1.00 |
| 49 | Washington | 0.0467 | - | level | 0 | xs_xlk_5d | -0.0066 | 0.791 | 1.00 |
| 50 | Sacramento | 0.0396 | + | change | 3 | cdw_1d | +0.0273 | 0.935 | 1.00 |


Best specifications cluster at lag 0 on 5-day excess returns. Boston, Providence, Hartford and
New York are neighbours whose anomalies move together; that's one finding counted four times. The fixed `xs_spy_1d` lag-0 column stays within
±0.054 for every metro; with 1,884 rows, |r| under about 0.045 is what noise gives at the 5% level
(expected, from 1.96/√n).

## Top combinations (training)

| Metros | Lag | Target | Corr |
|---|---|---|---|
| Boston + Oklahoma City + Orlando | 0 | xs_xlk_5d | -0.1154 |
| Oklahoma City + Orlando + Providence | 0 | xs_spy_5d | -0.1149 |
| Boston + Orlando + San Antonio | 0 | xs_xlk_5d | -0.1127 |
| Austin + Boston + Orlando | 0 | xs_xlk_5d | -0.1123 |
| Boston + Oklahoma City + Tampa | 0 | xs_xlk_5d | -0.1119 |
| Oklahoma City + Providence + Tampa | 0 | xs_spy_5d | -0.1116 |
| Hartford + Oklahoma City + Orlando | 0 | xs_spy_5d | -0.1115 |
| Orlando + Providence + San Antonio | 0 | xs_xlk_5d | -0.1111 |
| Austin + Orlando + Providence | 0 | xs_xlk_5d | -0.1109 |
| Boston + Orlando + Providence | 0 | xs_xlk_5d | -0.1108 |
| Boston + Oklahoma City + Providence | 0 | xs_xlk_5d | -0.1107 |

Every top combination is Boston or Orlando with filler; adding a third metro moved |r| from 0.110
(Boston + Orlando) to 0.115, which is the gain that picking the best of 19,600 triples buys on
noise.

## Holdout (2021-01-04..2026-11-10, frozen picks only)

Train is the training correlation, or CV R² for the LASSO. p (shift) is one-sided in the frozen
direction.

| Pick | Family | Metros | Kind, lag | Target | Train | Hit | Always-buy | Random band | Corr | 95% CI | p (shift) | p (Holm) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P01 | screen | San Francisco | level, 5 | xs_xlk_5d | +0.1137 | 0.496 | 0.478 | 0.480-0.532 | -0.0300 | -0.134 to +0.066 | 0.752 | 1.000 |
| P02 | screen | Boston | level, 0 | xs_xlk_5d | -0.1059 | 0.499 | 0.478 | 0.476-0.528 | -0.0191 | -0.105 to +0.050 | 0.309 | 0.948 |
| P03 | screen | Providence | level, 0 | xs_xlk_5d | -0.1035 | 0.496 | 0.478 | 0.476-0.528 | -0.0261 | -0.115 to +0.045 | 0.233 | 0.948 |
| P04 | screen | Hartford | level, 0 | xs_xlk_5d | -0.0976 | 0.511 | 0.478 | 0.475-0.528 | -0.0374 | -0.127 to +0.032 | 0.164 | 0.948 |
| P05 | screen | New York | level, 0 | xs_xlk_5d | -0.0815 | 0.512 | 0.478 | 0.477-0.530 | -0.0445 | -0.130 to +0.027 | 0.135 | 0.948 |
| P06 | combo | Boston + Oklahoma City + Orlando | level, 0 | xs_xlk_5d | -0.1154 | 0.489 | 0.478 | 0.479-0.532 | -0.0618 | -0.176 to +0.028 | 0.054 | 0.577 |
| P07 | combo | Oklahoma City + Orlando + Providence | level, 0 | xs_spy_5d | -0.1149 | 0.519 | 0.500 | 0.478-0.526 | -0.0432 | -0.152 to +0.040 | 0.157 | 0.948 |
| P08 | combo | Boston + Orlando + San Antonio | level, 0 | xs_xlk_5d | -0.1127 | 0.494 | 0.478 | 0.477-0.531 | -0.0561 | -0.163 to +0.030 | 0.070 | 0.577 |
| P09 | combo | Austin + Boston + Orlando | level, 0 | xs_xlk_5d | -0.1123 | 0.501 | 0.478 | 0.479-0.530 | -0.0582 | -0.169 to +0.031 | 0.058 | 0.577 |
| P10 | combo | Boston + Oklahoma City + Tampa | level, 0 | xs_xlk_5d | -0.1119 | 0.501 | 0.478 | 0.479-0.532 | -0.0625 | -0.175 to +0.028 | 0.052 | 0.577 |
| P11 | lasso | LASSO | | xs_spy_1d | -0.0015 | constant prediction: no metro selected | 0.507 | | | | | |
| P12 | owner | New York + Miami + Memphis | level, 1 | cdw_5d | -0.0786 | 0.510 | 0.538 | 0.470-0.522 | +0.0032 | -0.087 to +0.077 | 0.517 | 1.000 |

- Hit rate: every pick falls inside its random band. The 5-day excess-over-XLK picks beat that
  target's always-buy (47.8%) by 1-3 points, which the band says random calls at the same buy
  share also do; always-buy is below 50% there because CDW trailed XLK over 2021-2026.
- Correlation: the four Boston/Orlando combinations kept their training sign, with raw one-sided p
  of 0.052-0.070 and correlations of -0.056 to -0.063. After Holm across the 11 picks tested the
  smallest p is 0.58, every bootstrap interval includes zero, and these four are near-copies of one
  pick, so they do not corroborate each other. This is the closest thing to a lead in the study,
  and it is weaker than what the training search already showed noise producing.
- With no metro selected, the LASSO's prediction is a constant and there's nothing to test.
- The owner's combination (New York + Miami + Memphis, level lag 1, CDW 5-day return, chosen in
  training at r = -0.079) hit 51.0% against always-buy 53.8% and a random band of 47.0-52.2%, with
  r = +0.003 (-0.087 to +0.077): the training sign did not hold.

## What this does not cover

- Nonlinear or thresholded rules (heat waves only, extremes, seasonal subsets), forecasts rather
  than observations, other targets than CDW, and combinations of four or more metros were not
  searched. Each would need the same null before its best result means anything.
- Excess returns use beta 1, not a fitted beta. A fitted one would change the targets slightly; I
  expect, without having measured it, that it wouldn't change a conclusion.
- At lag 0 the holdout feature uses observed weather a trading system wouldn't have had on the day,
  which makes the test more generous to the hypothesis.

## Reproduce

    cd ~/Developer/databricks/weather-signal/.worktrees/analysis
    UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-sync python -m weather_signal.analysis.metro_study extract --out <dir>
    uv run python -m weather_signal.analysis.metro_study search --out <dir> --null 200   # about 60 min, mostly LASSO CV
    uv run python -m weather_signal.analysis.metro_study holdout --out <dir>
