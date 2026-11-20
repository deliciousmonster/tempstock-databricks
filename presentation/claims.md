# Claims and sources

Every number or factual claim in `architecture.md`, `demo-script.md` and `deck.md`, with the file that backs it. Sources are tracked paths in this repository at `4f5eb3c` (the base of the `presentation` branch) unless marked otherwise. "Measured" means a run recorded in the named evidence; "read" means taken from the source or a document and not run for this write-up. `WMT` = Walmart.

Evidence added for this write-up: `agents/evidence/2026-11-20/presentation/wmt-backtest-measure.txt`, the App's own `measure.summary` over `workspace.dev_app.v_ui_backtest` (read-only SQL, warehouse `5614ef5d495acf76`), produced by `wmt-backtest-measure.py` beside it. Measured 2026-11-20 on dev.

| # | Claim | Where used | Source | Status |
|---|---|---|---|---|
| 1 | Hourly buy, sell or hold calls on WMT from US temperature, against SPY and XLP, on Databricks | all | `README.md:3` | read |
| 2 | Free Edition workspace | deck 1, 3 | `agents/state/state.md:62` (Stage 1 row) | read |
| 3 | Backtest run `h0:threshold_wf:1`, 6,977 buy/sell calls, 9,030 sessions from 1991-01-10 | demo, deck 5 | `agents/evidence/2026-11-20/presentation/wmt-backtest-measure.txt` | measured |
| 4 | Hit rate 50.7%, always-buy 50.2%, random mean 49.3%, band 48.3% to 50.4%, random reaches it 0.8% | demo, deck 5 | same | measured |
| 5 | 331 forecast-input calls hit 51.7% vs always-buy 52.7% (band 47.9% to 56.0%); 6,646 observed-input calls, 95% of trades | demo, deck 5 | same (`by_input`, `trades_by_input`) | measured |
| 6 | "Half a point over always-buy", "a quarter point above the band" | demo, deck 5 | arithmetic on rows 4 (50.67 vs 50.23; 50.67 vs 50.41) | measured |
| 7 | The model is walk-forward, refit at the first session of each year, grid fixed before looking | demo, deck 5 | `docs/design.md:150-163` | read |
| 8 | Earlier CDW figures: buy/sell 51.1% vs always-buy 53.3% | deck 5 notes | `agents/state/state.md:45` | read (stock before the switch) |
| 9 | Metro study: no metro or combination survives, holdout 2021-2026, smallest Holm p 0.58, on CDW | deck 5 | `agents/evidence/2026-11-18/metro-analysis/report.md:9-20`; `agents/state/state.md:46` | measured on CDW; not rerun on WMT (`docs/design.md:210-211`) |
| 10 | The plan commits to shipping a model whose test says no edge, with an agent that holds | deck 2 | `agents/targets/weather-signal/PLAN.md:146-148` | read |
| 11 | A model decides, Claude explains and checks; may downgrade to hold; never flip | deck 2, 6 | `agents/targets/weather-signal/PLAN.md:120-126`; `docs/agent.md:3-6` | read |
| 12 | Claude reads three narrow tools; has no way to name an action; the database writes the signal's action | architecture, deck 6 | `docs/agent.md:3-6`, `:77-78` | read |
| 13 | Agent reaches Claude through the AI Gateway; each call logged in the workspace, matched to its hour | architecture, deck 3, 6 | `docs/agent.md:8-10`; `docs/design.md:224-226` | read |
| 14 | Unattended use of the subscription provider service works as measured and is not documented | deck 6 notes | `docs/agent.md:11-12` | read |
| 15 | Agent runs hourly on the Mac under launchd at :40 | architecture, deck 6 | `README.md:110-111`; `docs/agent.md:29-30` | read |
| 16 | Ingest at :05, ui_snapshot at :15, score at :30, UTC | architecture | `README.md:25-26`; `resources/jobs.yml:13,46` | read |
| 17 | App refuses a snapshot older than 75 minutes | architecture | `app/ws_ui/integrity.py:17`; `README.md:281` | read |
| 18 | Agent waits for the guard to verify the hour; holds as `guard_hold` at :55 or 900 s | architecture, deck 7 | `docs/agent.md:69-72` | read |
| 19 | Deadline dump and watchdog end a stuck run with every process it started | deck 7 | `docs/agent.md:6-8`, `:60-65` | read |
| 20 | Forecast older than 30 hours is stale | deck 7 | `README.md:116-118` | read |
| 21 | Score job's check ended 12.3 and 16.1 min after a :30 start; :40 runs on both hours held | deck 7 notes | `docs/agent.md:95-98` | measured (dev, 2026-11-19) |
| 22 | All seven outlook rows held on `stale_prices` on the first look at the rebuilt dev; h6 `horizon_unavailable` | deck 7 | `agents/evidence/2026-11-19/app-check/report.md:7-10` | measured |
| 23 | Every value carries `known_at`; one function, `asof.visible`, decides what a decision may see | architecture, deck 4 | `README.md:5-6`; `docs/design.md:24-29` | read |
| 24 | Signals and recommendations are append-only; CHECK constraints; a guard reads each table's id, state and history before and after every score | architecture, deck 4 | `docs/design.md:24-29` | read |
| 25 | A backfilled ERA5 day is known at date + 8 days; 1961 to 1990 normals end before the first scored session | deck 4 notes | `docs/design.md:97-101`, `:181-183` | read |
| 26 | A forecast column that repeats lead 0 is quarantined one metro at a time; the signal holds with a named reason (`forecast_quarantined`) | architecture, deck 4 | `docs/design.md:116-131` | read |
| 27 | Agent principal: `SELECT`, `EXECUTE` and `USE SCHEMA` on signals, `MODIFY` on `recommendations` and `agent_runs` | deck 4 | `docs/agent.md:46-48` | read |
| 28 | Tamper tests ran as the owner, not as the runner or agent principal | deck 4 notes | `docs/design.md:236-238` | read |
| 29 | 50 US metros | architecture | `agents/evidence/2026-11-19/proof-2/verify.md` (`dev_daily.metros` 50 rows) | measured |
| 30 | Open-Meteo ERA5 and forecasts; Alpha Vantage daily bars for WMT, SPY, XLP; Yahoo histories from 1991 | architecture | `docs/design.md:190-202`; `README.md:42-47` | read |
| 31 | Schemas `raw`, `daily`, `signals`, `app`; `v_ui_*` views and `fn_ui_*` functions | architecture | `docs/design.md:210`; `README.md:243-245`; `resources/catalog.yml:6-22` | read |
| 32 | App, dashboard and Genie read `v_ui_*` views (six views for Genie) | architecture, deck 3, demo | `genie/space.json:33-52`; `README.md:243-246` | read |
| 33 | App pages: Outlook, History, Agent runs; a call page shows rationale, hold reason, forecast known-at and trace | demo | `app/static/index.html:13`; `app/static/app.js:140-158` | read |
| 34 | Dashboard pages Sources, Outlook, History, How calls firmed, Agent and integrity | demo | `dashboards/weather_signal.lvdash.json` (page display names) | read |
| 35 | "Guard inputs as read (no verified claim ...)" caption | demo | `dashboards/weather_signal.lvdash.json` | read |
| 36 | Genie answered "next seven days" calls and they matched the outlook | demo | `agents/state/state.md:16` | measured (2026-11-19) |
| 37 | "What is the outlook?" and "Which agent runs failed in the last 48 hours" exist as an example query and a sample question | demo | `genie/space.json:5-10`, `:76-92` | read; not recorded as run |
| 38 | Genie instructions: signal is not a call; never say a call is verified | demo | `genie/space.json:56-61` | read |
| 39 | Proof: dev torn down and rebuilt from empty, `verify` PASS and `verify-agent` PASS | demo, deck 8 | `agents/evidence/2026-11-19/proof-2/verify.md`, `verify-agent.md` | measured |
| 40 | 20 tables, 5 jobs (3 scheduled `UNPAUSED`), App RUNNING, agent profile, first score run SUCCESS | demo | `agents/evidence/2026-11-19/proof-2/verify.md` | measured |
| 41 | Agent run graded: 7 recommendations for 7 signal rows, 0 downgrades | demo, deck 6 | `agents/evidence/2026-11-19/proof-2/verify-agent.md:10-11` | measured |
| 42 | The first proof run stopped at destroy on `prevent_destroy`; verify mis-graded /healthz and an agent run before its first score; both fixed, proof rerun | deck 8 | `agents/state/state.md:18,21` | measured |
| 43 | One `bootstrap` builds principals, bundle, secret, seed, catch-up, model, App, Genie, LaunchAgent | architecture, deck 8 | `README.md:130-140`, `:102-105` | read |
| 44 | CI runs ruff, mypy and the offline suite with no secret; agent's layers skip (private `crewkit`); `tests/ui` needs the Mac's Chrome | architecture, deck 8 | `README.md:10-13`; `docs/known-issues.md:54-55` | read |
| 45 | Latest main CI run green | deck 8 | GitHub Actions run 44671924992, success, main `4f5eb3c` | measured (`gh run list`, 2026-11-20) |
| 46 | App compute stopped on its own 2026-11-19 ("stopped due to workspace or account status"), restart came up with no deployment; jobs and agent kept running; recover with `databricks apps start dev-weather-signal-ui`, then `databricks apps deploy` | demo, deck 9 | `docs/known-issues.md:38-41`; `agents/state/state.md:16` | measured |
| 47 | First App sign-in after restart returned a one-off 403 "Login error"; a second navigation signed in | demo | `agents/evidence/2026-11-19/app-check/report.md:3` | measured, once |
| 48 | Screenshots of the three pages exist | demo | `agents/evidence/2026-11-19/app-check/*.jpg` | measured |
| 49 | Newest outlook reads "awaiting guard check" by design; snapshot at :15 shows the previous hour | demo | `docs/known-issues.md:42-43` | read |
| 50 | The Mac hosts the agent to use the owner's subscription; the hour runs only while the Mac is on; one host; logs outside workspace audit; hosted alternative costs per token and needs the principal's secret | architecture, deck 3, 9, 10 | `docs/design.md:218-232` | read |
| 51 | 2008 to 2013 ERA5 span still being fetched locally | demo, deck 9 | `agents/state/state.md:16-18`, `:53`; `agents/evidence/2026-11-19/app-check/report.md:12` | measured then; may have changed |
| 52 | Expected, not measured: a client engagement swaps data, hosts the agent in the workspace, reruns the proof in their workspace | deck 10 | none; a proposal | expected |

## Cut

- "Free Edition stops apps after roughly 6 h". No run or document in the record gives a figure; `docs/known-issues.md:38-41` records one stop and no interval. Replaced by the dated observation in row 46.
- "Genie questions known to answer", plural. Only the next-seven-days question has a recorded answer (row 36). The other two are listed as unrun in the script and must be rehearsed.
- "No metro survives holdout" as a WMT claim. The study ran on CDW (row 9); it is stated as CDW.
- "Buy/sell hit 51.1% vs always-buy 53.3%" as the headline. It is the CDW figure (row 8); the WMT figures are rows 3 to 5.
