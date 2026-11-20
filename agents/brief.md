---
status: ready
profile: full
shared_with: ~/Developer/tempstock/workato/agents/brief.md
---
# Brief: tempstock weather-signal

What the owner asked for on the tempstock project, built twice, once on Databricks and once on
Workato. The same text sits at `agents/brief.md` in both repositories; the databricks copy is
canonical, and a change is made there and offered to the Workato Lead. Where a statement is about one
platform it says so ("Databricks: ...", "Workato: ..."); every other statement holds for both. Times
are MST.

The owner's questions and answers are each repository's `interview.md`. The rulings that are
requirements are `requirements.md`, shared and identical in both. The rows format and the archive
layout are `design/contracts.md`, also shared. Current status is each repository's `state/state.md`.

## What we want to deliver

### Purpose

Tempstock is one weather-signal product built twice, by one owner. It makes an hourly buy, sell or
hold call on WMT (Walmart) from a population-weighted US temperature index of 50 metros, against two
benchmarks (SPY and XLP). Each call comes with a coded reason, an explanation from Claude that may
only downgrade the call to hold, an API and a UI over past and forecast calls, and the analysis that
preceded any thesis. It is a personal demo, not investment advice. Weather data is by Open-Meteo.com
(CC BY 4.0).

The two builds are platform comparisons: each shows the same mission on its own platform.

- Databricks: connect several sources, normalize them through ingestion, then deliver an AI
  application with one outcome.
- Workato: the same objective on that platform's recipes, data tables and genie, plus API Platform.

Both builds share one local data archive and its fetcher, and will share the rows format once it
lands; Workato reads `raw/` until then. Modeling stays on each platform: each derives its own index
and normals, then features, then signal and backtest. Each demo's point is the method, which
includes saying when the model has no edge.

### The request

On the Databricks side the owner started the crew with a bare `/developer` in an empty folder,
answered four setup questions, then gave the goal in one message, quoted here as written:

> this is a job for which I have applied: https://job-boards.greenhouse.io/lovelytics/jobs/4362198009.
> The work required of the position indicates a consultative role where we connect multiple data
> sources, normalize it via ingestion to databricks, then set up the AI application to deliver a
> specific outcome. I would like to generate an enterprise-grade demo showing how I use databricks
> to create a demo that shows that I can do this. For the demo, I would like to generate an AI
> agentic application that makes investment decisions based on the weather. Specifically, I propose
> that the stock price of CDW (who just bought Lovelytics) rises and falls with the temperature
> around the united states. The nature of the relationship is currently unknown, but we can dial in
> the investment thesis once we analyze historical data. I would like to use this source for
> historical and forecast weather data: https://open-meteo.com/en/docs, and this for historical stock
> price: https://finance.yahoo.com/quote/CDW/history/. The deliverable is a comprehensive repo of
> agent harness/configuration/skills/roles/presentation that pulls in relevant historical data,
> stores it in databricks, runs a cron to regularly fetch new data, assembles and stores
> buy/sell/hold recommendations every hour, and generates the APIs and UI that displays the
> historical and future recommendations (based on the 10 day forecast). the recommendations do not
> need to be investment-grade, but the project should be. evaluate crew-kit as the agent
> harness/framework for this project, and return to me a plan to execute it (stored in the cwd's
> agents/ subfolder).

On 2026-11-18 the owner directed a second session to build the same product on Workato, quoted as
written:

> I have a workato account. my api key is at ~/.config/workato. the api endpoint is at
> https://api.trial.workato.com. I have a project created: tempstockdemo. Here are the workato docs:
> https://docs.workato.com/en/. examine the project.

> look at ~/Developer/databricks. That project is using databricks to accomplish the same objective,
> and has made considerably more progress. The difference may be between the platforms. Given your
> understanding of workato, and the other session's understanding of databricks, adopt the other
> agent's mission, and update the tempstock demo so both projects have the background jobs, analysis
> triggers, and dashboard UIs necessary to meet the project objectives. If necessary, you may copy
> over the brief.md from the databricks/agents/ folder and update it for the workato platform
> directive.

On 2026-11-20 the owner asked for this brief: "ensure the brief captures the full scope of the
project, and is identical to the workato brief." Both repositories carry the same text.

The request has moved since it was typed. The stock is WMT, not CDW; the outlook is 7 days, not 10;
the agent runs on the Claude Agent SDK. Each change is a ruling in `requirements.md` with its date.

## Who it is for and why

The owner, who presents each build as a comparison of one mission on two platforms. A viewer of
either demo should see the whole method: data from several outside sources landed and normalized,
an analysis that tests the thesis before anything trades on it, a deterministic signal, an agent that
explains it and can only make it more cautious, and an API and UI over the result. The record in
`agents/` shows how a Claude Code crew built it and how much of the steering was the owner's.

## Informal requirements

- One hourly buy, sell or hold call on WMT, with SPY and XLP as benchmarks, from a
  population-weighted temperature index of 50 US metros.
- Every call carries a coded reason. Claude explains it and may only downgrade it to hold.
- An API and a UI over past calls and the forecast outlook.
- The analysis comes before any thesis, and the demo says so plainly when the model has no edge.
- A buy or sell call shows an estimated price (`est_price`) derived from the champion backtest's
  mean move, not forecast by the model, and the UI shows WMT's hourly bars beside the calls, for
  display only.
- Each project can be torn down and recreated from its repository and the local archive with no
  agent reasoning, every step checked and safe to rerun.
- One local archive feeds both builds; each platform fetches only what the archive lacks.
- $0 beyond the owner's Claude subscription and free tiers.
- It's a proof of concept: designs and storage stay proportionate ("stop making it so complicated.
  its a poc").

## Databricks

**Architecture.**

- Data: Open-Meteo, Alpha Vantage and Yahoo land in `raw`, then `daily`, `signals` and `app`, plus
  `ops` for the event log. Lakeflow Declarative Pipeline expectations check the sha, the status, the
  bounds and the price order. The docs map raw to bronze, daily to silver, signals and app to gold.
- Signal: jobs write it, deterministic, versioned per row and append-only. The model is the
  registered MLflow `signals.stock_signal@champion`. A guard checks each job-owned table's id and
  state plus history before and after every score.
- Agent: Claude reads three narrow tools and explains the call, and the database writes the action.
  It runs hourly on the Mac under launchd at :40 through the workspace AI Gateway, on the Claude
  subscription (`CREW_LLM_BACKEND=plan`), with crewkit owning the subscription-or-key choice.
- Front end: an AI/BI dashboard, a Genie space and a Databricks App. Governance: Unity Catalog,
  with a runner and an agent service principal.
- Deployment: a Databricks Asset Bundle on a Free Edition workspace (serverless jobs and pipeline).
  `dev` is deployed; `prod` validates only. Schedules: ingest at :05, App snapshot at :15, score at
  :30.

**How it's proven.**

- Recreate: `weather-signal bootstrap --target dev --seed-from ~/Developer/tempstock/data` builds
  the principals, bundle, secret, raw volume, catch-up, pipeline, model, App, Genie space, then the
  LaunchAgent and the Git folder. Each phase checks itself, and a rerun is safe.
- Catch-up: one ingest run with `catch_up=true` reads the newest landed slot per source and fetches
  the gap, in chunks under 2,000 weighted Open-Meteo units a run, with put-if-absent writes by key. A
  gap larger than one budget closes over the next days, and a failed range fails the job
  (`CatchUpFailed`).
- Proof tool: `python -m weather_signal.deploy.proof`, run as `proof run --yes --out <dir>`. It
  archives every `dev_` table and volume file, tears down (schedules paused, `bundle destroy` with
  the dev holds lifted for that one command, the App and Genie space deleted, a recount until no
  `dev_` object is left), recreates by `bootstrap`, then runs `proof verify` and, after the next
  agent hour, `proof verify-agent`. A pointer file makes a stopped run resumable and refuses a
  second fresh one.
- The offline suite and CI cover the rest.

**Known limits.**

- Free Edition has a daily limit. Past it, SQL statements and App starts are refused until 5 pm MST,
  while jobs on serverless compute still run. Recovery is in `docs/known-issues.md`.
- Free Edition has no in-place upgrade, and `prod` has never been deployed.
- Alpha Vantage's free key gives 100 daily bars and the prior close, no intraday, and 25 calls a day
  (24 spent).
- The provisioning path needs macOS, because the agent phase installs a LaunchAgent.

## Workato

**Architecture.**

- Assets: code under `app/` (data table schemas, recipe JSON, the genie and the API definitions),
  deployed by `wk`. Ingestion and scoring, plus the agent, run as recipes and data tables:
  `ws_era5_daily`, `ws_forecast_hourly`, `ws_score_hourly`, `ws_prices_av`, `ws_backfill` (every 10
  minutes, held until the archive push ends), `ws_pattern`, `ws_normals_rebuild`,
  `ws_prices_intraday` (at :05 in a session, display only) and `ws_health` (hourly at :50, emailing
  the owner).
- Agent: one genie, `ws_agent`, on claude-sonnet-4-6, with three skills and an hourly recipe at :40.
- API and UI: an API Platform collection `ws_api` (GET routes, client `ws_dashboard`), a second
  collection `ws_push` (`POST /raw`, client `ws_pusher`) that push-history sends through, and a
  local dashboard in `dashboard/` that reads `ws_api`, with the key kept off the page.
- Where it lives: project TempStock Demo, with the live app in its subfolder `backend`. The
  Developer API base is `https://app.trial.workato.com/api` (`api.trial.workato.com` doesn't
  resolve).

**How it's proven.**

- Commands: `./wk provision`, `./wk push-history` (also run by `wk provision --data DIR`),
  `./wk verify`, `./wk teardown` and the one-command `./wk proof`. The proof runs teardown,
  provision with the raw history, push-history (hash-checked, resumable, a partial manifest is
  fine), backfill and fit, verify, one forced score, a health check (`ws_health`), then an optional
  teardown and a leftover sweep.
- Live folder: proven in place on 2026-11-19, before the gate, the estimate and intraday; the
  newest deploy fails verify on the missing `/api/intraday` endpoint. `wk teardown` refuses
  `backend` and the project folder outright; `wk proof --owner-approved <folder>` is the one way
  through.

**Known limits.**

- The API can't create access policies, delete agent skills or create Environments. Promotion is a
  scratch proof, then `wk apply`. Two inert items can't be deleted: the workflow app "TempStock
  Demo" and the API client "dashboard"; `wk` names them and never fails on them.
- The free Alpha Vantage key allows 25 calls a day and refused intraday as a premium endpoint.
  Open-Meteo's daily quota paces the first day of a fresh folder.

## Sources

- Open-Meteo (https://open-meteo.com/en/docs): ERA5 reanalysis for normals and the observed index,
  Previous Runs for the forecasts a backtest may use (archived only 0 to 6 days ahead), and the live
  forecast. Free tier, credited, CC BY 4.0.
- Alpha Vantage: the live daily bars on a free key, one key per platform, 25 calls a day.
- Yahoo Finance: one full-history call each for WMT, SPY and XLP, and, by the owner's exception,
  WMT's hourly 60-minute bars for display. Workato also fetches from Yahoo the daily history its
  archive push lacks and the tail to the last closed session.
- A static seed of the 50 largest US metros and their populations.
- The local archive `~/Developer/tempstock/data`: `raw/` (one gzipped envelope per API response),
  `rows/` (schema version 1, once it lands), `manifest.json` and `README.md`. Its fetcher,
  `tempstock-fetch` in `data/fetch`, sits outside both repositories. The layout and the rows format
  are `design/contracts.md`.

## Outputs

- Databricks: Delta tables in `raw`, `daily`, `signals` and `app`; the hourly calls with their
  reason, explanation and `est_price`; the App (Outlook, History, Agent runs, Intraday), the AI/BI
  dashboard and the Genie space; a read-only MCP route for Claude Code.
- Workato: data tables and recipes in `backend`, the `ws_api` collection, and the local dashboard.
- The shared rows format under `data/rows/`, built by Databricks and read by both.
- Presentation and delivery:
  - Databricks: the demo leads with its measured result and presents the method. Content is in
    `presentation/` (architecture, demo script, deck outline, sourced claims); a visual deck of 11
    slides with speaker notes is a private Slides artifact. Next, the owner reviews it, retakes the
    App screenshots and rehearses two Genie questions before the recorded walkthrough. Delivery is
    the private repository `tempstock-databricks` and the public release in `requirements.md`.
  - Workato: the dashboard and API, plus the genie, are the demo; delivery is the private
    repository `tempstock-workato` and the live `backend` app. No release or deck ruling is
    recorded.
  - Both: every claim in a presentation names the run behind it, and a claim with no run behind it
    is cut.

## Constraints and out of scope

- No cost beyond the Claude subscription: Databricks Free Edition, Workato's trial, Open-Meteo's
  free tier and free Alpha Vantage keys.
- Personal and non-commercial. Prices from Alpha Vantage and Yahoo never go public, in any format.
  Neither the archive nor the crew record is published.
- The platform boundary: "the calculations that databricks and workato's models make belong in
  those platforms." The archive holds raw data; each platform derives everything else.
- A change to the shared fetch, in format or source, is announced to the other session first, and
  only one subagent builds the rows format.
- No secrets in either repository, in argv, in logs or on a page. Keys stay in files under
  `~/.config/` or in a secret scope.
- Out of scope: investment-grade recommendations; enrichment in the rows format; closing the two
  parity gaps nobody has ruled on (Databricks keys normals by day of year and targets calendar days).

## The crew process

The developer crew works in both repositories, from `agents/` in each. Each repository's main
session is the Lead; it hands work to subagents (Engineer, Reviewer, Maintainer, Editor, DevOps,
Tester) and stays free for the owner.

- **Lanes.** One unit of work is one branch in one worktree under `.worktrees/` (Workato's newest
  lanes under `.claude/worktrees/`), from and into `main`, the only branch. A brief comes from
  `developer render task <task>`, so no brief pastes the crew's rules.
- **Break reviews.** Each lane ends on a break review by a Reviewer who tries to break it on a
  scratch copy. No must-fix binds until a second Reviewer reproduces it; a fifth round without
  convergence goes to the owner. The Lead reruns the gates and reads the diff, and merges on a clean
  review (the owner's standing rule).
- **Owner surveys.** A decision that is the owner's goes to the owner as a survey with concrete
  options, the crew's pick first and marked "(Recommended)". Each answer lands in `interview.md` or
  `state/decisions.md`.
- **The SDLC set.** crewkit's `sdlc` owns the five documents: this brief, `interview.md`,
  `requirements.md` (the owner signs), `design/` (the owner reviews) and `development.md` (tasks to
  done).
- **Two sessions.** The Databricks and Workato Leads relay the owner's rulings to each other and
  message before writing a shared path.
