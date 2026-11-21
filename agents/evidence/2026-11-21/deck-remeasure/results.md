# Deck re-measure on the rebuilt dev (2026-11-21)

Measured at about 5:20 am MST on 2026-11-21 against dev as proof-3 rebuilt it, profile
`weather-signal`, warehouse `5614ef5d495acf76`, main `a2be836`. Six read-only statements ran once
each (`queries.sql`, by `remeasure.py`); their rows are in `outputs.json` with each statement id.
Chunk fetches for the 9,032-row pull are GETs on the same statement, not new statements. Every
figure below comes from `analysis.txt`, which `analyze.py` writes locally from `outputs.json` with
the App's own `ws_ui.measure.summary` and the package's `weather_signal.signal.gate`. The local
`gate.judge` over the stored `pos` and `ret` gives the stored `gate_total` and `gate_p95` exactly
(-4.482526, -2.025536), so the slice shuffles below use the job's own code and seed. Nothing on dev
was written; no call left this machine but the six statements.

Dev now holds one backtest run, `h0:threshold_wf:2` (9,032 rows, 1991-01-10 to 2026-11-20). The v1
run the deck was measured on is gone with the rebuild, so no before figure was re-read; the before
column is the deck's own.

## Before and after, per claim

| Row | Before (claims.md at `a2be836`) | After (2026-11-21) | Holds? |
|---|---|---|---|
| 3 | `h0:threshold_wf:1`, 6,977 calls, 9,030 sessions | `h0:threshold_wf:2`, 4,878 calls, 9,032 sessions | updated |
| 4 | whole run 50.7% vs always-buy 50.2%, band 48.3-50.4, share 0.008: above the band | 50.03% vs 50.24%, band 48.14-50.74, share 0.19: inside the band, under always-buy | **no** |
| 5 | forecast 331 calls, 51.7% vs 52.7% (band 47.9-56.0) | forecast 1,251 calls, 52.44% vs 53.94% (band 51.34-54.94, share 0.79); observed 3,626, 49.20% vs 49.55% | updated, same reading |
| 6 | half a point over always-buy (50.67 vs 50.23); 50.16 vs 49.78 stale-dropped | 0.2 points under (50.03 vs 50.24) | **no** |
| 6a | 2007 on, 4,367 calls 51.75% vs 52.36%, share 0.295 | 3,240 calls 51.42% vs 52.37%, band 50.07-52.96, share 0.56 | updated, same reading |
| 6b | hit rate only; no returns or costs | net P&L at 0.001 a position day on every v2 row; stored pnl sums to the gate total | **no** |
| 6d | normals `1991-2006 (training half)`, overlapping scored years | `1961-1990`, 366 days, 0 null, before the first scored session | **no** (resolved) |
| 6e | Outlook from `@champion`, one fit on 1991-2006 | no `@champion`; 55 signal rows hold on `no_champion`, `stale_prices` or `horizon_unavailable` | **no** |
| 6f | lag 8 on 7,258 of 8,641; 1,369 frozen buys on 2007-12-27 | lag 8 on all 7,624 observed calls; 0 `stale_input` | **no** (resolved) |
| 6g | stale-dropped: whole 50.16 vs 49.78; 2007 on 51.31 vs 52.22 | retired; nothing stale to drop | **no** (retired) |
| 6h | 1991-2006, 48.83% vs 47.58%, share 0.058; the run's lift is all here | 1,636 calls 47.25% vs 47.58%, band 44.94-49.71, share 0.53 | **no** |
| 7 | v1 label; v1 figures | v2 label; on it, whole 50.00 vs 50.23, forecast 52.32 vs 53.91, 2007 on 51.50 vs 52.36 | updated |
| 6i | numbers pending | fail: net -4.4825, p95 -2.0255, n 9,030, trades 4,876 | measured |
| 25 | dev normals 1991-2006 | 1961-1990 | updated |
| 29 | 50 metros (proof-2) | 50 metros (proof-3 verify) | holds |
| 41 | 7 of 7, 0 downgrades (proof-2) | plus: 55 recommendations for 55 signal rows, 9 runs all `ok`, 0 downgrades | holds, extended |
| 50c | `@champion` registered by train | gate failed, no alias, holds `no_champion` (registry not queried) | updated |
| 51 | 2008-2013 ERA5 being fetched | `temp_index_daily` 1961-01-01..2026-11-15, 24,060 days, 0 missing | **no** (resolved) |
| 42b | (new) | proof-3 verify 37 of 38, fail on bootstrap phases | added |

## "No edge over always-buy", restated against the gate

The claim still holds, and now on P&L rather than hit rate.

| Slice | Trades | Net P&L | Gross | Shuffle p95 | Shuffles at or above (of 200) | Long every day, gross / net |
|---|---|---|---|---|---|---|
| whole run, 9,030 sessions | 4,876 | -4.48 | +0.39 | -2.03 | 163 | +5.08 / -3.95 |
| 2007 on, 5,002 | 3,239 | -1.77 | +1.47 | -1.26 | 38 | +2.52 / -2.48 |
| 1991 to 2006, 4,028 | 1,637 | -2.72 | -1.08 | -0.32 | 194 | +2.55 / -1.47 |
| from 2021-03-25, 1,421 (1,408 forecast inputs) | 1,265 | -0.73 | +0.53 | +0.08 | 182 | +1.18 / -0.24 |

Only the whole-run row is the gate the train job ran; the slices reuse `gate.judge` over their own
years and are not a gate anything acts on. Buy days average +0.032% gross over 3,643 days and sell
days +0.064% over 1,233, both under the 0.001 cost, so each side loses net. "Long every day" charges
the gate's cost on every session; a buy-and-hold paying the cost once would be near its gross figure
(expected, not computed). The 2007-on slice is the only one where fewer than half the shuffles beat
the walk (38 of 200), and it is still below its p95 and below zero.

## Flags

- Rows 4, 6, 6b, 6d, 6e, 6f, 6g, 6h and 51 no longer hold; each is rewritten in claims.md and the
  deck's slide 1 notes, slide 5, slide 6 notes, slide 9 and slide 11 follow.
- The earlier deck's only lift (0.4 points, 1991 to 2006) was an artefact of the old dev set: normals
  drawn from scored years and the 1,369 frozen buys. With both gone the lift is gone. Inferred from
  the two runs differing in those inputs and the label; v1 can't be rerun on this data to isolate it.
- The App's hit rate (`app/ws_ui/measure.py`) still scores close t to t+1, while v2 learns and the
  gate scores close t+1 to t+2. The deck now says so; the hit rates on the v2 label are within 0.2
  points of the App's.
- `@champion` absence is inferred from every signal row's hold reasons and proof-3's verify; the
  MLflow registry was not queried.
- `presentation/demo-script.md` (lines 11, 24, 31 to 34, 69) and `presentation/architecture.md`
  (lines 20, 56) still carry the v1 figures, the frozen buys, the pending normals rerun and
  "`@champion`, one fit on 1991 to 2006". They were outside this brief and are not changed.
