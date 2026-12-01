# TempStock

A demo of Databricks and of crewkit, and an exercise in AI evaluation of real-time data against
historical patterns. TempStock makes an hourly buy, sell or hold call on WMT (Walmart) from a
population-weighted US temperature index, benchmarked against SPY and XLP, and then tests the calls
against the history they were fitted on.

- **Databricks:** Unity Catalog (schemas, grants, functions, a registered model), a Lakeflow
  declarative pipeline, Asset Bundles, MLflow, jobs, a Databricks App, an AI/BI dashboard and a Genie
  space, on a Free Edition workspace.
- **crewkit:** [crewkit](https://github.com/deliciousmonster/crewkit) is the agent-crew harness that
  built it. The repository's own crew is `crew/` (rendered into `.claude/`); `agents/` is the crew's
  record of the build, from [agents/history.md](agents/history.md).
- **Evaluation:** every value carries the moment it became knowable, a backtest walks forward on
  that rule, and a champion gate decides whether a model may make live calls. The gate is built on
  historical shuffles of the model's own positions.

[![CI](https://github.com/deliciousmonster/tempstock-databricks/actions/workflows/ci.yml/badge.svg)](https://github.com/deliciousmonster/tempstock-databricks/actions/workflows/ci.yml)

Personal demo, not investment advice. Weather data by Open-Meteo.com (CC BY 4.0).
Prices from Yahoo are for personal display only; Yahoo's terms forbid redistribution, so no
Yahoo response is committed here and the tests use synthetic bodies.

## Result

The champion gate fails, so no model is promoted and every live call holds. Over run
`h0:threshold_wf:2` (9,032 sessions, 4,188 trades, 1991 to 2026) the walk's net profit and loss at a
0.001 cost per position day is -2.44 (gross +1.75). That is below zero and below the 95th percentile
of 200 year-block shuffles of its own positions, -1.41; 69 of the 200 shuffles do at least as well.
Buying every day makes +5.11 gross and -3.92 net over the same sessions (claims row 6i).

The hit rate is 51.1% against 50.2% for always-buy, above the 95%
band of random placement (48.1% to 50.9%; row 4). It is named a fragile fit, not an edge. Moving
the normals to calendar days changed 27 of 36 yearly refits on a mean anomaly change of 0.08 °C
(row 6j, an offline estimate), and after costs the walk loses. The 2007-on slice and the calls made
on real forecasts do not beat always-buy (rows 5 and 6a). After the gate failed, 17 more families were
preregistered and none survived; five ran here and the other twelve are relayed from a second build (row 65).

Measured on the dev workspace on 2026-11-25, against ERA5 normals for 1961 to 1990 keyed on the
calendar day; the figures it replaced are on each row. The figures, the file behind each and what
they do not show are in [presentation/claims.md](presentation/claims.md), rows 3 to 7, 6i and 6j.

The demo is the machinery around a model that says so. Every value carries the moment it became
knowable, and one function decides what a decision may see. An agent can downgrade a call to hold but
can't flip it. A proof run destroys the dev set and rebuilds it with one bootstrap command, from this
repository plus a local data folder. The latest, proof-5 on 2026-11-24
([evidence](agents/evidence/2026-11-24/proof-5/notes.md)), destroyed dev at 12:52 pm MST and rebuilt
it from the data folder with an empty ledger; `verify` passed 38 of 38 (claims row 42d). Its first
bootstrap stopped at catch-up on HTTP 429s from Open-Meteo, and `proof finish` completed it.

## Architecture

    Open-Meteo, Alpha Vantage, Yahoo -> raw -> daily -> signals -> app

The pipeline builds bronze through the index; jobs write `signal` and what follows it.

| Tier | Schema | Holds |
|---|---|---|
| Bronze | `raw` | raw API responses as received (`raw_envelopes`), plus the volumes, the ledger among them |
| Silver | `daily` | observed weather, forecasts, prices, sessions and metros |
| Gold | `signals`, `app` | normals, index, signal, backtest, recommendations and agent runs, plus the `v_ui_*` views and `fn_ui_*` functions the App, dashboard and Genie read |
| Platform | `ops` | the pipeline's event log, the guard's tables and the fill alerts; outside the medallion |

- Sources: Open-Meteo for weather. Alpha Vantage, the official keyed API, is polled hourly for
  the live daily bars. Yahoo's history comes from the data folder and the catch-up fetches each
  ticker's tail after it, both archived as received in bronze.
- Intraday: hourly WMT bars from Yahoo's 60-minute chart land in `daily.prices_intraday` during
  XNYS sessions for the App's and dashboard's Intraday chart; they are display only and never feed the model.
- A Lakeflow Declarative Pipeline builds `raw_envelopes`, silver and the normals and index in gold,
  with expectations on sha, HTTP status, bounds and price order. Jobs write `signal`; a guard checks
  each job-owned table's id, state and history before and after every score.
- `signals.signal` is deterministic and versioned per row; it and `recommendations` are append-only.
  The trained model is a registered MLflow model; the train job sets `signals.stock_signal@champion`
  only when the champion gate passes, and score holds every call with `no_champion` otherwise.
- Claude reads three narrow tools and explains the call; it may downgrade it to hold, and the database
  writes the action. The agent runs hourly on a Mac under launchd, through the workspace AI Gateway,
  on a Claude subscription rather than per-token billing.
- Governance is Unity Catalog: a runner and an agent service principal, the agent holding `SELECT`,
  `EXECUTE` and `USE SCHEMA` and `MODIFY` only on `recommendations` and `agent_runs`.
- It runs on a Databricks Free Edition workspace: serverless jobs and pipeline. Deployment is a Databricks Asset Bundle; the front end is an AI/BI dashboard, a Genie
  space and a Databricks App.
- Schedules: ingest at :05, App snapshot at :15 and score at :30 (UTC cron); the agent at :40 on the
  Mac's clock.

Bootstrap's last phase keeps a workspace Git folder of this repository on `main` for reading the
code in the workspace (`GIT_FOLDER_URL` and `GIT_FOLDER_BRANCH` in `src/weather_signal/config.py`);
deploys stay with bootstrap, and no destroy removes it.

The design and what it doesn't cover: [docs/design.md](docs/design.md). The agent:
[docs/agent.md](docs/agent.md). One page on the parts: [presentation/architecture.md](presentation/architecture.md).

## Layout

| Path | Holds |
|---|---|
| `src/weather_signal/` | the wheel, by seam: `ingest/`, `pipeline/` (the pipeline's PySpark), `signal/` (index, features, model, score, backtest), `catalog/` and `guard/`, `serving/` (views, snapshot, export, MCP server), `jobs/` (one module per bundle job), `agent/`, `deploy/` (bootstrap and the proof), `research/`; the seed CSVs as package data. [docs/design.md](docs/design.md#module-map) has the map |
| `src/weather_signal_etl/` | the declarative pipeline, `transformations/pipeline.py`, wiring only |
| `databricks.yml`, `resources/` | the bundle: variables and targets, then one file per job, pipeline, dashboard and App, and `catalog.yml` for the schemas, volumes and model |
| `aibi/` | the AI/BI dashboard and the Genie space definitions |
| `app/` | the Databricks App that serves the hourly snapshot |
| `scripts/` | `build_metros.py` and `build_sessions.py`, which build the seed CSVs |
| `tests/` | `unit`, `contract` (recorded payloads), `spark` (local Spark 4), `app`, `process`, `ui` (Chrome on the Mac), `integration` (the `dev` target), `fixtures` |
| `docs/` | design, agent, operations, known issues |
| `presentation/` | the deck outline, demo script and the sourced claims |
| `agents/` | the developer crew's record of how this was built; start at [agents/history.md](agents/history.md) |
| `crew/`, `.claude/` | the repository's crew in crewkit's YAML, and its render: agents and skills for Claude Code, plus the `PreToolUse` SQL gate for `execute_sql` ([docs/operations.md](docs/operations.md#the-crew-in-claude-code)) |
| `.github/`, `LICENSE` | the CI workflow; MIT |

## Quickstart

Offline, with no workspace and no secret. It needs `uv` and Java 17 (the local Spark tests):

    uv sync
    uv run pytest -q -m "not integration and not live" tests/unit tests/contract tests/spark tests/app tests/process

CI runs this after ruff and mypy. The agent's layer needs `crewkit`; CI installs without the `agent` extra, so those tests skip there.

## Provisioning from a fresh clone

Provisioning needs the agent layer, so it needs `crewkit` (public on GitHub) and has been run only by its author.
Prerequisites:

- macOS: the `agent` phase installs a LaunchAgent and stops on any other system.
- The `databricks` CLI 1.26.0 or later (`databricks version`; preflight refuses an older one).
- `uv`; it fetches Python 3.12, which `requires-python` pins, when the machine lacks it.
- A profile signed in as a workspace admin on a workspace with serverless, one SQL warehouse (or
  `--warehouse-name`) and the AI Gateway: `databricks auth login` below writes it.
- The Claude CLI signed in on the Mac; the agent runs on that login.
- An Alpha Vantage key (free, at alphavantage.co) on the clipboard.
- A data folder, `~/Developer/tempstock/data`, holding `manifest.json` and `raw/`. It is an archive of raw API
  envelopes that a fetcher kept outside this repository fills. Bootstrap refuses without `--seed-from`.

Then:

    databricks auth login --host https://<workspace-host> --profile weather-signal
    mkdir -p ~/.config/alphavantage && (umask 077 && pbpaste > ~/.config/alphavantage/API_KEY)
    UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-default-groups --group connect --extra agent \
      weather-signal bootstrap --profile weather-signal --target dev --seed-from ~/Developer/tempstock/data

One command builds the principals, the bundle, the secret, the raw volume, the catch-up, the pipeline,
the model, the App, the Genie space and the LaunchAgent; each phase prints a line, and a rerun writes
only the catch-up run and the grants. Run it from the main checkout, not a linked worktree. The inputs,
the schedules, the teardown proof and the UI are in [docs/operations.md](docs/operations.md); what is
known to be rough is in [docs/known-issues.md](docs/known-issues.md).
