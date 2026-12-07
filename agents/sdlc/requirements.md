---
status: amended
rev: 2
shared_with: ~/Developer/tempstock/workato/agents/sdlc/requirements.md
signed_reqs: REQ-001=4b149a13b42e REQ-002=7249c701f48d REQ-003=5c2c3f04eac7 REQ-004=1b5be3dcb008 REQ-005=b5e3d78d2047 REQ-006=2ff6f8273016 REQ-007=8efdbf2869c3 REQ-008=954d2c285980 REQ-009=d2a878f8e6f8 REQ-010=159c2879305c REQ-011=e6632a6e0cda REQ-012=1199996d598c REQ-013=b9ea5b9ec00a REQ-014=fddbdb229ce8 REQ-015=efc84df057fe REQ-016=20d51f616bf8 REQ-017=f00820f3c932 REQ-018=33aedf3819c2 REQ-019=f8f6ae0d216f REQ-020=abbf6c399117 REQ-021=d191ac1fbb9a REQ-022=509c84e9e667 REQ-023=e195c521e979 REQ-024=f0726b845606 REQ-025=21efa68cfa8c REQ-026=daae594145cc REQ-027=90328bae5200 REQ-028=d7b756b0f7dd REQ-029=69a5e5a5fefd REQ-030=7cee91de60d6 REQ-031=cdc72ecd2f32 REQ-032=17950cd8bb3a REQ-033=6278b9712da9 REQ-034=87cda2132b0c REQ-035=d673fd682c3c REQ-036=7b9ded0fa4ba REQ-037=f1689e7d7fbe REQ-038=c70162b3010f REQ-039=0fa4194cc19c REQ-040=22553f726b71 REQ-041=8c7a0346890f REQ-042=1f6b56cd62e5 REQ-043=625bf0aa8114 REQ-044=494481785910 REQ-045=f84cf66cda84 REQ-046=64109509eb5f *=e3b0c44298fc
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
the other workspaces, times in MST) stay in `decisions.md` and are not requirements. An acceptance
that names `wk verify` or `proof verify` claims only the checks that tool prints.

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
  (agents/targets/weather-signal/products/bootstrap/review-break-r4.md). Workato: the 2026-11-19
  backend proof's counts, WMT 9,030 bars from 1991-01-02, SPY 8,510, XLP 7,014
  (`agents/evidence/2026-11-19/backend-proof/`); `wk verify` checks neither tickers nor first dates.
- Applies: both

### REQ-003 A seven-day outlook
- Statement: Each hourly run calls seven targets from decision day D, the UTC date of as_of − 5 h
  (P = 30), and drops any target before as_of's UTC date. Databricks counts seven calendar days
  from D; Workato counts seven XNYS sessions on or after D. A target six or more calendar days past
  D holds with `horizon_unavailable`, since the forecast does not reach it.
- Source: owner, 2026-11-17 ("7 days (Recommended)")
- Priority: must
- Success: each hourly run writes seven targets per its build's rule, and six for a run from 00:00Z
  to 05:00Z (5 pm to 10 pm MST), when D is the previous day. Measured on Workato: the 6:30 pm MST
  run of 2026-11-19 wrote six (Workato `agents/evidence/2026-11-20/backend-deploy-2/live-1.txt`).
- Acceptance: Databricks: `tests/unit/test_decision_day.py` (`test_horizons`) passes;
  `proof verify` counts 7 rows in `signals.signal` after the first scheduled score
  (agents/evidence/2026-11-19/proof-2/verify.md) and has no outlook check by name. Workato:
  `app/tests/test_score.py` (`test_decision_day_and_horizons`,
  `test_targets_are_the_next_seven_sessions_never_a_closed_day`) passes; `wk verify` does not check
  targets.
- Applies: both

### REQ-004 Coded reasons, and Claude may only downgrade
- Statement: Every call carries a coded reason. Claude explains the call and may downgrade it to hold;
  it never flips a call and has no way to name an action. A deterministic model decides.
- Source: brief (Purpose); owner, 2026-11-17 ("Tools (Recommended)")
- Priority: must
- Success: no agent row changes a buy to a sell or the reverse; every rationale names its row's code.
- Acceptance: Databricks: the agent suite passes and `proof verify-agent` passes
  (agents/evidence/2026-11-19/proof-2/verify-agent.md); `docs/agent.md` states the rule. Workato: the
  submit skill refuses a rationale that names none of its row's codes (`app/steps/agent.py`,
  `app/tests/test_agent.py`); `wk verify` checks that no agent run flipped a call (measured: 0 flips
  over 23 runs, `agents/evidence/2026-11-20/backend-deploy-2/verify-2.txt`).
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
  (agents/evidence/2026-11-19/app-check/). Workato: partly met. The History screenshot shows both
  series, call dots and both y-axes titled with units
  (`agents/evidence/2026-11-20/dashboard-fixes/screens/history-1440-dark.png`); the x-axis carries
  dates but no title, and the forecast chart is on the separate Outlook page. No check against the
  spec is recorded.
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
  net backtest against its shuffle p95 (measured,
  `agents/evidence/2026-11-20/backend-deploy-2/verify-2.txt`); the History page states "no model
  passed its significance test"
  (`agents/evidence/2026-11-20/dashboard-fixes/screens/history-1440-dark.png`).
- Applies: both

### REQ-008 Normals from 1961 to 1990
- Statement: Temperature normals cover 1961 to 1990, strictly before the first traded day.
- Source: owner, 2026-11-18 (switch to WMT; normals move to 1961-1990). Workato took it as a Lead
  ruling under the platform boundary.
- Priority: must
- Success: the normals table records 1961-1990 as its period, and no scored year feeds a normal.
- Acceptance: Databricks: after the ERA5 fetch lands 1986, a bootstrap rerun and a read of
  `dev_signals.normals` show period 1961-1990 (today dev reads 1991-2006,
  agents/evidence/2026-11-20/presentation/wmt-backtest-staleness.txt). Workato: `nmc-1961-1990` live
  with 365 rows (measured, `agents/evidence/2026-11-20/backend-deploy/05-normals-count.txt`), built
  from whatever years of 1961-1990 are stored, ten at least (`app/DESIGN.md`). The archive lacks 1986
  (`agents/evidence/2026-11-20/project-lifecycle/run.log`), and the live year count is not recorded:
  that all stored years feed it is expected, not measured.
- Applies: both

### REQ-009 A stale input holds
- Statement: A call whose observed input is older than its build's freshness bound holds with a
  stale code instead of trading on it.
- Source: owner, 2026-11-20 ("address the known/open issues")
- Priority: should
- Success: Databricks: no call trades on an observed input older than 14 days (`stale_input`).
  Workato: a call holds with `stale_prices` when a WMT, SPY or XLP close its features need from the
  sessions before D is not visible, and with `stale_forecast`, `no_normal`, `forecast_quarantined`,
  `stale_unknown` or `horizon_unavailable` (`app/steps/score.py`, `freshness`).
- Acceptance: Databricks: the backtest-stale tests pass and fail on base
  (agents/evidence/2026-11-20/backtest-stale/control-on-main.txt). Workato: `app/tests/test_score.py`
  (`test_forecast_not_yet_known_is_stale`, `test_missing_prices_are_stale_prices`) passes. `wk
  verify`'s freshness lines check pipeline events within 2 h, not that a call holds.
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
- Statement: The held-out backtest's net total P&L (the sum of daily net simple returns, unit
  notional, uncompounded, net of 0.001 per position day) must be greater than the 95th percentile of
  200 shuffles of its positions in calendar-year blocks, charged the same cost (seed 0), and greater
  than zero, or every call holds with `no_champion`. The
  gate's P&L is on raw WMT returns, close t+1 to close t+2; SPY and XLP residuals feed only the
  cross-correlation and Granger evidence.
- Source: owner, 2026-11-20 (survey: "Champion gate"; Databricks scope: build the champion fix, the
  gate, est_price and intraday bars for parity with Workato); definitions in
  agents/evidence/2026-11-20/parity/workato-definitions.md
- Priority: must
- Success: both builds apply the same gate rule by the same method; a failed gate leaves no traded
  champion. The numbers need not be equal: the walks start on different days and the shuffle draws
  differ, so the bands match in method, not draw for draw (Workato `app/DESIGN.md`, Pattern stage;
  FB-017).
- Acceptance: Databricks: `tests/unit/test_gate.py` passes and fails on base
  (agents/evidence/2026-11-20/champion-gate/control-on-base.txt); after deploy, `app.v_ui_status`
  shows the newest run's gate. Workato: `app/tests/test_model_gate.py` passes, and `wk verify`'s
  model-gate line on `backend` reads it (measured: no champion; newest fit not_above_shuffles, net
  total_pnl -1.6208 against shuffle p95 -1.1361, percentile 80.5 of 200,
  `agents/evidence/2026-11-20/backend-deploy-2/verify-2.txt`).
- Applies: both

### REQ-012 The estimated price on a buy or sell
- Statement: A buy or sell call carries `est_price` = close × (1 + mean_gross − pos × 0.001)^sessions,
  where close is the last WMT close visible at the call, mean_gross the mean raw WMT return (close
  t+1 to close t+2) over the champion backtest's days on that side, pos +1 for a buy and −1 for a
  sell, and sessions the exchange sessions after the close's date up to the target; so a buy's
  expected rise and a sell's expected fall each shrink by the cost. Its basis is stored. There is no
  estimate on a hold (`hold`), under `no_champion`, with fewer than 30 backtest trades on that side
  (`few_trades`), with a basis from a fit other than the deployed one (`no_basis`), when the net move
  has the wrong sign for the call (`no_edge_after_costs`: a buy's move ≤ 0, a sell's ≥ 0), or with no
  visible close (`no_close`); the reason is stored in its place. The agent is never given the
  estimate. It is a stated derivation, not a forecast.
- Source: owner, 2026-11-20 (survey: "Estimated price"; "Compound per session (Recommended)", "Net,
  raw price change (Recommended)", relayed by Workato)
- Priority: must
- Success: every buy and sell row has `est_price` and its basis, or a reason code in its place.
- Acceptance: Databricks: `tests/unit/test_estimate.py` passes and fails on base
  (agents/evidence/2026-11-20/champion-gate/control-on-base.txt); `signal/estimate.py` names the six
  reason codes, and the agent's `fn_agent_inputs` carries no `est_` column. Workato:
  `app/tests/test_estimate.py` passes; on `backend` the score writes `est_basis` on every row
  (measured: the 12:30 pm MST run holds with `{"reason": "no_champion"}`,
  `agents/evidence/2026-11-20/backend-deploy-2/live-1.txt`). Neither build has produced a priced
  estimate live, since no champion has passed the gate.
- Applies: both

### REQ-013 Intraday bars, display only
- Statement: WMT's 60-minute bars from Yahoo's chart endpoint, fetched at :05 each hour while an
  XNYS session is open plus one run up to an hour after the close for the final bar, kept for the last
  5 sessions and shown beside the calls with their `est_price`; a failed fetch is skipped, not
  retried. They cost no Alpha Vantage call: Alpha Vantage refused intraday as premium on Workato's
  key, and its schedule is unchanged. The bars never feed the backtest, the gate or the score.
- Source: owner, 2026-11-20 ("use some of our 22 calls/day to gather hourly prices during the
  trading hours, display them alongside our calls, and also display our estimated price (which
  triggered the call)"; survey: "Intraday bars"); Workato survey: "Yahoo hourly bars (Recommended)",
  after Alpha Vantage refused TIME_SERIES_INTRADAY at 9:54 am MST
- Priority: must
- Success: the UI shows the bars and the calls on one chart; no model input reads the bars table.
- Acceptance: Databricks: `tests/unit/test_intraday.py` and `tests/unit/test_intraday_display_only.py`
  pass (agents/evidence/2026-11-20/intraday/suite.txt); after deploy, App `#/intraday` shows bars.
  Workato: `app/tests/test_intraday_isolation.py` passes; the bars land on `backend` (measured: 33
  rows after the 12:05 pm MST run, `agents/evidence/2026-11-20/backend-deploy-2/intraday-1.txt`).
  Not met: the UI cannot show them yet, since `GET /api/intraday` answers 401
  (`backend-deploy-2/verify-2.txt`).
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
  2026-11-19 from `main`; a rerun after the ERA5 fetch is open). Workato: `./wk proof` passed in
  place on `backend` from `main` eaa5d1d on 2026-11-19 (`agents/evidence/2026-11-19/backend-proof/`)
  and in a scratch folder on 2026-11-20 (`agents/evidence/2026-11-20/proof-coldstart/run.log`, exit
  0). The in-place proof predates the gate, the estimate and intraday; `backend` today fails verify
  91/93.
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
  current, then run its pattern algorithm, then run its projection."); owner, 2026-11-21 ("Bootstrapping both apps uses the data archive. From then on, the apps need to be independent and self sufficient.")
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
  have to use with a real customer- their data would already be accessible."); owner, 2026-11-21 ("Bootstrapping both apps uses the data archive. From then on, the apps need to be independent and self sufficient."),
  which allows each app's own catch-up, Workato's Yahoo price history included
- Priority: should
- Success: no local history-fetch command in either repository. Workato's app fetches from Yahoo
  the price history its archive push lacks, inside `ws_backfill` and `ws_prices_history`.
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
- Statement: A shared rows format, plain JSON with no enrichment, as `design/contracts.md` defines;
  each platform derives its own values from the plain rows. Databricks builds the converter; Workato
  reads it. Only one subagent owns the build.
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
- Statement: Every change to a fetch, in format or source, is announced to the other session before
  it lands, including each build's own fetches such as Workato's Yahoo calls.
- Source: owner, 2026-11-20 ("coordinate any changes to the data fetch process (formatting,
  source)..."); Workato's `decisions.md`, 2026-11-20, "Shared rows format"
- Priority: must
- Success: each fetch change has a message to the other Lead dated before its merge.
- Acceptance: the change's record in each repository's `decisions.md` or journal names the message.
  Workato's notice of 2026-11-21: its app fetches from Yahoo by itself (`ws_prices_history`,
  `ws_backfill`, and 60m WMT bars in `ws_prices_intraday`) and never touches the archive or the
  fetcher's quota.
- Applies: both

### REQ-024 The Alpha Vantage budget
- Statement: Each build has its own free Alpha Vantage key and calls it every hour, never past 25 a
  day. Databricks: a slot ledger refuses any call past 24 a day (`ingest/av_ledger.py`). Workato:
  one call per UTC hour, at most 24 a day (22 SPY, 23 XLP, other hours WMT unless SPY or XLP missed
  its bar), and a proof holds its scratch `ws_prices_av` stopped (`--hold`); it has no ledger.
- Source: owner, 2026-11-17 ("alphavantage should call every hour- that's why they allow 25
  calls/day"; "Alpha Vantage, 22 CDW + 2 (Recommended)"); 2026-11-18 (Workato gets its own key)
- Priority: must
- Success: no day spends more than 25 calls on one key.
- Acceptance: Databricks: the ledger tests pass and the ledger shows at most 24 calls a day. Workato:
  the connection `ws_alphavantage` reads its own key file (`verify-2.txt`: connection success), and
  `app/tests/test_price_slot.py` and `test_http_budget.py` pass. Not shown: no record counts a day's
  calls, and on 2026-11-19 a scratch run spent 6 calls on the same key, never reconciled (Workato
  `state/state.md`, pattern lane).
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
  (Databricks: agents/history.md, stage 7, and `state/decisions.md`, 2026-11-19. Workato: the remote
  holds only `origin/main`; the 2026-11-19 proof ran from `main` eaa5d1d, decisions.md 2026-11-19
  "The proof runs from main").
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
  its staged tree. Workato: `app/wkcli/redact.py` masks keys in logs and errors; the 2026-11-20
  intraday probe stored its request with `apikey=REDACTED`
  (`agents/evidence/2026-11-20/intraday/av_intraday_wmt_60min.meta.json`); a read-only pattern scan
  of Workato's 2026-11-19 and 2026-11-20 evidence for bearer tokens and keys found none (Workato
  review, 2026-11-20).
- Applies: both

### REQ-028 Every claim names its run
- Statement: Every claim in a presentation names the run behind it; a claim with no run is cut.
- Source: brief (Outputs, Presentation and delivery)
- Priority: should
- Success: every number in the deck has a row in a claims file with a source and status.
- Acceptance: Databricks: `presentation/claims.md` lists each claim with its source; the Editor's
  last round had no must-fix (agents/evidence/2026-11-20/presentation/editor-r5.md). Workato: none
  until a release or deck ruling.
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
- Acceptance: crewkit is public at v0.16.2 or later. Databricks' `pyproject.toml` pins tag v0.16.2.
  Workato pins the same tag, v0.16.2 (Workato Lead, 2026-11-21); not yet in its tree.
- Applies: both

### REQ-038 The visual deck and the walkthrough
- Statement: An 11-slide deck with speaker notes, reviewed by the owner, after the App screenshots
  are retaken and two Genie questions rehearsed. The recorded walkthrough was waived (CR, 2026-11-24).
- Source: brief (Outputs, Presentation and delivery)
- Priority: should
- Success: the owner has reviewed the deck.
- Acceptance: the owner's word on the deck.
- Applies: databricks

### REQ-039 Workato's setup choices
- Statement: Workato has its own Alpha Vantage key; the earlier WMT/Bentonville recipes are stopped
  and archived (the owner later chose to empty the Trash, which held the first build's recipes); the
  dashboard is a local page on the Mac with the API key off the
  page, wired to the live API; the crew makes tables, recipes and endpoints through the Developer API,
  with each recipe's JSON versioned.
- Source: owner, 2026-11-18, in Workato's `decisions.md` ("Second free key (Recommended)", "Stop and
  archive (Recommended)", "Local page on the Mac (Recommended)", "Crew via the API (Recommended)",
  "wire the dashboard to the live API")
- Priority: must
- Success: each choice holds on `backend`.
- Acceptance: connection `ws_alphavantage` on Workato's own key file, the dashboard reading `ws_api`
  live (`agents/evidence/2026-11-20/dashboard-live/`), and recipes and endpoints made by `wk` from
  versioned JSON (`verify-2.txt`: recipes match recipes/*.json). Nothing checks the archived
  recipes; the Trash, with all 430 TempStock Demo recipes including the first build's, was emptied on
  2026-11-20 by the owner's choice (`agents/evidence/2026-11-20/ui-tasks/README.md`).
- Applies: workato

### REQ-040 Tearing down `backend` needs the owner's word
- Statement: The proof tears `backend` down in place, and each teardown of `backend` needs the
  owner's word.
- Source: owner, 2026-11-19, in Workato's `decisions.md` ("Tear down backend in place")
- Priority: must
- Success: no teardown of `backend` runs without `--owner-approved`.
- Acceptance: `wk teardown` refuses `backend` and the project folder outright, and `wk proof
  --owner-approved <folder>` naming the folder is the one way through (`app/wkcli/teardown.py`,
  `guard`; `app/wkcli/proof.py`, `guard`).
- Applies: workato

### REQ-041 Workato's quality bar
- Statement: "Continue until all issues are fixed and code is enterprise-grade, structurally sound,
  and free of major defects. The project should reflect best practices for workato projects."
  Read as standing authority to fix, merge and deploy fixes to `backend` by `wk apply` or `wk proof`
  from `main`; a teardown of `backend` still needs the owner's word (REQ-040).
- Source: owner, 2026-11-19, in Workato's `decisions.md` (2026-11-20, "Continue to enterprise grade")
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
- Acceptance: `wk proof`'s leftover sweep passes (measured:
  `agents/evidence/2026-11-20/proof-coldstart/run.log`, leftovers ok, 8 skills in Trash). A skill whose
  recipe is gone but whose folder still exists stays a leftover and fails the sweep.
- Applies: workato

### REQ-043 Alerts to the owner by email
- Statement: Workato's health check emails the owner; the address lives only in
  `~/.config/tempstock/alerts.json` (mode 600, untracked).
- Source: owner, 2026-11-20, in Workato's `decisions.md` ("Email to my address")
- Priority: should
- Success: a failed health check sends one email.
- Acceptance: `ws_health` runs hourly at :50 (measured: ok events 9:50 am to 12:50 pm MST,
  `agents/evidence/2026-11-20/backend-deploy-2/live-2.txt`) and `wk verify` reports the recipient
  configured. Not shown: no alert email has been sent or received; one email per distinct failure
  set is expected, not measured (`agents/evidence/2026-11-20/ops-integrity/design.md`).
- Applies: workato

### REQ-044 API access policies
- Statement: `ws_dashboard_read` (id 880; 120 requests a minute, 100,000 per 30 days) for the
  dashboard's client and `ws_pusher_write` (id 881; 60 a minute, 10,000 per 30 days) for the
  provisioner's, made in the UI because the Developer API has no policy create; `wk` assigns them by
  `policy_id` in `api.json` and `push.json`, `verify` checks them, and teardown never deletes one.
- Source: owner, 2026-11-20, in Workato's `decisions.md` (made in the UI)
- Priority: should
- Success: both clients carry their policy.
- Acceptance: `wk verify` checks both assignments (measured: clients hold [880] and [881],
  `verify-2.txt`).
- Applies: workato

### REQ-045 The project lifecycle
- Statement: `wk` finds or creates the project named in `provision.json` (TempStock Demo), the guard
  protects it by name, `wk teardown --project` sits behind owner approval, and a proof runs from an
  empty workspace. Only a proof run with no TempStock project in the workspace counts, not one in a
  throwaway project.
- Source: owner, 2026-11-20, in Workato's `decisions.md` ("yes, queue it after the cold-start lane");
  owner, 2026-11-21, relayed by the Workato Lead and confirmed in the Databricks session
- Priority: should
- Success: a proof from an empty workspace creates the project and passes.
- Acceptance: a passing `wk proof` of the project-lifecycle lane from an empty workspace, merged to
  `main`. In progress, not met: the lane is unmerged (branch `project-lifecycle`), and its one proof,
  about 11:57 am MST on 2026-11-20, failed at push-history (HTTP 401 "access to this API has been
  disallowed" on the new push key), though it created and deleted its project
  (`agents/evidence/2026-11-20/project-lifecycle/run.log`). On `main` the guard still protects the
  project by id (`app/provision.json`, `project_folder_id`).
- Applies: workato

### REQ-046 Both builds are platform comparisons
- Statement: Each build is a comparison of one mission on its own platform. Neither is framed as a
  job application; verbatim quotes of the original request stay as recorded.
- Source: owner, 2026-11-20 (survey in the Workato session: "cut the line from both- they're both
  platform comparisons"); both repositories' `decisions.md`
- Priority: must
- Success: no line of the brief, the requirements or a presentation frames either build as an
  application, outside the quoted request.
- Acceptance: a read of `brief.md` and `requirements.md` finds the framing only inside the quoted
  request.
- Applies: both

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
- REQ-039 to REQ-045 cite Workato's record; paths in their Acceptance are relative to Workato's
  root.
- REQ-015: the owner chose on 2026-11-18 a final acceptance on a second Free Edition workspace from
  `docs/install.md` alone ("Prefixes now, 2nd later (Recommended)"). The 2026-11-19 proof ran on dev
  from `main` instead. Whether the second-workspace run is still wanted is open.
- REQ-016: the owner's "pattern analysis can always just use half of the available history" set the
  first training split; the champion fix (REQ-010) replaced the split with the walk's latest refit.

## Changes

A change after sign-off is a CR entry, written by `crewkit sdlc change`, approved by
`crewkit sdlc approve CR-<n>`.

### CR-001 REQ-038: walkthrough recording waived
- What: REQ-038: walkthrough recording waived
- Why: owner, survey 2026-11-24: Drop the recording requirement
- Requested by: owner
- Affects: REQ-038
- Status: approved
- Rev: 2

## Sign-off

Unsigned. The owner reads this file and signs it with `Kind: adopted`.

| Rev | Date | Approver | Kind | Words | Hash |
|---|---|---|---|---|---|
| 1 | 2026-11-21 | owner | adopted | "Approve (Recommended), survey 2026-11-21 MST" | f2040ab6166e |
| 2 | 2026-11-24 | owner | approved | "Drop the recording requirement, survey 2026-11-24 MST" | 195ad24200fb |
