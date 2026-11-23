# research-1 results

Measured 2026-11-23 against the plan in `prereg.md` (commit fbac8ab, before any data was read).
Code and the frozen picks were committed in 48d3c5a before the holdout ran; the holdout ran once
(`holdout.log`, 08:56 MST). Commands, from the worktree root:

    uv run --extra agent python agents/evidence/2026-11-23/research-1/run_sql.py <statements>
    uv run --extra agent python -m weather_signal.research.r1_study search  --dir agents/evidence/2026-11-23/research-1
    uv run --extra agent python -m weather_signal.research.r1_study holdout --dir agents/evidence/2026-11-23/research-1

Outputs: `search.json` (every candidate, its refits and its 200 shuffle totals' p95 and p),
`picks.json` with `picks.sha256` (e0ff3d32...), `holdout.json` (holdout walks, every Holm p,
verdicts), `statements.json` and `queries.sql` (7 SELECTs of the 30 allowed).

## One row per family

Net is the walk's net P&L summed over rows (returns as fractions), at 0.001 per position-day
(a held week is 0.005). "5 bps" is the same walk at 0.0005 per unit change of position.

| Family | n (search) | Search walk: best candidate, trades, gross, net, 5 bps | Shuffle max p95 | Percentile | n (holdout) | Holdout: trades, gross, net vs p95, 5 bps, percentile | Holm p | Verdict |
|---|---|---|---|---|---|---|---|---|
| A, XLU on degree-day surprise | not run | XLU history could not be pulled (below) | | | | | | not tested |
| B, XLU on anomaly level and change | not run | as A | | | | | | not tested |
| C, WMT weekly, 1991-2018 | 1,460 weeks | weekly level; 1,036; +0.853; **-4.327**; +0.387 | -2.252 | 56.5 | 411 weeks | 317; +1.037; **-0.548** vs +0.217; +0.949; 35.0 | 1.0 | fails |
| D, WMT earnings reaction, 2003-08 to 2018 | 62 releases | pooled; 33; +0.131; **+0.098**; +0.098 | +0.229 | 60.5 | 32 releases | 24; -0.244; **-0.268** vs +0.126; -0.268; 12.0 | 1.0 | fails |

Family p from the search (share of the 200 shuffle maxima at or above the best, counting the real
run): C 0.438, D 0.398. Holdout p: C 0.652, D 0.881. Holm ran over 9 tests (7 candidates and 2
holdouts), not the 22 preregistered, because A and B did not run. Every adjusted p is 1.0. Adding
A's and B's 12 tests can only raise an adjusted p, so C and D fail whatever A and B show.

## Every candidate (search window), nulls included

| Candidate | n | First | Last | Trades | Gross | Net | 5 bps | Own shuffle p95 | p | Holm p |
|---|---|---|---|---|---|---|---|---|---|---|
| C weekly level, WMT | 1,460 | 1991-01-04 | 2018-12-21 | 1,036 | +0.853 | -4.327 | +0.387 | -2.680 | 0.294 | 1.0 |
| C weekly change, WMT | 1,460 | 1991-01-04 | 2018-12-21 | 1,189 | -0.597 | -6.542 | -1.355 | -3.087 | 0.856 | 1.0 |
| D quarter anomaly, pooled | 62 | 2003-08-12 | 2018-11-14 | 33 | +0.131 | +0.098 | +0.098 | +0.224 | 0.129 | 1.0 |
| D quarter anomaly, Jan quarter | 15 | 2004-02-18 | 2018-02-16 | 7 | -0.140 | -0.147 | -0.147 | +0.168 | 0.846 | 1.0 |
| D quarter anomaly, Apr quarter | 15 | 2004-05-12 | 2018-05-16 | 6 | -0.193 | -0.199 | -0.199 | +0.025 | 0.960 | 1.0 |
| D quarter anomaly, Jul quarter | 16 | 2003-08-12 | 2018-08-15 | 8 | -0.111 | -0.119 | -0.119 | +0.068 | 0.801 | 1.0 |
| D quarter anomaly, Oct quarter | 16 | 2003-11-12 | 2018-11-14 | 8 | +0.083 | +0.075 | +0.075 | +0.107 | 0.652 | 1.0 |

Dates are decision dates (the close before the release for D). Refits per year are in `search.json`.

D's sign by season, descriptive and outside the tests (correlation of the quarter's mean anomaly
with the reaction, search window): pooled +0.29 (n 62); Jan quarter +0.09 (15); Apr +0.78 (15);
Jul +0.31 (16); Oct +0.12 (16). All positive. The Apr figure is 15 points, and its walk lost money:
the fit could not trade until 2012 (8 trades needed) and then changed sign at every refit from 2012 to 2017.

## Hit rate, beside always-buy and the random band (holdout, traded rows)

- C: 53.9% of 317 calls against always-buy 56.2% over the same weeks; random calls at the same buy
  share have a mean of 55.1% and a 95% band of 52.4% to 57.7%. Inside the band, below always-buy.
- D: 41.7% of 24 calls, always-buy 41.7%. Every holdout call was a buy, so the random band
  collapses to the same 41.7%: the rule made no directional choice.

## Read

Nothing survives. C and D fail the search bar, the holdout bar and Holm.

What little C makes is the long side of a warming record, not weather timing. Against 1961-1990
normals the weekly anomaly averaged +0.73 C in 1991-2018 and +1.45 C in the holdout. A rule that
buys above +0.8 sd therefore sits long most weeks: 693 buys and 344 sells in the search, 292 and 25
in the holdout. Its gross is positive in both windows (+0.85, +1.04), but WMT long every week grossed
more (+3.39, +1.61). The 0.005-a-week cost leaves every version negative. At 5 bps a side C's level
rule is positive (+0.39 search, +0.95 holdout) only because it rarely changes position; long-only
would beat it on the same basis. D goes the same way: with the quarter's anomaly at +1.42 C on
average since 2019, all 24 holdout calls were buys, and they lost (-0.27 net) as WMT failed to rise on 14 of
the 24 release days.

A and B are untested, not null.

## Deviations from the plan

- XLU was not pulled: every attempt to Yahoo's chart API from this Mac failed at the TLS handshake,
  sandboxed or not, on query1 and query2 (`yahoo_attempts.md`). data.sec.gov answered in the same
  minutes. A and B need XLU and did not run, so Holm covers 9 tests instead of 22. The code runs A
  and B unchanged once `data/xlu_closes.csv` (date, close) exists; their search would then come
  before any further holdout, and Holm would be rerun over all 22.
- D's release dates start 2003-08-13, not 1991. EDGAR's Walmart 8-Ks mark results releases as
  Item 12 (2003-2004) and Item 2.02 (from 2004-11); before that they carry only Items 5 and 7,
  which can't be told from other filings without reading each one. The rule: per February, May,
  August and November, the latest Item 2.02 or 12 8-K that month, which drops the early-month
  sales releases. 94 dates, 2003-08-13 to 2026-11-19 (`data/wmt_earnings_dates.csv`, with
  accession numbers). The 8-K filing date is taken as the release date. Walmart's own release pages
  were not read.
- The plan said a leap year's Dec 31 has no normal. Dev's normals hold day 366 (366 rows, none
  null; `s2_normals.json`), averaged over the window's leap years, and the study uses it as dev
  holds it.
- The lead-6 forecast starts 2021-03-29 and has no rows in 2024-01-10..23 (`s3`).
- `run_sql.py` was edited after its seven statements ran, to load `execute` and `fetch` from the
  metro study's runner rather than copy them (the duplication gate). Same functions, same SQL, no
  rerun. After lint and type fixes to the study code, both stages were rerun into the scratch
  directory, on the frozen picks and with no choice depending on it, and gave byte-identical
  `search.json`, `picks.json` and `holdout.json`.
