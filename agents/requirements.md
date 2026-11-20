---
status: in-review
rev: 1
shared_with: ~/Developer/tempstock/workato/agents/requirements.md
---
# Requirements

## Summary

The requirements for tempstock weather-signal, one product built on Databricks and on Workato. This
file is identical in both repositories; the databricks copy is canonical, and a change is made there
and offered to the Workato Lead. `Applies:` says which build a requirement binds: `both`,
`databricks` or `workato`.

Every requirement was adopted after the work began, from the owner's rulings in each repository's
`agents/state/decisions.md` (Source gives the date heading) and the brief. The owner signs it with
`Kind: adopted` once he has read it. Paths are relative to the repository root of the build named.
Status against each Acceptance is in each repository's `agents/development.md`, not here.

The operating rulings (acting account, commit and push, merge on a clean review, crewkit releases,
the other workspaces) stay in `decisions.md` and are not requirements.

## Requirements

### REQ-001 An hourly call on WMT from US temperature
- Statement: Every hour each build writes a buy, sell or hold call on WMT from a population-weighted
  temperature index of 50 US metros.
- Source: brief (The request); owner, 2026-11-17; owner, 2026-11-18 ("switch to walmart")
- Priority: must
- Success: one call row per hour for each horizon of the outlook, with no hour missing over a day.
- Acceptance: Databricks: `proof verify-agent` passes, grading the first agent hour after a rebuild
  (agents/evidence/2026-11-19/proof-2/verify-agent.md). Workato: `wk proof` passes its forced score
  and its `ws_health` check.
- Applies: both

### REQ-002 Symbol, benchmarks and range
- Statement: The traded symbol is WMT from 1991-01-01, with SPY (from 1993-01-29) and XLP (from
  1998-12-22) as benchmarks. CDW and XLK are retired.
- Source: owner, 2026-11-18 ("switch to walmart"; survey "1991-01-01", "XLP, consumer staples
  (Recommended)")
- Priority: must
- Success: price tables hold WMT, SPY and XLP from those dates and no CDW or XLK rows.
- Acceptance: Databricks: `tests/unit/test_retired_tickers.py` passes, and a read of
  `dev_daily.prices_daily` shows the three tickers from their first dates
  (agents/targets/weather-signal/products/bootstrap/review-break-r4.md). Workato: `wk verify` passes.
- Applies: both

### REQ-003 A seven-day outlook
- Statement: Each hourly run calls today and the next days out to seven. Databricks targets today and
  the next six calendar days; Workato targets the next 7 exchange sessions, NYSE closures skipped.
- Source: owner, 2026-11-17 ("7 days (Recommended)")
- Priority: must
- Success: each hourly run writes seven targets per its build's rule.
- Acceptance: Databricks: `proof verify` passes its outlook check
  (agents/evidence/2026-11-19/proof-2/verify.md). Workato: `wk verify` passes.
- Applies: both

### REQ-004 Coded reasons, and Claude may only downgrade
- Statement: Every call carries a coded reason. Claude explains the call and may downgrade it to hold;
  it never flips a call and has no way to name an action. A deterministic model decides.
- Source: brief (Purpose); owner, 2026-11-17 ("Tools (Recommended)")
- Priority: must
- Success: no agent row changes a buy to a sell or the reverse; every rationale names its row's code.
- Acceptance: Databricks: the agent suite passes and `proof verify-agent` passes
  (agents/evidence/2026-11-19/proof-2/verify-agent.md); `docs/agent.md` states the rule. Workato: its
  rationale check passes in `wk verify`.
- Applies: both

### REQ-005 An API and a UI over past and forecast calls
- Statement: Each build serves its calls, past and forecast, through an API and a UI.
- Source: brief (The request); owner, 2026-11-17 ("yes, start the UI design and load the history")
- Priority: must
- Success: the UI shows history and the outlook from live data; the API answers the same reads.
- Acceptance: Databricks: the App's Outlook, History and Agent runs pages render from dev
  (agents/evidence/2026-11-19/app-check/report.md). Workato: the local dashboard reads `ws_api` with
  the key off the page.
- Applies: both

### REQ-006 The two charts
- Statement: The top chart shows the historical stock price and the historical temperature anomaly,
  with trigger points as dots; the bottom chart shows the 7-day forecast with recommended trigger
  points as dots. Date is the x-axis, temperature the left y-axis, stock price the right; every axis
  is titled with its unit.
- Source: owner, 2026-11-18 ("the ui charts have no labels on the axis."; "the top chart should
  have the historical stock price AND the historical temperature anomoly...")
- Priority: should
- Success: both charts render with the series, dots and axes named.
- Acceptance: Databricks: `tests/ui` passes on the Mac and the App screenshots show both charts
  (agents/evidence/2026-11-19/app-check/). Workato: the dashboard matches the chart spec.
- Applies: both

### REQ-007 The analysis before any thesis, reported whatever it shows
- Statement: The relationship is tested before anything trades on it: returns, never price levels;
  the benchmarks as controls; a full-range backtest scored with no look-ahead, each call marked by
  input kind. When the model has no edge, the demo says so.
- Source: brief (The request); owner, 2026-11-18 ("Backtest, full range (Recommended)")
- Priority: must
- Success: the backtest covers every trading day in range, each call uses only inputs known at its
  `as_of`, and the presentation states the measured result.
- Acceptance: Databricks: the backtest run's figures in `presentation/claims.md` are measured
  (agents/evidence/2026-11-20/presentation/wmt-backtest-measure.txt). Workato: `wk verify` reads the
  net backtest against its shuffle p95.
- Applies: both

### REQ-008 Normals from 1961 to 1990
- Statement: Temperature normals cover 1961 to 1990, strictly before the first traded day.
- Source: owner, 2026-11-18 (switch to WMT; normals move to 1961-1990). Workato took it as a Lead
  ruling under the platform boundary.
- Priority: must
- Success: the normals table records 1961-1990 as its period, and no scored year feeds a normal.
- Acceptance: Databricks: after the ERA5 fetch lands 1986, a bootstrap rerun and a read of
  `dev_signals.normals` show period 1961-1990 (today dev reads 1991-2006,
  agents/evidence/2026-11-20/presentation/wmt-backtest-staleness.txt). Workato: `nmc-1961-1990` live.
- Applies: both

### REQ-009 A stale input holds
- Statement: A call whose observed input is older than its build's freshness bound holds with a
  stale code instead of trading on it.
- Source: owner, 2026-11-20 ("address the known/open issues")
- Priority: should
- Success: no call trades on an observed input older than 14 days (Databricks, `stale_input`);
  Workato holds with `stale_prices` and its freshness codes.
- Acceptance: Databricks: the backtest-stale tests pass and fail on base
  (agents/evidence/2026-11-20/backtest-stale/control-on-main.txt). Workato: its freshness checks
  pass in `wk verify`.
- Applies: both

### REQ-010 The traded model is the model judged
- Statement: The deployed champion is the walk's latest refit, stored with its fit window, and it is
  traded only for targets inside that window; outside it, every call holds with `no_champion`.
- Source: owner, 2026-11-20 (survey: "Champion fix")
- Priority: must
- Success: the registered champion's tags name the refit and its `period_through`; a target past it
  holds.
- Acceptance: Databricks: `tests/unit/test_champion.py` and `tests/unit/test_train.py` pass and fail
  on base (agents/evidence/2026-11-20/champion-gate/control-on-base.txt); after the next deploy,
  `train` registers the v2 version. Workato: `verify` checks the champion's identity.
- Applies: both

### REQ-011 The champion gate
- Statement: The held-out backtest, net of 0.001 per position day, must beat the 95th percentile of
  200 year-block shuffles (seed 0) and be above zero, or every call holds with `no_champion`. The
  gate's P&L is on raw WMT returns, close t+1 to close t+2; SPY and XLP residuals feed only the
  cross-correlation and Granger evidence.
- Source: owner, 2026-11-20 (survey: "Champion gate"); definitions in
  agents/evidence/2026-11-20/parity/workato-definitions.md
- Priority: must
- Success: equal daily inputs give equal gate numbers on both builds; a failed gate leaves no traded
  champion.
- Acceptance: Databricks: `tests/unit/test_gate.py` passes and fails on base
  (agents/evidence/2026-11-20/champion-gate/control-on-base.txt); after deploy, `app.v_ui_status`
  shows the newest run's gate. Workato: verdict `no_champion` live on `backend`.
- Applies: both

### REQ-012 The estimated price on a buy or sell
- Statement: A buy or sell call carries `est_price`: the last visible WMT close times (1 + the
  champion backtest's average next-session return for that side, net of the 0.001 cost, kept as a
  price move), compounded once per session to the target day, with its basis stored. There is no
  estimate on a hold, under `no_champion`, with fewer than 30 backtest trades on that side, or when
  the net move has the wrong sign for the call (`no_edge_after_costs`). A sell's estimate sits below
  the close. It is a stated derivation, not a forecast.
- Source: owner, 2026-11-20 (survey: "Estimated price"; "Compound per session (Recommended)", "Net,
  raw price change (Recommended)", relayed by Workato)
- Priority: must
- Success: every buy and sell row has `est_price` and its basis, or a reason code in its place.
- Acceptance: Databricks: `tests/unit/test_estimate.py` passes and fails on base
  (agents/evidence/2026-11-20/champion-gate/control-on-base.txt). Workato: its estimate tests pass.
- Applies: both

### REQ-013 Intraday bars, display only
- Statement: WMT's 60-minute bars from Yahoo, fetched hourly inside a session, kept for the last 5
  sessions and shown beside the calls with their `est_price`. The bars never feed the backtest, the
  gate or the score.
- Source: owner, 2026-11-20 ("use some of our 22 calls/day to gather hourly prices during the
  trading hours, display them alongside our calls, and also display our estimated price (which
  triggered the call)"; survey: "Intraday bars")
- Priority: must
- Success: the UI shows the bars and the calls on one chart; no model input reads the bars table.
- Acceptance: Databricks: `tests/unit/test_intraday.py` and `tests/unit/test_intraday_display_only.py`
  pass (agents/evidence/2026-11-20/intraday/suite.txt); after deploy, App `#/intraday` shows bars.
  Workato: the test pinning `ws_prices_intraday` out of the score passes.
- Applies: both

### REQ-014 The metro study
- Statement: The stock is tested against each of the 50 metros and against combinations of them,
  with the owner's example combination tested by name, on a frozen pick and a held-out span.
- Source: owner, 2026-11-18 ("examine stock price for any patterns against each of the 50
  locations...")
- Priority: could
- Success: a report on WMT names each pick, its holdout result and the multiple-test correction.
- Acceptance: Databricks: the study reruns on WMT after the ERA5 fetch ends; the CDW run is
  agents/evidence/2026-11-18/metro-analysis/report.md.
- Applies: databricks

### REQ-015 Mechanical teardown and recreation
- Statement: Each project can be torn down and recreated from its repository and the local archive
  with no agent reasoning, every step checked, safe to rerun, leaving nothing behind.
- Source: owner, 2026-11-18 ("Once complete and verified, will the local folder have everything it
  needs to fully, mechanically (no agent reasoning) recreate the databricks project from
  scratch?..."); Workato: "the objective is mechanical recreation of the project, with no agentic
  reasoning required"
- Priority: must
- Success: one teardown leaves no project object; one recreate command rebuilds the project; both
  verifies pass; a rerun of either writes nothing new.
- Acceptance: Databricks: `python -m weather_signal.deploy.proof run --yes --out <dir>` then
  `proof verify` and `proof verify-agent` PASS (agents/evidence/2026-11-19/proof-2/, passed
  2026-11-19 from `main`; a rerun after the ERA5 fetch is open). Workato: `./wk proof` passes in a
  scratch folder and in place on `backend`.
- Applies: both

### REQ-016 Provisioning needs no data
- Statement: Provisioning deploys the application and starts it with whatever history the archive
  holds; it never waits for a complete archive.
- Source: owner, 2026-11-18 ("just because you don't have the data doesn't mean you can't tear down
  and reprovision the databricks application, load whatever data we have, and start it..."); Workato:
  "why are we waiting for an archive? provisioning the application should not require any data at
  all..."
- Priority: must
- Success: a recreate from a partial archive finishes and serves calls.
- Acceptance: Databricks: bootstrap's preflight prints each source's spans and the 2026-11-19 proof
  seeded 91 of 91 files from a partial archive (agents/evidence/2026-11-19/proof-2/bootstrap.log).
  Workato: push-history accepts a partial manifest.
- Applies: both

### REQ-017 Catch-up after the archive load
- Statement: After the history is pushed, each build fetches what the archive lacks, from its last
  record to now, then fits and scores.
- Source: owner, 2026-11-19 ("the provisioning process will deploy the app to databricks, and then
  push up the historical data. the app still needs to fetch historical data from the last archive
  record to current, so that job needs to stay- it just needs to execute after the data load");
  Workato, 2026-11-19 ("...The app will then backfill historical data from the data's last date to
  current, then run its pattern algorithm, then run its projection.")
- Priority: must
- Success: after a recreate, each source is fresh to its bound; a failed range fails the job.
- Acceptance: Databricks: the catch-up run's report in the bootstrap log and `proof verify`'s
  freshness checks (agents/evidence/2026-11-19/proof-2/). Workato: `ws_backfill` then fit in `wk proof`.
- Applies: both

### REQ-018 One archive for both builds
- Statement: `~/Developer/tempstock/data` holds the complete raw history once, for both builds, as a
  plain local folder. The local fetcher is the only writer of `raw/`; the builds read it and write
  nothing into it, except Workato under `data/workato/`.
- Source: owner, 2026-11-18 ("The goal of ~/Developer/tempstock/data is for both databricks and
  workato to have the complete set of historical data for future provisioning."; "just write it to
  the tempstock/data folder. no symlink")
- Priority: must
- Success: every file in `manifest.json` matches its sha256, and no build writes outside its area.
- Acceptance: a manifest check over `raw/` passes; bootstrap's seed and Workato's push-history check
  both hashes.
- Applies: both

### REQ-019 The fetcher stays outside the repositories
- Statement: The raw history fetcher lives in `~/Developer/tempstock/data/fetch`, outside both
  repositories. Each repository keeps its own jobs that fetch live prices and weather.
- Source: owner, 2026-11-19 ("the code moves into the data folder, so that this repo is solely about
  the project itself..."); owner, 2026-11-20 ("do not move the fetcher... it's plumbing that we'd not
  have to use with a real customer- their data would already be accessible.")
- Priority: should
- Success: no history-fetch command in either repository.
- Acceptance: Databricks: `docs/operations.md` names the fetcher's home, and the local-fetch lane
  removed the repository's history fetch commands.
- Applies: both

### REQ-020 The platform boundary
- Statement: The calculations each model makes belong to its platform. The archive supplies raw data;
  each build derives its own index, normals, features, signal and backtest.
- Source: owner, 2026-11-18 ("the calculations that databricks and workato's models make belong in
  those platforms...")
- Priority: must
- Success: neither build reads a table the other derived.
- Acceptance: Workato reads only `raw/` and `manifest.json`; Databricks derives its normals and index
  in its pipeline (`docs/design.md`, Schemas).
- Applies: both

### REQ-021 The rows format, schema version 1, one builder
- Statement: A shared rows format, plain JSON with no enrichment, as `design/contracts.md` defines.
  Databricks builds the converter; Workato reads it. Only one subagent owns the build.
- Source: owner, 2026-11-20 ("...the shared row format needs to work for both, so make sure you align
  on the shape, and only one of you should build it; I don't care which, but only one subagent should
  own it."); Workato survey: "Accept as settled (Recommended)"
- Priority: must
- Success: `rows/` holds the three file families with schema version 1; Workato's push-history
  switches to it.
- Acceptance: `tempstock-fetch rows build` tests pass in the data folder, a manifest check over
  `rows/` passes, and `wk push-history` runs from `rows/`.
- Applies: both

### REQ-022 Yahoo's full history, fetched once
- Statement: After the ERA5 fetch ends, the local fetcher makes one full-history Yahoo call each for
  WMT, SPY and XLP; CDW and XLK then leave `rows/`.
- Source: owner, 2026-11-20 ("Yes, 3 calls once")
- Priority: should
- Success: three Yahoo envelopes land, and `rows/yahoo/` holds only WMT, SPY and XLP.
- Acceptance: the fetcher's ledger records three Yahoo calls; `manifest.json` lists the envelopes.
- Applies: both

### REQ-023 Fetch changes are coordinated
- Statement: Every change to the shared fetch, in format or source, is announced to the other session
  before it lands.
- Source: owner, 2026-11-20 ("coordinate any changes to the data fetch process (formatting,
  source)...")
- Priority: must
- Success: each fetch change has a message to the other Lead dated before its merge.
- Acceptance: the change's record in each repository's `decisions.md` or journal names the message.
- Applies: both

### REQ-024 The Alpha Vantage budget
- Statement: Each build has its own free Alpha Vantage key and calls it every hour, never past 25 a
  day; a ledger refuses the 26th.
- Source: owner, 2026-11-17 ("alphavantage should call every hour- that's why they allow 25
  calls/day"; "Alpha Vantage, 22 CDW + 2 (Recommended)"); 2026-11-18 (Workato gets its own key)
- Priority: must
- Success: no day spends more than 25 calls on one key.
- Acceptance: Databricks: the ledger tests pass and the ledger shows at most 24 calls a day. Workato:
  "Second free key (Recommended)" in force.
- Applies: both

### REQ-025 One repository per platform, `main` only
- Statement: One private repository per platform under `~/Developer/tempstock/`, code at the root
  beside `agents/`. `main` is the only branch; lanes branch from and merge into it, and the final
  teardown and reprovision runs from it.
- Source: owner, 2026-11-18 ("I want a single project repo for databricks..."; "Code at the root
  (Recommended)"); owner, 2026-11-19 ("You should run the final teardown/reprovision from main,
  which should be the only branch.")
- Priority: must
- Success: each repository has one long-lived branch, and its proof names a `main` commit.
- Acceptance: `git branch -r` lists only `main`, and the proof's record says it ran from `main`
  (Databricks: agents/history.md, stage 7, and `state/decisions.md`, 2026-11-19).
- Applies: both

### REQ-026 Personal, non-commercial and credited
- Statement: The demo is personal and non-commercial. Open-Meteo is credited (CC BY 4.0) wherever
  its data shows. Price rows from Alpha Vantage and Yahoo never go public, in any format.
- Source: owner, 2026-11-17 ("Free Open-Meteo tier, credited (Recommended)"; "Yes, personal demo
  (Recommended)")
- Priority: must
- Success: every page that shows weather credits Open-Meteo; no public tree holds a real price row.
- Acceptance: the README and UI carry the credit; the public release's scan finds no real price
  fixture.
- Applies: both

### REQ-027 No secrets in the record
- Statement: No key, token or credential in a repository, argv, a log, evidence or a page. Keys stay
  in files under `~/.config/`, a secret scope or the keychain.
- Source: owner, 2026-11-17 (the Alpha Vantage key file; "Key stays in that file or a secret scope,
  never in argv, logs or the repo")
- Priority: must
- Success: a secret scan of each tree finds nothing.
- Acceptance: Databricks: the deploy-ready break review found the secret in no argv, line or file
  (agents/targets/weather-signal/products/deploy-ready/review-break-r1.md); the public release scans
  its staged tree.
- Applies: both

### REQ-028 Every claim names its run
- Statement: Every claim in a presentation names the run behind it; a claim with no run is cut.
- Source: brief (Outputs, Presentation and delivery)
- Priority: should
- Success: every number in the deck has a row in a claims file with a source and status.
- Acceptance: Databricks: `presentation/claims.md` lists each claim with its source; the Editor's
  last round had no must-fix (agents/evidence/2026-11-20/presentation/editor-r5.md).
- Applies: both

### REQ-029 Free Edition and no cost
- Statement: Databricks Free Edition, signed up directly, with no AWS and no cost beyond the Claude
  subscription.
- Source: owner, 2026-11-17 ("no aws- use databricks cloud directly"; "I've chosen the free forever
  databricks.com plan, so there should be no cost beyond my local claude subscription.")
- Priority: must
- Success: $0 spent beyond the Claude plan.
- Acceptance: the workspace is Free Edition, and no paid resource is in the bundle.
- Applies: databricks

### REQ-030 The agent runs on the Mac, on the subscription
- Statement: The hourly agent runs on the owner's Mac on the Claude Agent SDK and the Claude
  subscription, reaching Claude through Unity Gateway first and the direct route only when a
  pre-check fails before the prompt is sent; crewkit owns the subscription-or-key choice.
- Source: owner, 2026-11-17 ("Claude Agent SDK (Recommended)"; "Gateway first, direct fallback
  (Recommended)"; "Fall back only before the prompt"; "crewkit should manage the key or subscription
  choice/config")
- Priority: must
- Success: each agent run records its route, and a gateway call is logged in
  `system.ai_gateway.usage`.
- Acceptance: `proof verify-agent` passes (agents/evidence/2026-11-19/proof-2/verify-agent.md);
  the gateway probe measured a relayed call
  (agents/targets/weather-signal/products/gateway-probe/findings.md).
- Applies: databricks

### REQ-031 Haiku hourly, Sonnet on demand
- Statement: The hourly agent uses Haiku; Sonnet answers on demand in Claude Code.
- Source: owner, 2026-11-17 ("Haiku 5.5 hourly, Sonnet on demand (Recommended)")
- Priority: should
- Success: agent runs record a Haiku model.
- Acceptance: the agent's config names Haiku, and `agent_runs` rows record it.
- Applies: databricks

### REQ-032 Least-privilege principals
- Statement: Jobs run as a service principal; the agent has its own principal that reads and writes
  only its tables; a read-only principal serves Claude Code's MCP route on the `v_ui_*` views only.
- Source: owner, 2026-11-17 ("Try a service principal (Recommended)"; "Try a second principal, fall
  back to one"; "Create the read-only principal")
- Priority: should
- Success: the reader's CREATE and INSERT are refused; the agent cannot write signal tables.
- Acceptance: the grant tests pass, and bootstrap creates the principals by name.
- Applies: databricks

### REQ-033 Claude Code over governed data
- Statement: On demand, Sonnet in Claude Code on the Mac reads the `v_ui_*` views through the managed
  MCP server; the App stays read-only and holds no Claude credential.
- Source: owner, 2026-11-17 ("Claude Code + MCP on the Mac")
- Priority: could
- Success: one Claude Code session answers from the views.
- Acceptance: a recorded MCP session in the presentation evidence.
- Applies: databricks

### REQ-034 Schema names that say what they hold
- Statement: Schemas are `<prefix>raw`, `<prefix>daily`, `<prefix>signals` and `<prefix>app`, plus
  `ops`. The docs map raw to bronze, daily to silver, signals and app to gold.
- Source: owner, 2026-11-18 ("raw / daily / signals / app (Recommended)"); owner, 2026-11-20 ("Keep
  names, map in docs")
- Priority: must
- Success: the bundle creates those schemas, each carrying its tier in its comment.
- Acceptance: `databricks bundle validate` passes, and `docs/design.md` (Schemas and medallion tiers)
  holds the map.
- Applies: databricks

### REQ-035 A workspace Git folder on `main`
- Statement: A Git folder of the repository on `main` under the owner's workspace home, kept on
  `main` by bootstrap's last phase.
- Source: owner, 2026-11-20 ("Yes, both")
- Priority: should
- Success: the folder exists at `/Workspace/Users/<user>/<repo>` and reads `main`'s head.
- Acceptance: bootstrap's `gitfolder` phase prints done, and the folder's head matches
  `git ls-remote`.
- Applies: databricks

### REQ-036 The public release
- Statement: A public repository of code only, plus a redacted deck: `src`, `app`, `aibi`,
  `resources`, `tests`, `docs`, `scripts`, the README and a redacted `presentation/`. `agents/` stays
  private, the Yahoo and Alpha Vantage fixtures become synthetic, and the staged tree is rescanned. It
  publishes as one clean commit of `main` under the noreply author; the private repository keeps its
  history.
- Source: owner, 2026-11-20 ("Public, fresh history"; "Code only, plus redacted deck")
- Priority: must
- Success: the public repository has one commit, no `agents/`, no real price row and no secret.
- Acceptance: the staged tree's scan is clean and the public repository's file list matches the
  ruling.
- Applies: databricks

### REQ-037 crewkit is the harness, and public
- Statement: The crew runs on crewkit, which is public so a reviewer can install it.
- Source: owner, 2026-11-17 ("Make crewkit public"); owner, 2026-11-20 ("Make crewkit public too";
  a fresh single-commit history)
- Priority: should
- Success: crewkit is public, and each build pins a public tag.
- Acceptance: crewkit is public at v0.16.2 or later and `pyproject.toml` pins it.
- Applies: both

### REQ-038 The visual deck and the walkthrough
- Statement: An 11-slide deck with speaker notes, reviewed by the owner, then a recorded walkthrough
  after the App screenshots are retaken and two Genie questions rehearsed.
- Source: brief (Outputs, Presentation and delivery)
- Priority: should
- Success: the owner has reviewed the deck and the walkthrough is recorded.
- Acceptance: the owner's word on the deck, and the recording's path in evidence.
- Applies: databricks

### REQ-039 Workato's setup choices
- Statement: Workato has its own Alpha Vantage key; the earlier WMT/Bentonville recipes are stopped
  and archived, nothing deleted; the dashboard is a local page on the Mac with the API key off the
  page, wired to the live API; the crew makes tables, recipes and endpoints through the Developer API,
  with each recipe's JSON versioned.
- Source: owner, 2026-11-18, in Workato's `decisions.md` ("Second free key (Recommended)", "Stop and
  archive (Recommended)", "Local page on the Mac (Recommended)", "Crew via the API (Recommended)",
  "wire the dashboard to the live API")
- Priority: must
- Success: each choice holds on `backend`.
- Acceptance: `wk verify` passes.
- Applies: workato

### REQ-040 Tearing down `backend` needs the owner's word
- Statement: The proof tears `backend` down in place, and each teardown of `backend` needs the
  owner's word.
- Source: owner, 2026-11-19, in Workato's `decisions.md` ("Tear down backend in place")
- Priority: must
- Success: no teardown of `backend` runs without `--owner-approved`.
- Acceptance: the guard refuses `backend` and the project folder without `--owner-approved`.
- Applies: workato

### REQ-041 Workato's quality bar
- Statement: "Continue until all issues are fixed and code is enterprise-grade, structurally sound,
  and free of major defects. The project should reflect best practices for workato projects."
- Source: owner, 2026-11-19, in Workato's `decisions.md`
- Priority: must
- Success: an independent review of `main` finds no must-fix.
- Acceptance: Workato's last independent review and the Lead's reproduction.
- Applies: workato

### REQ-042 A complete teardown
- Statement: A teardown is complete when nothing live is left. Agent skills in Workato's Trash count
  as removed and are reported as "in Trash", not as leftovers.
- Source: owner, 2026-11-20, in Workato's `decisions.md` ("yes, add it to the cold-start lane")
- Priority: must
- Success: the leftover sweep after a teardown reports nothing live.
- Acceptance: `wk proof`'s leftover sweep passes.
- Applies: workato

### REQ-043 Alerts to the owner by email
- Statement: Workato's health check emails the owner; the address lives only in
  `~/.config/tempstock/alerts.json` (mode 600, untracked).
- Source: owner, 2026-11-20, in Workato's `decisions.md` ("Email to my address")
- Priority: should
- Success: a failed health check sends one email.
- Acceptance: `ws_health` runs hourly at :50 and its alert reaches the owner.
- Applies: workato

### REQ-044 API access policies
- Statement: `ws_dashboard_read` (120 requests a minute, 100,000 per 30 days) for the dashboard's
  client and `ws_pusher_write` (60 a minute, 10,000 per 30 days) for the provisioner's; `wk` assigns
  them and `verify` checks them.
- Source: owner, 2026-11-20, in Workato's `decisions.md` (made in the UI)
- Priority: should
- Success: both clients carry their policy.
- Acceptance: `wk verify` checks both assignments.
- Applies: workato

### REQ-045 The project lifecycle
- Statement: `wk` finds or creates the project TempStock Demo by name, the guard protects it by name,
  `wk teardown --project` sits behind owner approval, and a proof runs from an empty workspace.
- Source: owner, 2026-11-20, in Workato's `state/state.md` (queued on the owner's word; not yet in its
  `decisions.md`)
- Priority: should
- Success: a proof from an empty workspace creates the project and passes.
- Acceptance: the project-lifecycle lane's proof.
- Applies: workato

## Out of scope

- Investment-grade recommendations. The calls are a demo, not advice.
- Enrichment in the rows format.
- Closing the two parity gaps nobody has ruled on: Databricks keys normals by day of year (a leap
  year shifts every day after 28 February, and 31 December has no normal) and targets calendar days.
- Workato's public release and deck: no ruling is recorded.
- A paid Databricks workspace and `prod` deployment.

## Assumptions and open items

No requirement is `assumed`; each cites a ruling or the brief.

- REQ-028 and REQ-038 rest on the brief, not on an owner quote; the owner's adoption confirms them.
- REQ-012's survey answers and REQ-013's source ("Yahoo hourly bars (Recommended)") were asked in the
  Workato session and relayed; Databricks' `decisions.md` holds the ruling, not the survey.
- REQ-039 to REQ-045 cite Workato's record; their evidence paths are Workato's to add.
- REQ-045 is in Workato's `state.md` only, not yet in its `decisions.md`.
- REQ-015: the owner chose on 2026-11-18 a final acceptance on a second Free Edition workspace from
  `docs/install.md` alone ("Prefixes now, 2nd later (Recommended)"). The 2026-11-19 proof ran on dev
  from `main` instead. Whether the second-workspace run is still wanted is open.
- REQ-016: the owner's "pattern analysis can always just use half of the available history" set the
  first training split; the champion fix (REQ-010) replaced the split with the walk's latest refit.

## Changes

A change after sign-off is a CR entry, written by `crewkit sdlc change`, approved by
`crewkit sdlc approve CR-<n>`.

## Sign-off

Unsigned. The owner reads this file and signs it with `Kind: adopted`.

| Rev | Date | Approver | Kind | Words | Hash |
|---|---|---|---|---|---|
