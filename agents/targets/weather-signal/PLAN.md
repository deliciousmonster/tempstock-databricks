# Plan: weather-signal, a Databricks demo for the Lovelytics FDE role

Written 2026-11-17 by the developer crew's Lead, and still a proposal until the owner answers the
decisions in the last section. No code exists yet. By the crew's rule, product code starts on a
framing verdict of sound or the owner's recorded word.

## What the demo has to prove

The posting is "Head of Anthropic Forward Deployed Engineering (FDE)" at Lovelytics (read
2026-11-17, `../../evidence/2026-11-17/` holds the probes; the page text is quoted in
`INTAKE.md`). It asks for enterprise AI applications on Claude, MCP, Databricks, agents and tool
calling, hands-on Claude Code and Cowork work, Python, secure integration with enterprise data
platforms, and client demonstrations. The demo answers that list with one working system:

- several outside sources pulled into Databricks and normalized there (the consulting motion the
  owner described: connect, ingest, normalize, then put an AI application on top);
- an agent built on Claude that reads governed data through tools and writes a recommendation every
  hour, with its reasoning traced;
- an API and a UI over the recommendations, past and forecast;
- the delivery itself run by a Claude Code crew, with its roles, skills, gates and record checked in,
  so the repository shows how the work was done as well as what was built.

CDW's price moving with US temperature is the vehicle here, not the claim. I'd expect the analysis
to find little or no relationship, and the demo's stronger if it says so with a proper test than if
it overfits one. Every place a recommendation appears, it's labelled not investment advice.

## What was measured today

Run from this Mac on 2026-11-17; outputs in `../../evidence/2026-11-17/`.

| Source | Probe | Result |
|---|---|---|
| Open-Meteo archive (`archive-api.open-meteo.com/v1/archive`) | 3 cities, daily mean temperature, 1990 | 200 in 0.88 s; one request returns several locations as a list |
| Open-Meteo forecast (`api.open-meteo.com/v1/forecast`) | NYC, hourly `temperature_2m`, `forecast_days=10` | 200; 240 hourly rows, 2026-11-17T00:00 to 2026-11-26T23:00 |
| Yahoo chart endpoint (`query1.finance.yahoo.com/v8/finance/chart/CDW`) | daily, 2013-06-27 to now | 200; 3,369 rows from 2013-06-27, adjusted close included |
| Same, hourly | `range=730d&interval=1h` | 200; 5,095 rows from 2023-12-20 |
| Stooq CSV | daily CDW | blocked behind a JavaScript proof-of-work page; not usable headless |
| Databricks on this Mac | `databricks` CLI, `~/.databrickscfg`, env | none present; no workspace reachable yet |

Read from the Open-Meteo pages, not measured: the forecast endpoint goes to 16 days; free use is
non-commercial, CC-BY 4.0, at most 600 calls a minute, 5,000 an hour and 10,000 a day; a commercial
key uses a `customer-` host. Open-Meteo's terms list "promotional activities" as commercial, and a
job application demo could be read that way.

Yahoo's chart endpoint is undocumented, and Yahoo's terms restrict automated access. It works today,
which says nothing about next month.

## crewkit as the harness

crewkit (v0.14.1, `~/Developer/crews/crewkit`) is the shared runtime under the owner's developer and
employment crews. It keeps a crew in YAML (roles, tasks, tools, model tiers, knowledge), renders each
role into a Claude Code agent file and skill, enforces each role's tools with a PreToolUse guard and
a never-list, installs skills and hooks into Claude Code with a reversible record, lints that each
flow's declared tools are ones its role holds, and prices each session's tokens at API list rates.
It also builds a headless CrewAI crew from the same YAML, answering through `claude -p` or the API.

Two harnesses are in play here, and crewkit fits one of them. I'd use it for the crew that builds
and runs the repository, and keep it out of the agent Databricks runs every hour.

**The delivery harness: use crewkit.** The repository's `.claude/` (agents, skills, hooks,
settings) and a `crew/` folder of YAML would come from a small crewkit crew: data engineer, quant
analyst, agent engineer, app engineer, reviewer and presenter, with skills such as `/ingest`,
`/analyze`, `/deploy` and `/demo`. It answers the posting's "hands-on experience with Cowork and
Code, including designing, building, and deploying AI workflows" with a working crew rather than a
claim. Beside it, the guard and the usage report give a reviewer the governance and cost story an
enterprise client asks about.

Two things in crewkit stand in the way of a public demo:

- crewkit and the crews are private repositories (its README says `uv run` fails for anyone
  without access). A Lovelytics reviewer who clones the demo could not install it. The fix
  I'd propose: commit crewkit's rendered output (the agent files, skills and settings) so the repo
  works in plain Claude Code with no crewkit, and keep crewkit as a dev-only dependency that
  regenerates them. Making crewkit public also works; that's the owner's call.
- Its headless path needs CrewAI on Python below 3.14 and a signed-in `claude` CLI, and a Databricks
  job has neither. So it can't be the runtime for the hourly agent, which doesn't need it anyway.

**The runtime agent: Databricks-native, on Claude.** The hourly recommender runs inside Databricks,
where an enterprise client's governance lives: Claude served through Databricks' Foundation Model
APIs (or an external-model endpoint holding an Anthropic key in a secret scope), an MLflow agent
with Unity Catalog functions as its tools, MLflow tracing and evaluation, and the same functions
exposed through Databricks' managed MCP server so Claude Code or Cowork on a laptop can query the
same governed data. The model endpoint names, the managed MCP server and their availability on the
chosen workspace tier are expected from Databricks' documentation as of mid-2026 and are checked in
stage 1, not assumed. LangGraph is named in the posting; the agent can be written on it inside the
MLflow wrapper if the owner wants that keyword shown, at the cost of one more dependency.

## Architecture

```
Open-Meteo archive + historical-forecast + forecast ─┐
Yahoo chart (CDW daily + hourly)                      ├─> bronze (raw JSON in a UC volume, append only)
Census metro populations (static seed)               ─┘          │
                                                                  ▼ Lakeflow declarative pipeline
                                         silver: weather_hourly, weather_daily, prices_daily, prices_hourly, metros
                                                                  │
                                                                  ▼
                       gold: us_temp_index (population weighted, with anomaly vs 1991-2020 normals)
                             features (lags, returns, forecast deltas), signal (from the registered model)
                                                                  │
                         hourly Lakeflow job ── agent (Claude + UC function tools) ──> gold.recommendations
                                                                  │
                         Databricks App: FastAPI (/recommendations, /signal, /history) + React UI
                         managed MCP server over the same UC functions, for Claude Code and Cowork
```

- **Catalog.** One Unity Catalog catalog, `weather_signal`, with `bronze`, `silver` and `gold`
  schemas, a volume for raw pulls, and grants written in the bundle.
- **Temperature index.** Fifty metro points, the largest US metros, weighted by population. One
  Open-Meteo request carries all fifty coordinates, so a full forecast refresh is one call and the
  backfill from 1990 is a few dozen; well inside the free limits.
- **Ingestion.** Python tasks with retries, idempotent by date partition, writing raw responses to
  the volume with the request recorded; a declarative pipeline turns bronze into silver with
  expectations (no missing hours, temperatures within physical bounds, prices positive and on
  trading days).
- **No lookahead.** History is scored with what was known at the time: Open-Meteo's historical
  forecast archive (expected to start around 2022; checked in stage 1) supplies the forecasts a
  backtest may use, and observed temperature is joined only up to the as-of hour.
- **Decision.** A deterministic signal model decides; Claude explains and checks. The model is
  trained in a notebook, registered in Unity Catalog through MLflow, and called by the agent as a
  tool. The agent reads the signal, the forecast and recent prices through UC functions, writes
  buy, sell or hold with a confidence and a rationale, and may downgrade to hold when inputs are
  stale or out of range, never flip a sell to a buy. That split is what a client's risk team will
  ask for, and it keeps the recommendation reproducible.
- **Cadence.** Every hour the job writes one row for now and one for each of the next ten forecast
  days, keyed by `as_of` and `target_date`, so the UI can show how a day's call changed as its
  forecast firmed. Prices refresh hourly in market hours; weather forecasts hourly.
- **API and UI.** A Databricks App holds a FastAPI service and a small React front end: price with
  calls overlaid, the temperature index and its forecast, the ten-day outlook, each call's trace
  link and rationale, and the backtest against buy and hold.
- **Delivery.** A Databricks Asset Bundle defines the catalog objects, jobs, pipeline, model serving
  and app; GitHub Actions runs tests and validates the bundle; `dev` and `prod` targets differ only
  in catalog and schedule.

## The analysis, before any thesis

A notebook settles what relationship there is, written so a sceptical quant would accept it:

- daily log returns of CDW against the temperature index's anomaly and its change, never price
  levels against temperature (two trending series correlate by accident);
- controls for the market (SPY) and the sector (an IT services ETF), so the residual is CDW's own;
- lagged cross-correlation, Granger tests and a regime split (heating and cooling seasons);
- a walk-forward backtest with costs against buy and hold, reported whatever it shows.

Whatever survives this becomes the signal model. If nothing does, the demo ships a model whose test
says so and an agent that holds, and the presentation makes that the point about rigour. A client
would rather hear that from a consultant than find it out from their P&L.

## The repository

```
weather-signal/
  README.md                 what it is, the architecture, a quickstart, the not-advice notice
  databricks.yml            the bundle; resources/ for jobs, pipeline, serving, app
  src/weather_signal/       ingest/, transform/, features/, model/, agent/, api/
  pipelines/                the declarative pipeline
  notebooks/                01_explore, 02_thesis, 03_backtest
  app/                      FastAPI + React, deployed as a Databricks App
  mcp/                      UC function definitions and the MCP client config for Claude Code
  evals/                    MLflow evaluation set and judges for the agent
  tests/                    unit, contract (recorded API responses), and bundle validation
  crew/                     crewkit YAML: roles, tasks, tools, knowledge
  .claude/                  rendered agents, skills, hooks, settings
  presentation/             deck, demo script, recorded run
  .github/workflows/        test, lint, bundle validate
```

It'd live at `~/Developer/databricks/weather-signal/` as its own git repository. This `agents/`
folder stays the crew's record and never ships with it.

## Stages

Each stage closes with its evidence in `agents/evidence/<date>/` and a status table in
`agents/state/state.md`. The crew's roles are named as they run it.

1. **Workspace and access** (Lead, owner). Owner provisions the workspace; the crew configures the
   CLI profile, confirms serverless, Unity Catalog, Apps, the Claude endpoint, the managed MCP
   server and outbound access to Open-Meteo and Yahoo from a job. Free Edition is expected to limit
   outbound internet; if it blocks either host, ingestion runs off-workspace and lands files in the
   volume. Exit: one notebook pulls one forecast and one price series into a table.
2. **Framing** (Engineer design, Reviewer design review, Maintainer proxy framing review). This plan
   becomes a design note per component; the framing review returns sound or names what to change.
   Exit: a sound verdict, or the owner's word recorded.
3. **Ingestion and silver** (Python Engineer). Backfill weather from 1990 and prices from 2013-06-27,
   the pipeline with expectations, contract tests on recorded responses. Exit: row counts and
   expectation results per table, rerun idempotent.
4. **Analysis and signal** (quant analyst, Reviewer). The notebook above, the model registered.
   Exit: the backtest table and a written finding, reproduced by a second agent.
5. **Agent** (Python Engineer, Reviewer). UC functions, the MLflow agent on Claude, evaluation set
   and judges, tracing. Exit: the evaluation passes its bar; a forced stale input yields hold.
6. **Schedule** (Python Engineer, Soak operator). The hourly job, alerts on failure, a soak of at
   least 48 hours. Exit: 48 consecutive hourly rows with no gap, measured.
7. **API, UI and MCP** (frontend and Python Engineers, Reviewer's operator-experience lens). The
   app, the MCP config, a Claude Code session answering from governed data. Exit: the app deployed
   by the bundle; screenshots and a recorded MCP session.
8. **Delivery harness** (Lead). The crewkit crew for the repo, rendered into `.claude/`, with a
   `crewkit lint` pass. Exit: a fresh clone, opened in Claude Code without crewkit, runs `/deploy`
   against a dev target.
9. **Presentation** (Advocate, Editor). README, architecture diagram, a ten-minute demo script, a
   deck, and a recorded walkthrough. Exit: an Editor cold read with no must-fix.
10. **Publish** (Lead, on the owner's word only). Push the repository and share the app link.

Stages 3 and 4 depend on 1; 5 on 4; 6 and 7 on 5; 8 can run beside 3 to 7; 9 follows 7.

## Where the agent runs (revised 2026-11-17)

The hourly agent runs on the owner's Mac, which never sleeps, and reaches Claude through the
signed-in Claude plan with crewkit's plan backend, not through an API key or a Databricks endpoint.
It reads the signal, forecast and prices from Unity Catalog through Databricks Connect (measured
working against serverless on 2026-11-17: 15.1 s to start a session, 0.9 s for a query after) and
writes each call back to `gold.recommendations`. Ingestion, transforms, scoring, the app and the
MCP server stay in Databricks. The model client is config, so the agent moves into a Databricks
job unchanged once the workspace serves Claude.

crewkit's plan backend today is a CrewAI class (`crewkit.plan_llm.ClaudePlanLLM`), and the owner
asked for it to serve LangChain and LangGraph as well. That's a crewkit change, run as its own
product slug, `crewkit-plan-langchain`:

- Move the framework-neutral half of `plan_llm.py` into a new `crewkit.plan` module that imports
  no framework: the pooled `claude -p` stream-json `Session`, the history delta, argv and the
  environment with API keys stripped, stop words, the debug log, and a parser that turns Claude's
  `<invoke>` markup into neutral tool calls.
- Keep `crewkit.plan_llm.ClaudePlanLLM` for CrewAI as a thin adapter over it; its tests pass
  unchanged.
- Add `crewkit.plan_chat.ClaudePlanChatModel`, a LangChain `BaseChatModel` with `bind_tools` and
  `with_structured_output`. Tool schemas go into the system prompt, Claude answers in its own
  tool-call markup, and the reply comes back as an `AIMessage` with `tool_calls`; a `ToolMessage`
  goes back as a tool result. LangGraph's prebuilt agent and any hand-built graph take it as they
  would any chat model. New extra: `crewkit[langchain]`, `langchain-core` only.
- Tests run against a fake `claude` binary (`CREW_CLAUDE_BIN`), so they're deterministic, plus one
  live smoke on the plan per framework. LlamaIndex would be a third adapter on the same core, left
  for later.

The weather-signal agent then stays on LangGraph, as decided, inside the MLflow wrapper for tracing.
Pushing the crewkit change and tagging a release are outbound acts that wait on the owner's word.

## Cost

Expect about **$150 a month** to run the demo once it's built, and **$250 to $500** for the first
month, which carries the build. The 14-day trial credits come off the first month; Databricks
doesn't state the credit amount on its trial page, so I haven't counted them. These are list prices
read from databricks.com on 2026-11-17 for AWS Premium in US East (N. Virginia); the page didn't
offer Ohio (`us-east-2`), which I expect to match but haven't confirmed. DBUs consumed per run are
my estimates, not measurements; stage 6's soak replaces them with the billing table's numbers.

| Item | Rate (list) | Assumed use per month | Estimate |
|---|---|---|---|
| Hourly job: ingest, transform, score | serverless jobs and pipelines $0.35/DBU | 720 runs at 0.15 to 0.35 DBU | $40 to $90 |
| Claude for the agent | the owner's Claude plan through `claude -p`; no per-token charge | 720 runs a month, counted against the plan's usage limits | $0 extra |
| Databricks App (Medium, 0.5 DBU/h) | $0.75/DBU, so $0.375/h | started for demos, about 60 h | about $25 |
| SQL warehouse (2X-Small serverless, 4 DBU/h) | $0.70/DBU, so $2.80/h | woken by the app and ad hoc queries, about 15 h | about $40 |
| Agent serving endpoint, scale to zero | $0.07/DBU | demos and evaluation runs | $10 to $20 |
| Storage | the serverless workspace's default storage, a few GB | small | under $5 |
| **Steady state** | | | **about $115 to $180** |
| Build (stages 1 to 9), once | notebooks, backfills, evaluation sweeps, the warehouse during development | | $150 to $300 |

What moves the number:

- Leaving the app up all month adds about $250; it stops between demos, and the bundle's `dev`
  target keeps it stopped.
- If the agent later moves into a Databricks job on Claude endpoints, Haiku 5.5 adds about $3 a
  month and Sonnet 5.5 about $50.
- A classic workspace in an AWS account, instead of serverless, would add a NAT gateway (about $33
  a month before data) and EC2 for every cluster. The plan uses serverless and no AWS account.

Trials started with a personal email restrict outbound network access, cap serverless at 50 DBU an
hour, and allow one SQL warehouse (Databricks' trial page, read 2026-11-17). Signing up with a
business address avoids the restrictions, and so does adding a payment method. Outbound access
matters here, since the hourly job calls Open-Meteo and Yahoo.

## Risks

- Workspace tier limits on outbound access, Apps, serving and the Claude endpoint are the largest
  unknown, so stage 1 tests them before anything is built on them.
- Yahoo can change or block the endpoint without notice. Ingestion keeps the raw pulls so the demo
  survives an outage, and the source sits behind one adapter so a licensed feed can replace it.
- I suspect the thesis fails its test. This plan treats that as a result, not a setback.
- Cost runs over the estimate above if the app or the warehouse is left running. The bundle's
  `dev` target pauses the schedule, the app has a documented stop, and stage 1 sets a budget alert
  in the Databricks account.

## Decisions for the owner

The owner answered on 2026-11-17; `agents/state/decisions.md` keeps the wording.

1. Workspace: a direct Databricks signup (serverless, trial), no AWS account in the path. Host
   `dbc-7e43cec9-2c0f.cloud.databricks.com`, CLI profile `weather-signal`.
2. Prices: Yahoo's chart endpoint, behind an adapter.
3. crewkit: made public, so a reviewer installs the full crew. Flipping the repository's visibility
   is an outbound act the Lead does only when the owner names it, at stage 10 or sooner on his word.
4. Open-Meteo: the free tier, credited under CC-BY in the README and the UI.
5. Agent: written on LangGraph inside the MLflow wrapper.
6. Model: Haiku 5.5 for the hourly run, Sonnet 5.5 for an explanation a viewer asks for, once
   Claude is available. The trial workspace has no Claude endpoint (measured 2026-11-17), so the owner
   chose an open-weight Databricks model for now; the endpoint name is config, and the switch to
   Claude is one line plus an evaluation rerun.

The trial was opened with a personal address, so Databricks' trial limits apply until a payment
method is added: outbound network access is restricted, and stage 1 tests whether Open-Meteo and
Yahoo are reachable from a job.
