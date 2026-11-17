# Design note: weather-signal foundation

The design is `plan.md` round 6 in the crew's record (`targets/weather-signal/products/foundation`),
reviewed clean in round 6 and framed sound in round 3. This note records where the build departs
from it, what it measured, and what it leaves open.

## Invariant

A value reaches a decision only once it was knowable at that decision's `as_of`, and a written
signal or recommendation is never changed in place. The first is enforced by `asof.visible` and the
pipeline's `known_at` bounds; the second by `appendOnly`, CHECK constraints, and a guard that reads
each job-owned table's id, state and history before and after every score.

## Framing round 3 notes, folded in

1. Plan line 317 says the agent principal could unset `appendOnly` "on its own table". Read it as
   "on a table it holds `MODIFY` on (owned by the owner)": the probe shows a capability that comes
   with `MODIFY`, not with ownership. `gold.v_guard_hold` is owned by the owner too.
2. `setup` creates `gold.agent_runs` as the owner (`setup_ddl.agent_runs`), so the agent principal
   needs no `CREATE TABLE` on `gold`. It is not guarded: it is a run log, not a decision.
3. The wheel path. Measured at the first `dev` deploy (2026-11-17): both jobs' environment and the
   pipeline's environment resolve `../dist/*.whl` to
   `/Workspace/Users/<owner>/.bundle/weather-signal/dev/artifacts/.internal/weather_signal-0.1.0-py3-none-any.whl`,
   and the ingest job ran from it on serverless environment 4.

## Departures from the plan

- **Agent grants live in `setup.grants`, not the bundle.** The bundle cannot omit them under the
  one-principal fallback, and catalog-level and table-level grants on tables the bundle does not own
  cannot be expressed there. Schema and volume grants to the runner stay in the bundle.
- **`dev` is not `mode: development`.** Development mode requires the user name in the name prefix;
  the dev target instead sets `schema_prefix: dev_`, pauses triggers by preset and uses its own
  secret scope, `weather-signal-dev`.
- **Seeds come from the wheel.** The pipeline reads `metros.csv` and `sessions.csv` packaged in the
  wheel; the `bronze.seed` volume is created and granted but holds nothing yet.
- **No `normals` row-count expectation yet.** The plan's "366 rows (fail)" would fail every update
  until the ERA5 backfill lands; it goes in with stage 4.
- **The price parser keeps every bar.** `price_bars.from_envelope` does not drop bars that were
  incomplete at fetch time, so a forged envelope reaches the `known_at` bound and fails the update
  instead of vanishing. Landing still validates first.
- **`score` without a champion scores `AlwaysHold`**, and says so in the log; nothing is registered
  under `gold.cdw_signal@champion` yet.
- **Every task of one score run uses the run's trigger time** for `as_of`, so a slow `refresh`
  cannot move `score` and `check` to another hour.
- **`setup` order:** on a fresh target the pipeline must run once before `setup`, since the
  functions read its tables.

- **Backfill chunks have their own validators.** ERA5 chunks use the steady shape at the chunk's
  span; a Previous Runs chunk lands with `flag = interior_null` when it holds nulls, since a hole in
  history does not fill on refetch and silver drops null points. Measured: the 2021-03-24 chunk has
  no lead 2 at 00:00, runs before the archive start.
- **The backfill ledger is the local file.** Every Mac call is written there before it is sent;
  landed envelopes are not re-read, and `X-RateLimit-Remaining` is not consulted. Measured: the
  header cost equals the formula on both chunk shapes (391.07 and 50).
- **Not yet wired:** ERA5 backfill days take `known_at` from their first fetch, not `date + 8 d`;
  `asof.known_at_era5_backfill` has no caller in `transform`, so backfilled years stay invisible to
  the backtest until it does.

- **A dropped table is never re-baselined (build review M2).** `setup` on a guarded name that is
  empty or holds another id records a `replaced` incident and refuses. `guard repair` puts the
  original back by rename or `UNDROP` and checks the id first; a rename-away refuses and prints the
  rename back. `guard adopt-id` is the deliberate path for a recreated table.
- **`@champion` absent versus unreadable (M3).** Only `RESOURCE_DOES_NOT_EXIST` scores
  `AlwaysHold` (measured on dev for a missing alias and a missing model); any other answer fails
  the run as `no_champion` and writes nothing. `mlflow-skinny` is a dependency for that read; the
  serverless install with it is not yet measured.

## Discrepancies with the plan, measured

- After the 2025-07-03 half day at a 7.5 h lag, CDW lands at 03:05, not 02:05 like SPY's 02:05 and
  XLK's 01:05, so all three are visible from 03:30, not 02:30 (`tests/unit/test_features_parity.py`).
- The 17:55 and 18:24 payloads the plan names were never recorded; `test_run_known_at` uses 18:07,
  18:35 and 18:41.
- The fill signature catches a mistyped `P` only well below 12 h. On the 18:07, 18:35 and 18:41
  payloads, `max_run` is 2 at `P` from 19 to 30 h, 4 at 12 h, 6 at 10 h and 10 at 6 h. The plan's
  "12 h gives `max_run >= 6`" does not reproduce; a mistype down to 11 h passes the check
  (`tests/spark/test_silver_known_at_bounds.py`).

## Measured on the `dev` target

- The ingest job on serverless jobs compute reached Open-Meteo and Alpha Vantage, read the key from
  the secret scope and landed both envelopes. This settles framing r2 change 1 for jobs compute.

## Not covered

- The tamper tests run as the owner, not the runner principal; no OAuth secret exists for either
  principal, so `test_agent_contract.py` skips, and the agent's refusal with `check` unable to read
  is not exercised.
- `weather-signal lead-boundary` and `weather-signal av-lag` (stage 3 measurements) are not built.
- The `check` task's metrics cover the calendar's end and price disagreements; the Yahoo, forecast
  timing, `stale_prices`, Alpha Vantage outage and lineage checks exist in `check_report` but are not
  yet fed from tables.
- Nothing here measures `P`, ERA5 first-seen lags or the Alpha Vantage serving lag: stage 3.
