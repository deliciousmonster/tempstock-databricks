# Claims and sources

Every number or factual claim in `architecture.md`, `demo-script.md` and `deck.md`, with the file that backs it. Sources are tracked paths in this repository at the merge of the presentation lane (`a73743a`) on `main` unless marked otherwise; later changes to a cited file are noted on its row. "Measured" means a run recorded in the named evidence; "read" means taken from the source or a document and not run for this write-up. `WMT` = Walmart.

Evidence added for this write-up, all in `agents/evidence/2026-11-20/presentation/`, each the App's own `measure.summary` over `workspace.dev_app.v_ui_backtest` (read-only SQL, warehouse `5614ef5d495acf76`), measured 2026-11-20 on dev: `wmt-backtest-measure.txt` (whole run, from `wmt-backtest-measure.py`) and `wmt-backtest-measure-2007on.txt` (sessions from 2007-01-01, from `wmt-backtest-measure-2007on.py`, which also prints the run id). `editor-r1.md` records the Editor's read.

| # | Claim | Where used | Source | Status |
|---|---|---|---|---|
| 1 | Hourly buy, sell or hold calls on WMT from US temperature, against SPY and XLP, on Databricks | all | `README.md` (title and first paragraph) | read |
| 2 | Free Edition workspace | deck 1, 3 | `agents/state/decisions.md` (workspace plan ruling, 2026-11-17); `agents/journal/2026-11-20.md` (Stage 1 row) | read |
| 3 | Backtest run `h0:threshold_wf:1`, 6,977 buy/sell calls, 9,030 sessions from 1991-01-10 | demo, deck 5 | `wmt-backtest-measure.txt`; run id in `wmt-backtest-measure-2007on.txt` (`run ids:`) and `docs/design.md:155` | measured |
| 4 | Whole run before stale inputs are dropped (superseded by row 6g; cited only for the notes' before-and-after): hit rate 50.7%, always-buy 50.2%, random placement of the same buys and sells has mean 49.3% and a 95% band of 48.3% to 50.4%; the share of random at or above is 0.008 (normal approximation) | demo, deck 5 | `wmt-backtest-measure.txt` (`share_random_at_or_above`; `app/ws_ui/measure.py:1-5,61`) | measured |
| 5 | 331 forecast-input calls hit 51.7% vs always-buy 52.7% (band 47.9% to 56.0%); 6,646 observed-input calls before dropping stale ones | demo, deck 5 | same (`by_input`, `trades_by_input`) | measured |
| 6 | Whole-run "half a point over always-buy" (50.67 vs 50.23) before dropping stale inputs; 50.16 vs 49.78 after, on the traded-days baseline (row 6g) | demo, deck 5 | arithmetic on rows 4 and 6g | measured |
| 6a | Sessions from 2007-01-01 (5,002 days): 4,367 calls before dropping stale ones, hit 51.75%, always-buy 52.36%, 95% random band 50.2% to 52.6%, share of random at or above 0.295; 4,036 observed-input and 331 forecast-input calls | demo, deck 5 | `wmt-backtest-measure-2007on.txt` | measured |
| 6b | Hit rate only; the plan's "walk-forward backtest with costs" has no returns or costs measured | demo, deck 1, 5, 11 | `agents/targets/weather-signal/PLAN.md:144`; `app/ws_ui/measure.py` (hit rates only) | read |
| 6c | WMT replaced the first stock tried, whose backtest also found no edge | deck 5 | `agents/brief.md` ("The mission now"); `agents/state/decisions.md` (the switch to WMT, 2026-11-18) | read |
| 6d | The dev set's `signals.normals` period is `1991-2006 (training half)`, 366 rows, so anomalies in 1991 to 2006 use normals from scored years; the design calls for 1961 to 1990, whose 1978 to 1990 years had not landed; rerun pending the local fetch | demo, deck 4, 5 | `wmt-backtest-staleness.txt` (first query: `SELECT period, count(*) FROM workspace.dev_signals.normals GROUP BY 1` returned `1991-2006 (training half)`, 366), 2026-11-20; `agents/evidence/2026-11-19/proof-2/bootstrap.log:4` | measured |
| 6e | Outlook calls come from `@champion`, one fit on the first half of the sessions (split 2006-03-03); History measures `threshold_wf` v1 refit each January | architecture, demo, deck 5 | `src/weather_signal/signal/train.py:1`; `src/weather_signal/jobs/score.py:59-69`; `docs/design.md:156-161` | read |
| 6f | Observed-input calls normally use an anomaly 8 days old (lag 8 on 7,258 of 8,641 observed-input calls; median 8); 1,369 calls from 2008-01-28 to 2013-07-03 are all buys on one reading dated 2007-12-27, up to 2,015 days old; 10 more are 15 to 30 days old | demo, deck 5, 9 | `wmt-backtest-staleness.txt` (lag percentiles, histogram, N1 query), `.py` holds the SQL; `docs/design.md:165-168` | measured |
| 6g | Stale-dropped (observed lag over 14 days; cut chosen just above the normal 8-day lag and its 11 to 14 day holiday cases): always-buy and the band taken over the sessions with a fresh input only (7,651 days whole run, 3,623 from 2007): whole run 5,598 calls, hit 50.16% vs always-buy 49.78%, band 47.6% to 50.1%, share 0.021; observed 5,267 calls 50.07% vs 49.63%; 2007-on 2,988 calls, 51.31% vs 52.22%, band 49.3% to 52.5%, share 0.328; observed 2,657 calls 51.26% vs 52.16%; forecast 331 calls unchanged (51.66% vs 52.70%) | demo, deck 5, 11 | `wmt-backtest-staleness.txt` (`traded-days baseline` blocks) | measured |
| 6h | 1991 to 2006 slice, stale-dropped (all observed inputs): 2,609 calls, hit 48.83% vs always-buy 47.58%, band 45.4% to 49.2%, share 0.058; the stale-dropped whole-run lift on traded days (50.16% vs 49.78%) is all in this slice, since 2007 on shows none | deck 5 notes | `wmt-backtest-staleness.txt` | measured |
| 7 | The model is walk-forward, refit at the first session of each year, grid fixed before looking | demo, deck 5 | `docs/design.md:150-163` | read |
| 8 | Earlier figures on the first stock tried: buy/sell 51.1% vs always-buy 53.3% | deck 5 notes | `agents/journal/2026-11-20.md` (Backtest line) | read (stock before the switch) |
| 9 | Metro study: no metro or combination survives, holdout 2021-2026, smallest Holm p 0.58, on the first stock tried (not rerun on WMT) | deck 5 | `agents/evidence/2026-11-18/metro-analysis/report.md:9-20`; `agents/journal/2026-11-20.md` (Metro analysis line) | measured on the first stock; not rerun on WMT (`docs/design.md:210-211`) |
| 10 | The plan commits to shipping a model whose test says no edge, with an agent that holds | deck 2 | `agents/targets/weather-signal/PLAN.md:146-148` | read |
| 11 | A model decides, Claude explains and checks; may downgrade to hold; never flip | deck 2, 6 | `agents/targets/weather-signal/PLAN.md:120-126`; `docs/agent.md:3-6` | read |
| 12 | Claude reads three narrow tools; has no way to name an action; the database writes the signal's action | architecture, deck 6 | `docs/agent.md:3-6`, `:77-78` | read |
| 13 | Agent reaches Claude through the AI Gateway; each call logged in the workspace, matched to its hour | architecture, deck 3, 6 | `docs/agent.md:8-10`; `docs/design.md:224-226` | read |
| 14 | Unattended use of the subscription provider service works as measured and is not documented | deck 6 notes | `docs/agent.md:11-12` | read |
| 15 | Agent runs hourly on the Mac under launchd at :40 | architecture, deck 6 | `docs/operations.md` (The agent); `docs/agent.md:29-30` | read |
| 16 | Ingest at :05, ui_snapshot at :15, score at :30, UTC | architecture | `README.md` (Architecture); the cron of the ingest, ui_snapshot and score jobs under `resources/`; `docs/operations.md` (Bundle targets) | read |
| 17 | App refuses a snapshot older than 75 minutes | architecture | `app/ws_ui/integrity.py:17`; `docs/operations.md` (The UI, the App and the MCP server) | read |
| 18 | Agent waits for the guard to verify the hour; holds as `guard_hold` at :55 or 900 s | architecture, deck 7 | `docs/agent.md:69-72` | read |
| 19 | Deadline dump and watchdog end a stuck run with every process it started | deck 7 | `docs/agent.md:6-8`, `:60-65` | read |
| 20 | Forecast older than 30 hours is stale | deck 7 | `docs/operations.md` (Times) | read |
| 21 | Score job's check ended 12.3 and 16.1 min after a :30 start; :40 runs on both hours held | deck 7 notes | `docs/agent.md:95-98` | measured (dev, 2026-11-19) |
| 22 | On 2026-11-19 (about 07:20Z, a fresh dev set, before the proof rebuild) h0 to h5 held on `stale_prices` and h6 on `horizon_unavailable` | deck 7 | `agents/evidence/2026-11-19/app-check/report.md:6-7` | measured |
| 23 | Every value carries `known_at`; one function, `asof.visible`, decides what a decision may see | architecture, deck 4 | `README.md` (Architecture); `docs/design.md:24-29` | read |
| 24 | Signals and recommendations are append-only; CHECK constraints; a guard reads each table's id, state and history before and after every score | architecture, deck 4 | `docs/design.md:24-29` | read |
| 25 | A backfilled ERA5 day is known at date + 8 days (the design intends 1961 to 1990 normals; dev measured 1991 to 2006, row 6d) | deck 4 notes | `docs/design.md:97-101`, `:181-183` | read |
| 26 | A forecast column that repeats lead 0 is quarantined one metro at a time; the signal holds with a named reason (`forecast_quarantined`) | architecture, deck 4 | `docs/design.md:116-131` | read |
| 27 | Agent principal: `SELECT`, `EXECUTE` and `USE SCHEMA` on signals, `MODIFY` on `recommendations` and `agent_runs` | deck 4 | `docs/agent.md:46-48` | read |
| 28 | Tamper tests ran as the owner, not as the runner or agent principal | deck 4 notes | `docs/design.md:236-238` | read |
| 29 | 50 US metros | architecture | `agents/evidence/2026-11-19/proof-2/verify.md` (`dev_daily.metros` 50 rows) | measured |
| 30 | Open-Meteo ERA5 and forecasts; Alpha Vantage daily bars for WMT, SPY, XLP; Yahoo histories from 1991 | architecture | `docs/design.md:190-202`; `docs/operations.md` (Commands) | read |
| 31 | Schemas `raw`, `daily`, `signals`, `app`; `v_ui_*` views and `fn_ui_*` functions | architecture | `resources/catalog.yml`; `docs/operations.md` (The UI, the App and the MCP server) | read |
| 32 | Dashboard and Genie read the same six `v_ui_*` views; the App also reads `v_ui_backtest`, which Genie can't see | architecture, deck 3, demo | `aibi/weather_signal.genie.json:33-52`; `docs/design.md:176-180`; `docs/operations.md` (The UI) | read |
| 33 | App pages: Outlook, History, Agent runs; a call page shows rationale, hold reason, forecast known-at and trace | demo | `app/static/index.html:13`; `app/static/app.js:140-158` | read |
| 34 | Dashboard pages Sources, Outlook, History, How calls firmed, Agent and integrity | demo | `aibi/weather_signal.lvdash.json` (page display names) | read |
| 35 | "Guard inputs as read (no verified claim ...)" caption | demo | `aibi/weather_signal.lvdash.json` | read |
| 36 | Genie answered "next seven days" calls and they matched the outlook | demo | `agents/journal/2026-11-20.md` (the 2026-11-19 9:10 pm line) | measured (2026-11-19) |
| 37 | "What is the outlook?" and "Which agent runs failed in the last 48 hours" exist as an example query and a sample question | demo | `aibi/weather_signal.genie.json:5-10`, `:76-92` | read; not recorded as run |
| 38 | Genie instructions: signal is not a call; never say a call is verified | demo | `aibi/weather_signal.genie.json:56-61` | read |
| 39 | Proof: every `dev_` schema, job, App and Genie space destroyed and rebuilt by one bootstrap from the repository and local data (principals reused), `verify` PASS and `verify-agent` PASS | demo, deck 8 | `agents/evidence/2026-11-19/proof-2/verify.md`, `verify-agent.md` | measured |
| 40 | 20 tables, 5 jobs (3 scheduled `UNPAUSED`), App RUNNING, agent profile, first score run SUCCESS | demo | `agents/evidence/2026-11-19/proof-2/verify.md` | measured |
| 41 | Agent run graded: 7 recommendations for 7 signal rows, 0 downgrades | demo, deck 6 | `agents/evidence/2026-11-19/proof-2/verify-agent.md:10-11` | measured |
| 42 | The first proof run stopped at destroy on the bundle's `prevent_destroy`; the second run's verify mis-graded /healthz and an agent run before its first score; both fixed and rerun | deck 8 | `agents/state/decisions.md` (proof-destroy and proof-verify merged, 2026-11-19); `agents/evidence/2026-11-19/proof-2/verify.md` | measured |
| 42a | The proof destroyed the `dev_` schemas, jobs, App and Genie space; principals were reused; the seed came from the local data folder | demo, deck 8, architecture | `agents/evidence/2026-11-19/proof-2/destroy.txt`; `docs/operations.md` (Teardown and reprovision); `agents/evidence/2026-11-19/proof-2/bootstrap.log` | read |
| 43 | One `bootstrap` builds principals, bundle, secret, seed, catch-up, model, App, Genie, LaunchAgent | architecture, deck 8 | `docs/operations.md` (Bootstrap, The agent) | read |
| 44 | CI runs ruff, mypy and the offline suite with no secret; agent's layers skip (private `crewkit`); `tests/ui` needs the Mac's Chrome | architecture, deck 8 | `docs/operations.md` (Tests and CI); `docs/known-issues.md` (Repository) | read |
| 45 | Latest main CI run green | deck 8 | GitHub Actions run 44671924992, success, main `4f5eb3c` | measured (`gh run list`, 2026-11-20) |
| 46 | Databricks stopped the App's compute once, 2026-11-19 ("stopped due to workspace or account status"), restart came up with no deployment; jobs and agent kept running; recover with `databricks apps start dev-weather-signal-ui`, then `databricks apps deploy` | demo, deck 9 | `docs/known-issues.md` (UI, data and Genie); `agents/journal/2026-11-20.md` (the 2026-11-19 9:10 pm line) | measured |
| 47 | First App sign-in after restart returned a one-off 403 "Login error"; a second navigation signed in | demo | `agents/evidence/2026-11-19/app-check/report.md:3` | measured, once |
| 48 | Screenshots of the three pages exist | demo | `agents/evidence/2026-11-19/app-check/*.jpg` | measured |
| 49 | Newest outlook reads "awaiting guard check" by design; snapshot at :15 shows the previous hour | demo | `docs/known-issues.md` (UI, data and Genie) | read |
| 50 | The Mac hosts the agent to use the owner's subscription; the hour runs only while the Mac is on; one host; logs outside workspace audit; the hosted alternative costs per token | architecture, deck 3, 9, 10 | `docs/design.md:218-232` | read |
| 50a | Bootstrap creates the agent principal's OAuth secret; the agent profile signs in as the agent | deck 10 | `docs/operations.md` (The agent); `agents/evidence/2026-11-19/proof-2/verify.md` (agent secret profile). | measured |
| 50b | Only a failed gateway pre-check goes direct, recorded as `direct_fallback` | deck 6 | `docs/agent.md:9-11,73-75` | read |
| 50c | `stock_signal@champion` is registered by the train job; the evaluation table `recommendations_eval` doesn't exist, so `python -m weather_signal.agent.evaluate` refuses; MLflow traces are kept; no downgrade exercised in the proof evidence | deck 6 | `docs/agent.md:79,89-92`; `agents/evidence/2026-11-19/proof-2/verify-agent.md:11` | read |
| 50d | Observed value is ERA5's latest revision; the fit pools observed and forecast inputs as one feature | deck 4 notes | `docs/design.md:182-185` | read |
| 50e | Open-Meteo data is CC BY 4.0 | deck 3 | `aibi/weather_signal.genie.json:57` | read |
| 51 | 2008 to 2013 ERA5 span still being fetched locally | demo, deck 9 | `agents/state/state.md` (Data); `agents/evidence/2026-11-19/app-check/report.md:12` | measured then; may have changed |
| 52 | Expected, not measured: a client engagement swaps data, hosts the agent in the workspace, reruns the proof in their workspace | deck 10 | none; a proposal | expected |

## Cut

- "Free Edition stops apps after roughly 6 h". No run or document in the record gives a figure; `docs/known-issues.md` records one stop and no interval. Replaced by the dated observation in row 46.
- "Genie questions known to answer", plural. Only the next-seven-days question has a recorded answer (row 36). The other two are marked to rehearse.
- "No metro survives holdout" as a WMT claim. The study ran on the first stock tried (row 9).
- "Buy/sell hit 51.1% vs always-buy 53.3%" as the headline. It is the first stock's figure (row 8).
- "A quarantined forecast shows as a run quarantined, not a red failure, only when one metro at one lead was affected". Unsourced and contradicted by `docs/known-issues.md` (UI, data and Genie); replaced by row 26.
- "1961 to 1990 normals end before the first scored session" as a description of the measured run. Dev measured 1991 to 2006 (row 6d); the design intent is stated as design.
