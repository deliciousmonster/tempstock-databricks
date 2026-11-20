# Workato's definitions for parity (received 2026-11-20, 11 am MST)

Relayed by the Workato Lead, read from Workato's code (app/steps/pattern_fit.py, pattern_stats.py,
estimate.py, prices_intraday.py). Owner rulings relayed with it: est_price is net of costs and uses
the raw price change, so a sell's estimate sits below the close; Databricks builds the champion fix,
the gate, est_price and intraday bars.

## Gate

- Backtest: walk-forward over test sessions on or after the cut. It refits at the cut and at each new
  calendar year on labels known at that instant. Position is +1, -1 or 0. Label and return: WMT simple
  return, close t+1 to close t+2 (a 21:30Z decision can't trade t to t+1).
- Cost: 0.001 per position day (5 bps a side, twice), charged on each day the position isn't 0.
  Daily P&L = pos * ret - 0.001 * [pos != 0].
- Shuffles: 200 year-block shuffles of the positions (each calendar year's positions form a block, the
  block order is permuted, seed 0), each paying the same costs. The gate passes only if the real net
  total P&L is above the 95th percentile of the 200 totals and above 0.
- Residualisation: a rolling 252-session OLS of WMT returns on SPY and XLP returns. It feeds the
  cross-correlation (200-sample moving-block bootstrap, block 20, 95% band) and the Granger evidence.
  Workato's reading: the gate's P&L is on raw WMT returns, not residuals (Workato confirming).
- Deployed champion: the walk's latest refit, stored with fit_as_of, threshold, coef, n_train and
  period_through (31 December of the refit year). The score trades it only for targets inside that
  period, and otherwise holds with no_champion.

## est_price

- mean = average return over the backtest days the deployed walk held that side (buy pos = +1, sell
  pos = -1), gross. Net move = mean - pos * 0.001 (buy: mean - 0.001; sell: mean + 0.001).
- est_price = last visible WMT close * (1 + move) ** sessions, where sessions counts exchange sessions
  from that close to the target day.
- No estimate, with a reason code instead, on: hold, no_champion, fewer than 30 backtest days on that
  side, a basis from a different fit, or a net move whose sign is wrong for the call
  (no_edge_after_costs).
- Stored on the signal row: est_price, and est_basis (close, close_date, side, sessions, mean_gross,
  cost, move, n_trades, fit_as_of).

## Intraday

- Table: key, ticker, bar_start (UTC), open, high, low, close, volume, source ("yahoo_chart_60m"),
  final (bar complete), fetched_at.
- Fetch: Yahoo chart, interval=60m, range=5d, for WMT at :05 each hour. Only inside an XNYS session,
  up to an hour past the close. Bars sit on the session's hour grid; the trailing last-quote point is
  dropped; rows are replaced from the oldest returned bar on.
- Retention: the last 5 sessions. Display only: the backtest, pattern, gate and score never read it
  (a test pins that). A failed fetch logs and skips.
- Dashboard: hourly closes for recent sessions with buy, sell and hold markers, est_price beside each
  call, and a table of recent calls.

## As built on Workato (2a4d9e5, merged, not deployed; received 2026-11-20)

- Gate P&L is on raw WMT simple returns, close t+1 to close t+2 (Workato app/steps/pattern_fit.py:233).
- move = mean_gross - pos * 0.001; est_price = close * (1 + move) ** sessions.
- no_edge_after_costs when a buy's move is <= 0 or a sell's is >= 0.
- Design: /Users/jrepp/Developer/tempstock/workato/app/DESIGN.md and its
  agents/evidence/2026-11-20/intraday/plan.md.
