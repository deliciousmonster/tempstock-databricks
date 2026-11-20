# Brief

The record of what the owner asked for and decided while the developer crew planned the
weather-signal demo on 2026-11-17, kept to show how much of the work the owner did and how much the
crew did inside crewkit. Each decision is also in `state/decisions.md`, in the owner's words, and the
plan is `targets/weather-signal/PLAN.md`.

## The mission now (updated 2026-11-20)

The sections after this one keep the record of 2026-11-17 and 2026-11-18 as it was. Where they
differ from this section, this section holds.

- **Symbol and range.** WMT, traded from 1991-01-01 (owner, 2026-11-18: "switch to walmart").
  The benchmarks are SPY (history from 1993-01-29) and XLP (from 1998-12-22), replacing SPY and
  XLK. CDW is retired; it was the first stock tried and its backtest found no edge.
- **Normals.** 1961 to 1990, strictly before the first traded day, replacing 1991 to 2020. ERA5
  covers 1961 to 1990 plus 2008 to 2013. This session is the single fetcher of the raw envelopes
  in `~/Developer/tempstock/data/raw/`; the Workato session reads them and fetches none.
- **Schemas.** `<prefix>raw`, `<prefix>daily`, `<prefix>signals` and `<prefix>app`, replacing
  bronze, silver and gold (owner, 2026-11-18).
- **Mechanical teardown and reprovisioning.** The project must be torn down and recreated from the
  repository with no agent reasoning, every step checked, safe to rerun, and leaving nothing
  behind. Recreate is `weather-signal bootstrap`; teardown and the acceptance test are the proof
  tool (`python -m weather_signal.bootstrap.proof`), described below.
- **The local archive.** `~/Developer/tempstock/data` holds the deep history once, so a deploy
  takes minutes, not quota days against rate-limited APIs. It is `raw/` (one gzipped envelope per
  API response: ERA5 normals years and index spans, Previous Runs, Yahoo WMT, SPY and XLP closes,
  Alpha Vantage), `manifest.json` (sha256 per file) and `README.md`. It is the source of truth.
  This session is its only writer: first by `agents/tools/archive-bronze.py`, an export of dev's
  raw volume (2026-11-18), and since then by the local fetch (`tempstock-fetch ... send` in
  `data/fetch`, run by `run-daily.sh`), which lands the missing ERA5 years paced by Open-Meteo's
  quota day. On 2026-11-20 at 6 am MST, ERA5 1961 to 2026 is on disk except 1986, 2011 and 2012
  (measured). An export command in the CLI (`weather-signal archive export`) is planned, not
  built. Workato reads only `raw/` and `manifest.json`, writes only under `data/workato/`, and
  reads none of this side's derived tables.
- **Provisioning from it, and the catch-up.** `bootstrap --seed-from ~/Developer/tempstock/data`
  runs `seed`, which copies the archive's envelopes into the raw volume before any ingest (and
  restores the Alpha Vantage ledger), then `catchup`, one ingest run with `catch_up=true`. That
  run reads the newest landed slot per source and fetches the gap to now: ERA5 to today minus 8
  days and Previous Runs to today minus 2 (UTC), in backfill's chunks under 2,000 weighted
  Open-Meteo units a run; each stale ticker's full Yahoo history. Writes are put-if-absent by
  key, so an archive file is never replaced by a fetched one and a rerun is safe. The daily
  ERA5-hour ingest runs the same catch-up, so a gap larger than one budget closes over the next
  days. Then come the pipeline, the model fit and the first score, and the schedules unpause.
  What proves it ran: the ingest run's `catch_up` report in its log, a failed range fails the job
  (`CatchUpFailed`), and `proof verify` checks row counts and freshness. Measured on the
  2026-11-19 proof: seed uploaded 91 of 91 archive files, and the whole `bootstrap`, seed and
  catch-up included, took 34 min 45 s (21:04:36 to 21:39:21 UTC).
- **Presentation.** The demo leads with its result, measured: on real forecasts, and from 2007 once
  stale inputs are dropped, the calls did no better than always buying. The point is the method.

## Mission now (updated 2026-11-20)

The owner's rulings of 2026-11-20 (the last six lines of `state/decisions.md`) extend the section
above and hold over it and over everything below. Each is shared with the Workato session, whose
brief carries the same rulings (its commit `b0a4057`). Items marked building are not built.

- **Shared rows format.** Building. This session owns the build and Workato reads it; the owner
  wants one subagent on it, and either platform may own it. Schema version 1 is plain JSON with no
  enrichment, under `~/Developer/tempstock/data/rows/`: `rows/open-meteo-era5/<YYYY>.json`,
  `rows/yahoo/<TICKER>.json` and `rows/alphavantage/<TICKER>/<YYYY-MM-DD>.json`. A header carries
  `schema_version`, `source`, `symbol` or `metros`, `fetched_at`, `span`, `units` and `rows`. A
  price row is `date`, `open`, `high`, `low`, `close`, `adj_close`, `volume`; a weather row is
  `date`, `metro`, `temperature` (°C). Every change to the fetch (format or source) is coordinated
  with Workato. All calculation and modeling stays per platform, so each derives its own index,
  normals and signal.
- **Champion fix plus gate.** Building. Today `train.py` registers the first-half fit while the
  backtest judges yearly refits, so the traded model is not the one judged. The fix deploys the
  walk's latest refit with its fit window and trades it only for targets inside that window. It
  adds a gate: the held-out backtest, net of costs, must beat the 95th percentile of 200
  year-block shuffles, with WMT residualised on SPY and XLP. Otherwise every call holds with
  `no_champion`. Workato has built the same fix and gate.
- **`est_price` on buy and sell calls.** Building, on Workato's definition. The price a call
  implies, with its basis: the last visible WMT close times (1 + the champion backtest's average
  next-session return for that side), compounded once per session out to the target day. None on a
  hold, under `no_champion`, or when a side has fewer than 30 backtest trades. It is a stated
  derivation, not a forecast.
- **Intraday WMT 60-minute bars from Yahoo.** Building, and display-only: they stay out of the
  backtest, gate and score. The owner allowed this hourly Yahoo call, an exception to the one-time
  Yahoo backfill.
- **Public release.** Building. Code only, plus a redacted deck: `src`, `app`, `aibi`,
  `resources`, `tests`, `docs`, `scripts`, the README and a redacted `presentation/`. `agents/`
  stays private, the Yahoo and Alpha Vantage fixtures become synthetic, and the staged tree is
  rescanned. It publishes as one clean commit of `main` under the noreply author; this repository
  keeps its history. crewkit goes public too, after a scan of its tree and history.
- **Parity gaps still open.** Normals keyed by day of year here against calendar day on Workato,
  and calendar-day targets here against the next 7 exchange sessions on Workato. Neither is built
  or ruled on; the owner's ruling to build all four items does not list them.

## The request

The owner started the crew with a bare `/developer` in an empty folder, answered four setup
questions, then gave the goal in one message, quoted here as written:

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

## The questions and the answers

Every question the crew put to the owner, in order, with the answer picked. "(Recommended)" marks
the option the crew put first; the owner picked it 21 times out of 27. Where the owner typed their
own answer, it's quoted.

| Time | Question | Answer |
|---|---|---|
| 16:31 | The folder is empty with no agent records. How should the workspace start? | Start fresh (Recommended) |
| 16:31 | Act as GitHub login and git author deliciousmonster? | Yes (Recommended) |
| 16:31 | The folder isn't under version control. How should the crew keep its changes? | git init, commit locally |
| 16:31 | With no repository named, what should the crew work on? | A goal in plain words |
| 17:05 | Which Databricks workspace should stage 1 target? | Paid trial on a cloud (Recommended); replaced at 17:13 |
| 17:05 | Yahoo's chart endpoint works but is undocumented and its terms restrict automation. Which price source? | Yahoo, behind an adapter (Recommended); replaced later, below |
| 17:05 | crewkit is private, so a reviewer cloning the demo couldn't install it. How should the harness ship? | Make crewkit public (waits on the owner naming the act) |
| 17:05 | Open-Meteo counts promotion as commercial; the posting names LangGraph. Which apply? | Free Open-Meteo tier, credited (Recommended); write the agent on LangGraph |
| 17:13 | A name for the new AWS CLI profile? | "no aws- use databricks cloud directly" |
| 17:13 | Which Claude model runs the hourly agent? | Haiku 5.5 hourly, Sonnet on demand (Recommended) |
| 17:17 | The workspace serves no Claude endpoint. How should the agent get Claude? | Open-weight model for now; replaced at 17:50 |
| 17:26 | Extend crewkit so LangChain/LangGraph run on the subscription; what starts now? | Both, in parallel (Recommended) |
| 17:34 | Should the hourly agent call tools, or run a fixed sequence? | Tools (Recommended) |
| 17:34 | One crewkit release or two? | One release (Recommended) |
| 17:40 | Past forecasts are archived only 0 to 6 days ahead. How long should the outlook be? | 7 days (Recommended) |
| 17:40 | May stage 3 try CREATE CATALOG once on Free Edition? | Try once, fall back (Recommended) |
| 17:40 | Free Edition and Open-Meteo's free tier bar commercial use. Is a job-application demo acceptable? | Yes, personal demo (Recommended) |
| 17:50 | `claude -p` was measured at 2.8 to 5.7 s a call. How should the agent reach Claude on the subscription? | Claude Agent SDK (Recommended) |
| 17:59 | Anthropic's SDK page says third parties may not offer claude.ai login. How should the agent authenticate? | Both, subscription here (Recommended) |
| 18:04 | How should the 24 free Alpha Vantage calls a day be spent? | CDW every hour; replaced at 18:56 |
| 18:04 | Which 30-year temperature normal? | 1991-2020 (Recommended) |
| 18:04 | Who should the production job run as? | Try a service principal (Recommended) |
| 18:34 | What should public crewkit ship of the subscription mode? | Ship it, opt-in, with the note (Recommended) |
| 18:48 | Yahoo refused 7 of 7 tries. Where should SPY and XLK come from? | Stooq daily CSV, Yahoo fallback (Recommended); replaced at 18:56 |
| 18:56 | Stooq served a proof-of-work page. Where should the market and sector prices come from? | Alpha Vantage, 22 CDW + 2 (Recommended) |
| 18:59 | Probe Databricks Unity Gateway for Claude on Free Edition? | Probe it, then decide (Recommended) |
| 19:21 | The gateway works and logs the call. How should the hourly agent reach Claude? | Gateway first, direct fallback (Recommended) |

## What the owner typed beyond the surveys

These are the owner's other messages, apart from the request itself, two progress questions and
this brief. Several changed the design, and the record says so plainly:

- Pasted an AWS Agent Toolkit prompt and asked for the cost in the plan. The crew priced it at
  about $150 a month; the owner then moved to Databricks Free Edition: "I've chosen the free forever
  databricks.com plan, so there should be no cost beyond my local claude subscription."
- "can we run databricks connect, and use claude locally while using databricks remotely?" and
  "crew-kit is desinged to let you use the local claude subscription instead of the claude API. and
  this laptop doesn't ever shut down or sleep." This set the runtime: the agent runs on the Mac and
  reaches Databricks remotely.
- "can we extend crewkit to accommodate CrewAI OR Lang* framwworks?" The crew designed it, two
  reviews ran, and it was shelved when the Agent SDK won.
- "I thought claude -p was much slower, and we worked around that... look at the yeti and resume
  crews". The crew measured the latency and moved the agent to the Agent SDK.
- "alphavantage api key is here: /Users/jrepp/.config/alphavantage/API_KEY" and "alphavantage
  should call every hour- that's why they allow 25 calls/day".
- "crewkit should manage the key or subscription choice/config". This became the
  crewkit-agent-sdk-auth product.
- "Why isn't the token count/cost changing?" and "Make that part of the crewkit harness". The
  owner caught the crew pasting a stale usage line. That became the crewkit-usage-hook product.
- "This is not commercial software; is it really subject to Anthropic's limitations as to what it
  "offers" in terms of plan login?"
- "are you using Unity Gateway?" with the Databricks doc link. The crew probed it, and it's now the
  agent's first route to Claude.

## What the crew did with it

The owner's side came to one request, about fifteen other typed messages and 27 survey answers over
about three hours. On the crew's side, the record shows:

- 37 subagent transcripts, each a crewkit role: Engineer, Reviewer, Maintainer, DevOps and the Lead's own
  probes.
- Five product plans: the foundation, the agent, crewkit-agent-sdk-auth, crewkit-usage-hook, and
  the shelved crewkit-plan-langchain.
- 13 design reviews, 11 reproduction rounds and 5 framing reviews.
- 69 local commits.
- About 147M tokens, $79 at API list price. The money spent was $0, since it ran on the Claude
  subscription.

Most of what changed the plan came from measurements, not opinions:

- Yahoo refused 7 of 7 tries.
- Stooq served a proof-of-work page.
- The free Alpha Vantage key gives 100 daily bars and the prior close only.
- Open-Meteo's past-forecast archive stops at day 6.
- `claude -p` takes 2.8 to 5.7 s a call.
- Unity Gateway relays a Haiku call on the subscription and logs it in `system.ai_gateway.usage`.

No must-fix bound until a second Reviewer reproduced it. In the foundation's first round, 9 of 10
reproduced and the tenth was dropped.

### What crewkit carried

The owner didn't brief any role, choose any review step or track any spend:

- **Roles and briefs.** Each role's brief came from `developer render task <task>`, so no brief
  pasted the crew's rules.
- **The product track.** It set the order of design, design review, framing review, must-fix
  reproduction and revision, and the rule that a fifth round without convergence goes to the owner.
- **Owner questions.** The surveys, with the crew's choice first, and the decisions record.
- **Spend.** `developer usage` gave the token and price line, once the owner's correction made it
  fresh every reply.
- **The subscription backend.** Its `CREW_LLM_BACKEND` choice let the whole run, and the demo's
  agent, use the Claude subscription instead of an API key.

### Where the owner's knowledge changed the course

Being plain about it:
- **Runtime.** The crew's first design put Claude on Databricks; the owner pointed it at crewkit's
  subscription backend and a Mac that never sleeps.
- **`claude -p`.** The crew didn't know the yeti and employment crews had already worked around its
  latency until the owner said so.
- **Alpha Vantage.** The hourly cadence was the owner's reading of the free key's 25 calls a day.
- **Unity Gateway.** The crew didn't raise it; the owner did, and it's now the agent's first route
  to Claude.
- **Usage line.** The crew pasted a stale figure for five replies before the owner noticed.

## Mechanical recreation (owner, 2026-11-18)

> Once complete and verified, will the local folder have everything it needs to fully,
> mechanically (no agent reasoning) recreate the databricks project from scratch? If not, add that
> to the brief, and determine how we can update the project structure to support that goal.

It's a goal of the project from here on. The answer on 2026-11-18 was no. The gaps, measured
against the folder that day:

- **One codebase.** The code sits on five branches (`main`, `foundation`, `foundation-r2`, `ui`,
  `agent`), and dev may be deployed only from the `ui` checkout, or a deploy deletes the dashboard.
- **One command.** The order of work is prose in the README: deploy, pipeline, `setup`, the App
  bundle, the backfill loop, `history` at :20, then pipeline, score and snapshot again.
- **No scratch scripts.** The loops that ran the backfill and the dev refreshes lived in the
  session's scratchpad under /private/tmp, outside the repo.
- **Hand steps in code or a checklist.** Some setup was done by hand and recorded only in the
  crew's notes: the Unity Gateway endpoint `workspace.default.claude_subscription`, the managed MCP
  services and the `users` grants on `system.ai`, the service principals and their secrets, the
  App's OAuth consent and the Free Edition App limit.
- **Local prerequisites checked, not assumed.** The CLI profile, the Alpha Vantage key file, the
  backfill ledger under `~/.local/state/weather-signal/` and the agent's launchd job.
- **No pinned workspace IDs.** The warehouse ID is a default in two bundles, and `setup` takes the
  App IDs by hand.

The plan is `targets/weather-signal/products/bootstrap/plan.md`. In short:
- **Merge.** Merge every branch into `main`.
- **One CLI command.** Add `weather-signal bootstrap --target <t>`, which runs every phase in
  order. Each phase checks its own result and is safe to rerun.
- **Hand steps.** List each step only the owner can do in `docs/install.md`, with the command
  that checks it. `bootstrap` runs those checks first and stops with the exact instruction.
- **Loops into the CLI.** Move the backfill and refresh loops into the CLI.
- **Look IDs up.** Look up or create the warehouse and App IDs by name.
- **Acceptance test.** In the soak stage, `bootstrap` recreates the project under a fresh schema
  prefix from the repo and `docs/install.md` alone. Its row counts are compared with dev's, and the
  copy is torn down after.

### Teardown and the acceptance test (2026-11-19)

The plan above became one proof tool. `proof run --yes --out <dir>` does, in order, with a check
after each step:

- **Archive.** Exports every `dev_` table and volume file to `<dir>/archive`, and counts them.
- **Teardown.** Pauses dev's schedules and unloads the agent, then runs `bundle destroy` on dev
  with its `prevent_destroy` holds lifted for that one command (`--var dev_holds=false`), deletes
  what the bundle doesn't own (the App, the Genie space), and recounts until no `dev_` object is
  left. Nothing outside the `dev_` prefix is touched.
- **Recreate.** Runs `bootstrap` from the repository and the local data folder: principals, bundle,
  agent secret, seed, catch-up, pipeline, model, score, App, Genie space and the LaunchAgent.
- **Verify.** `proof verify` and, after the next agent hour, `proof verify-agent`.

A pointer file under `~/.local/state/weather-signal/` makes a stopped run resumable and refuses a
second fresh one; a destroy that deleted nothing closes the run and prints the command to resume.

The acceptance test passed on 2026-11-19: from `main`, dev was destroyed with no residue, rebuilt
in one `bootstrap`, and both `verify` and `verify-agent` passed
(`evidence/2026-11-19/proof-2/`). Run 1 had stopped at the destroy on dev's holds and run 2's
verify mis-graded two checks; both were fixed before the passing rerun.

## Where it stands (2026-11-20, 6:15 am MST)

- **Deployed and proven.** Dev is the bootstrap's rebuild of 2026-11-19 from `main`, the only
  branch: ingest, score, snapshot and the agent run every hour; the App, dashboard and Genie answer.
  CI on GitHub is green.
- **Presentation.** Architecture, demo script, deck content and sourced claims are merged
  (`presentation/`, five Editor rounds), and the visual deck is built.
- **Result, measured on dev.** From 2007, observed inputs older than 14 days dropped: 2,988 calls
  hit 51.3% against 52.2% for always buying (random band 49.3% to 52.5%); real forecasts, 331
  calls, 51.7% against 52.7%. Hit rate only; no returns or costs.
- **Open.**
  - The backtest has no staleness limit on observed inputs; a fix is building.
  - Dev's normals fell back to 1991 to 2006 because the seed lacked 1978 to 1990. The local
    fetch still lacks ERA5 for 1986, 2011 and 2012. When it lands, `bootstrap` reruns for the
    1961 to 1990 normals and 2008 to 2013, the backtest is re-measured and the metro study is
    rerun on WMT.
  - Databricks stops the App's compute about 6 hours after each start (three runs, no stop in
    the audit log); a fourth run is being watched before a restarter is built.
  - The small known issues in `docs/known-issues.md` are being fixed in one lane.
