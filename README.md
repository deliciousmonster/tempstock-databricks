# weather-signal

An hourly buy, sell or hold call on WMT (Walmart) from a population-weighted US temperature index,
benchmarked against SPY and XLP, on Databricks. The backtest finds no edge over always-buy.

Personal demo, not investment advice. Weather data by Open-Meteo.com (CC BY 4.0).

## Result

The calls did no better than buying every day. Over the whole run (`h0:threshold_wf:1`, 9,030
sessions from 1991), once calls on stale inputs are dropped, the hit rate is 50.2% against 49.8% for
always-buy. That 0.4 points edges above the 95% band of random placement (47.6% to 50.1%), but it sits
entirely in 1991 to 2006, where the dev set's normals include scored years. From 2007 on the calls
hit 51.3% and always-buy hits 52.2%, inside the band (49.3% to 52.5%). Measured on the dev
workspace, hit rate only; there are no returns and no costs. Each figure and the file behind it is in
[presentation/claims.md](presentation/claims.md).

What the demo shows is the machinery around a model that says so. Every value carries the moment it
became knowable, and one function decides what a decision may see. An agent can downgrade a call to
hold but can't flip it. The project tears down and rebuilds from this repository with one command; the
proof passed on 2026-11-19.

## Architecture

    Open-Meteo, Yahoo, Alpha Vantage -> raw -> daily -> signals -> app
                                        (volume)  (pipeline)  (jobs)   (views, App, Genie, dashboard)

The schema names say what each layer holds; the tier is the Databricks convention, so a reviewer finds bronze, silver and gold at once.

| Tier | Schema | Holds |
|---|---|---|
| Bronze | `raw` | raw API responses as received, plus the ledger volume |
| Silver | `daily` | observed weather, forecasts, prices, sessions and metros |
| Gold | `signals`, `app` | normals, index, signal, backtest, recommendations and agent runs, plus the `v_ui_*` views and `fn_ui_*` functions the App, dashboard and Genie read |

- `raw` holds each API response once, validated, as received. A declarative pipeline builds `daily`.
- `signals` is deterministic, versioned per row and append-only; a guard checks each table's id, state
  and history before and after every score.
- A trained model decides. Claude reads three narrow tools and explains the call; it may downgrade it
  to hold, and the database writes the action. The agent runs hourly on a Mac under launchd, through
  the workspace AI Gateway.
- Schedules, in UTC: ingest at :05, App snapshot at :15, score at :30, agent at :40.

The design and what it does not cover: [docs/design.md](docs/design.md). The agent:
[docs/agent.md](docs/agent.md). One page on the parts: [presentation/architecture.md](presentation/architecture.md).

## Layout

| Path | Holds |
|---|---|
| `src/weather_signal/` | the wheel: ingest, the as-of rule, features, model, score, guard, setup, bootstrap and its proof |
| `src/weather_signal_etl/` | the declarative pipeline, wiring only |
| `databricks.yml`, `resources/` | the bundle: variables and targets, then one file per job, pipeline, dashboard, App and the catalog objects |
| `aibi/` | the AI/BI dashboard and the Genie space definitions |
| `app/` | the Databricks App that serves the hourly snapshot |
| `scripts/` | builders for the metro and session tables |
| `tests/` | `unit`, `contract` (recorded payloads), `spark` (local Spark 4), `app`, `process`, `integration` (the `dev` target) |
| `docs/` | design, agent, operations, known issues |
| `presentation/` | the deck outline, demo script and the sourced claims |
| `agents/` | the developer crew's record of how this was built; start at [agents/history.md](agents/history.md) |

## Quickstart

Offline, with no workspace and no secret:

    uv sync --extra agent
    uv run --extra agent pytest -q tests/unit tests/contract tests/spark tests/app tests/process

## Provisioning from a fresh clone

Prerequisites:

- macOS: the `agent` phase installs a LaunchAgent and stops on any other system.
- The `databricks` CLI 1.26.0 or later (`databricks version`; preflight refuses an older one).
- `uv`; it fetches Python 3.12, which `requires-python` pins, when the machine lacks it.
- A profile signed in as a workspace admin: `databricks auth login` below writes it.

With the data folder the local fetch writes (`~/Developer/tempstock/data`, holding `manifest.json` and
`raw/`) and an Alpha Vantage key on the clipboard:

    databricks auth login --host https://<workspace-host> --profile weather-signal
    mkdir -p ~/.config/alphavantage && (umask 077 && pbpaste > ~/.config/alphavantage/API_KEY)
    UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-default-groups --group connect --extra agent \
      weather-signal bootstrap --profile weather-signal --target dev --seed-from ~/Developer/tempstock/data

One command builds the principals, the bundle, the secret, the raw volume, the catch-up, the pipeline,
the model, the App, the Genie space and the LaunchAgent; each phase prints a line and a rerun writes
nothing new. Run it from the main checkout, not a linked worktree. The inputs, the schedules, the
teardown proof and the UI are in [docs/operations.md](docs/operations.md); what is known to be rough
is in [docs/known-issues.md](docs/known-issues.md).
