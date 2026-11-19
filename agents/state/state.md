# State

Workspace set up 2026-11-17; account deliciousmonster; local git, commits only, no push.

Goal (owner, 2026-11-17): an enterprise-grade Databricks demo for the Lovelytics FDE application, an
agentic app making buy/sell/hold calls on CDW from US temperature, with the crew harness, API, UI and
presentation, and an evaluation of crewkit as the harness. Product track, local target
`targets/weather-signal/`. The plan is `targets/weather-signal/PLAN.md`; owner rulings are in
`state/decisions.md` (latest: Alpha Vantage 22 CDW + SPY/XLK; probe Unity Gateway, then decide).

Agent runtime: Claude Agent SDK on the Mac under launchd, on the Claude subscription
(`CREW_LLM_BACKEND=plan` pinned), crewkit owning the subscription-or-key choice.

## Now

- 2026-11-19 00:18Z: old dev set archived (76 files, exit 0) and destroyed (owner: reprovision now). History fetch moved to ~/Developer/tempstock/data/fetch (owner); state migrated to data/state; runner run-daily.sh PID 71735 sending (142 chunks, 18,508.9 weighted left at start, ~3 quota days; WMT/SPY/XLP Yahoo histories in the same loop). Two accidental real ERA5 calls (1961, 1962; 782.1 weighted) from an Engineer test were added to the ledger and their envelopes landed in raw/. Merged: wmt-switch c00ab98, agent f6e957a. Building: bootstrap (rebase on f6e957a, rename, M1/M2, half/half split, normals fallback, seed-only, catch-up ingest after seed). local-fetch repo side rebasing onto ui for merge.
- Builds running (owner survey 2026-11-18, all three Recommended): lane 2 wmt-switch (.worktrees/wmt-switch), lane 3 bootstrap (.worktrees/bootstrap, writes products/bootstrap/spec.md first; rename commit after lane 2 merges), agent rebase onto ui + crewkit v0.16.0 pin (.worktrees/agent). Each developer-engineer-python, brief = build_change + named plan. Next for each: Lead rerun, break review. WMT design r5 reviewed (1 must-fix: stale chain PID in the order, fixed in plan text 9cef94e).
- Single repo: done 2026-11-18. Code folded to the root of tempstock-databricks (main bd4da1a; 43 code commits reachable; secret scan 0 hits over 339 commits); worktrees under .worktrees/; main and 7 branches pushed. retired/ deleted (owner). Workato session messaged per the owner. Suite at root: 5 replays 599 passed; the two red runs were test_export_renders' headless-Chrome virtual-time budget under load (inferred), not the fold. Follow-up (low): raise --virtual-time-budget in tests/ui/test_export_renders.py render().
- WMT switch (owner, 2026-11-18): CDW -> WMT from 1991-01-01, SPY + XLP, normals 1961-1990. Owner rulings 2026-11-18 (decisions.md): no stamp, no in-place migration; WMT and bootstrap build together and bootstrap re-lands from raw into a fresh prefixed set the dev App points at; schemas renamed raw / daily / signals / app. Lead measured the ERA5 figure (67 chunks, 25,773.2). Design review r1: 1 must-fix M1 (fetch destination under the fresh start; folded into r2, not reproduced), 7 should-fix. Design r2 running (developer-engineer-python, brief: settle M1, lane split with bootstrap, bootstrap amendments). Next: design review r2.
- Move done 2026-11-18 ~21:35Z: workspace now ~/Developer/tempstock/databricks (Lead verified: 7 worktrees clean at the new path, ui 587 passed, Connect query OK, backfill CLI plans). Old Claude project memory left in place; copy at -Users-jrepp-Developer-tempstock-databricks.

Each runs as the named `developer-<role>` agent type; its brief is the task's
`developer render task <task>` entry plus the product's plan.md and latest review file.

- Foundation: converged at 611616c (break r5 reproduced no must-fix; Lead rerun 300 passed, gates pass); `foundation` fast-forwarded. Follow-ups: r5 should-fix (cli exit wiring tests, flaky-head held send, --retry-held loop, README layout), integration tests to scratch tables, agent changes 10-12; do them in .worktrees/foundation-r2.
- crewkit-usage-hook: both crews on v0.15.0 and pushed (developercrew 6fdaabc, employmentcrew f76fd69); Stop hook installed for developercrew. V-int: the owner restarts Claude Code and checks the line; then commit C in each crew.
- Parity: crewkit 0.16.0 (developer-maintainer) on `agent-sdk` 258ef9b vs v0.15.0.
- Build: weather-signal agent (developer-engineer-python, build_change) in worktree ~/Developer/tempstock/databricks/.worktrees/agent, branch `agent` off `foundation`; crewkit 0.16.0 by local path until tagged; no OAuth secret for the agent principal without the owner.

- History load: done for 2026-11-17 (dev pipeline + score, after-counts measured). Chain 2 carries the rest.
- UI: converged at 818c007; r4 should-fix closed at f624f72 (Lead rerun 517 passed, gates pass). Crew finding: `gates fails-on-base` hits its 300 s limit on this repo.
- Fill-check: converged at fb74753; should-fix closed at c46d2e0 and break r9 reproduced no must-fix. On dev via `ui`; dev score run 444123149080563 SUCCESS (all four tasks); `foundation` at c46d2e0. Follow-ups (low): wrap a fill_alerts write failure into a finding; README note that a repair run goes green and how to re-arm with DELETE. App `reasons` display is a UI item.
- UI charts: owner spec built at `ui` 0b6ecd4 (dual axis, trigger dots, hold reasons; Lead: 552 passed, gates pass; dev App redeployed). Backtest (owner) with the foundation Engineer: `gold.signal_backtest`; then the UI widens History to 2013-2026 with backtest dots. Dev outlook h1-h5 hold with no reason at anomalies of +2.2 to +3.9 °C: the model's own call, which the analysis needs to explain.
- Backtest: foundation-r2 227c8fe (threshold_wf v1, walk-forward; 3,369 rows on dev; buy/sell hit 51.1% next close vs always-buy 53.3%, random band 49.0-52.8%: no edge, measured). Lead: 336 passed, gates pass; `ui` 1c0499d 566 passed. Break r10 reproduced no must-fix (replay 0 diffs over 3,369 sessions; hit 0.5109 vs random 0.5091, p 0.44): backtest converged at 227c8fe. r10 should-fix closed at foundation-r2 105bdaa (Lead: 341 passed, gates pass vs main): view beside its table, no_input/no_normal holds counted, latest-run filter, rerun keeps 3,369 rows (measured), NaN-in-JSON fix; runner run_as: owner granted servicePrincipal.user (measured); runner CAN_VIEW at bundle level on dev and prod (foundation-r2 86e5443, Lead: 344 passed; ui 9f88ad9, dev deployed); backtest run 451443914533738 as the runner SUCCESS (Lead measured), 3,369 rows, one run id. Prod plan renders the grant (not deployed). Merged to `ui` c06d5e9 (Lead: 584 passed on rerun), dev deployed, App SELECT on v_ui_* views present (measured). UI History widened to 2013-2026 with zoom and backtest dots at `ui` 610e551 (Lead: 579 passed, gates pass; dev App redeployed).
- Metro analysis (owner): done at `analysis` c56c600 (Lead: 584 passed; Lead reran the holdout from the frozen picks, sha256 0a9dfe7a..., identical results). No metro or combo survives: best triple 0.115 in-sample with 44% of 200 placebos at or above; LASSO kept none; holdout min Holm p 0.58; NY+Miami+Memphis 51.0% vs always-buy 53.8%. Report: evidence/2026-11-18/metro-analysis/report.md.
- Bootstrap (owner goal, 2026-11-18: mechanical recreation from the folder alone): brief.md updated; design written (products/bootstrap/plan.md: ten phases, --destroy scoped to tN_, --skip-app, --profile; 10 owner steps O1-O10). Owner: prefixes now, second workspace for final acceptance. Design review r1: 9 must-fix, all 9 reproduced (repro-design-r1.md); framing: better-alternative (bundle does App grants, provider service, runs, plan). Owner: train and register the model in bootstrap. Plan r2 written (App in main bundle only for dev/scratch/accept: prod run_as refuses it, measured; scope object; train phase; acceptance from fresh clone vs committed baseline). Design review r2: 2 must-fix (dev App adoption; pipeline-id table names), both reproduced; plan r3 written (adopt via unbind+bind, O11 fallback; pid-scoped inventory exclusion; phase-5 model probe; replace_and_grant). Lead removed stray .bundle scratch, scratch-t9_, accept folders (files only, no state); prod folder holds files only, never deployed. Design review r3: A, B close; 3 must-fix candidates (N1 view grants inherit schema rows, N2 dry-run agent writes no rows for line 6, N3 champion tag carries git sha); all 3 reproduced (repro-design-r3.md); plan r4 written (direct_grants; line 6 split by target; named champion fields; phase 5a --seed-from; archive export|verify). Design review r4: N1-N3 close; 1 must-fix candidate M1 (silver `path` columns embed the volume prefix, so the line-3 digest differs per copy); reproduced (repro-design-r4.md: weather_observed_daily.path all 554,500 rows; 4 more silver tables carry it). Owner (round 5): normalize, one confirm. Plan r5; confirm review r5: no must-fix, design converged. Build carries 4 should-fix, first R5-1: the 1991-2007 normals years (310,250 rows) were fetched outside ERA5_START=2013-06-27, so bootstrap must fetch them or a t1_ copy cannot match. Build starts after the move to ~/Developer/tempstock/databricks. Leap-year flaw: baseline compare insensitive, but a fix must rewrite the baseline in the same commit. Found: no code sets cdw_signal@champion; dev has no alias (Lead measured), sent to the backtest Engineer.
- Agent build committed a30b69f on `agent` (now at .worktrees/agent; not yet verified by the Lead); needs foundation changes 10-12 and a rebase onto foundation.
- Layout (owner, 2026-11-18, "Nest checkouts in the repo"): checkouts live in `.worktrees/` (git-excluded). Moved: agent, ui. Now there too: foundation-r2 (break r4 fixes). Still beside it until their runs end: weather-signal-foundation (live backfill, chain 2 PID 34617); move each with `git worktree move` then rebuild its venv.

- Move (owner): at the next stopping place, `agents/tools/move-workspace.sh ~/Developer/tempstock/databricks ~/Developer/tempstock/databricks`; then the owner restarts Claude Code in the new folder.

- Complete history (owner goal via Workato): after chain 2, fetch ERA5 2008-01-01..2013-06-26 (~2,150 weighted, extend ERA5 plan to the normals years), rerun pipeline and backtest, re-archive; tell workato-a5 when it lands.

## Standing loops

- send-then-archive (agents/tools/send-then-archive.sh), PID 69192, nohup, started 2026-11-18T22:4xZ; log agents/evidence/2026-11-18/send-then-archive.log. Waits for the 00:00Z quota day, sends the old plan's remainder from .worktrees/foundation, then archive-bronze.py to ~/Developer/tempstock/data. Then lane 1 fetch (36 ERA5 chunks, WMT/SPY/XLP histories) from the folded ui code, archive again, bundle destroy -t dev, bootstrap.

## Status

| Item | State | Next |
|---|---|---|
| Plan | `targets/weather-signal/PLAN.md`; decisions through 2026-11-17 | Fold in agent and foundation designs |
| Stage 1: workspace and access | Done: Free Edition, CLI, Databricks Connect measured | — |
| weather-signal foundation | Converged at 611616c; fill-check change converged at fb74753 (8 break rounds) | Should-fix; agent changes 10-12; then you take it live |
| weather-signal agent + crewkit-agent-sdk-auth | crewkit v0.16.0 released (main 6a480b4, pushed); agent build running, moves its pin to the tag | Review agent build |
| Unity Gateway | Works on Free Edition: Haiku via `workspace.default.claude_subscription`, logged relayed in `system.ai_gateway.usage` (measured). Owner: gateway first, direct fallback | In agent round 5 |
| crewkit-usage-hook | v0.14.2, v0.15.0 released; both crews on v0.15.0, pushed; hook installed | V-int (you restart), then commit C |
| weather-signal UI | Converged at 818c007 (4 break rounds); on dev | Should-fix; then you take it live |
| crewkit-plan-langchain | Shelved (owner chose the Agent SDK) | — |
| Cost | $0 beyond the Claude plan (Free Edition, free Open-Meteo, free Alpha Vantage) | — |
| crewkit visibility | Public on owner's word | Owner names the act |
