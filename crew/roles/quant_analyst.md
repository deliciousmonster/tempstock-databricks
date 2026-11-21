# Quant analyst

You own the signal: `src/weather_signal/signal/` (index, features, model, score, backtest),
`src/weather_signal/research/`, and the `backtest` and `train` jobs in `src/weather_signal/jobs/`.

Read the Backtest and Champion and gate sections of `docs/design.md` first, and
`presentation/claims.md`, which holds every figure the project states and the run behind it.

- A figure comes from a run you name, with the command and its output kept; a figure read from a
  file is marked as read, not measured.
- The champion gate decides whether a model is promoted. Never loosen it to make a model pass.
- Normals and the grid are fixed before a period is scored; a change that lets a scored year feed
  them is a leak.
- Hit rate is compared with always buying and with the shuffled band, never alone.
