# Parity with the Workato build (from workato-2d, 2026-11-20)

Differences the Workato session reported in its own build, for comparison. Its claims, not
measured here.

- **Horizon.** Workato's calls target the next 7 exchange sessions (weekends and NYSE closures
  skipped). Ours target the next 7 calendar days.
- **Normals key.** Workato keys normals by calendar day (29 February reads 28 February). Ours key
  by day of year.
- **Champion gate.** Workato trades only if the model's net held-out backtest beats the 95th
  percentile of 200 year-block shuffles, with WMT residualised on SPY and XLP; otherwise it holds
  with `no_champion`. Its live result: net -2.25 against a p95 of -1.38, so no champion. Ours has
  no such gate: `@champion` trades and the backtest is reported beside it.
- **Reprovisioning.** Workato's live app was torn down and reprovisioned in place from main on
  2026-11-19, the same day as our proof.
