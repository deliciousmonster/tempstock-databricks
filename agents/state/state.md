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

Each runs as the named `developer-<role>` agent type; its brief is the task's
`developer render task <task>` entry plus the product's plan.md and latest review file.

- Foundation: converged at 611616c (break r5 reproduced no must-fix; Lead rerun 300 passed, gates pass); `foundation` fast-forwarded. Follow-ups: r5 should-fix (cli exit wiring tests, flaky-head held send, --retry-held loop, README layout), integration tests to scratch tables, agent changes 10-12; do them in .worktrees/foundation-r2.
- crewkit-usage-hook: both crews on v0.15.0 and pushed (developercrew 6fdaabc, employmentcrew f76fd69); Stop hook installed for developercrew. V-int: the owner restarts Claude Code and checks the line; then commit C in each crew.
- Parity: crewkit 0.16.0 (developer-maintainer) on `agent-sdk` 258ef9b vs v0.15.0.
- Build: weather-signal agent (developer-engineer-python, build_change) in worktree ~/Developer/databricks/weather-signal-agent, branch `agent` off `foundation`; crewkit 0.16.0 by local path until tagged; no OAuth secret for the agent principal without the owner.

- History load: done for 2026-11-17 (dev pipeline + score, after-counts measured). Chain 2 carries the rest.
- UI: converged at 818c007; r4 should-fix closed at f624f72 (Lead rerun 517 passed, gates pass). Crew finding: `gates fails-on-base` hits its 300 s limit on this repo.
- Fill-check fix 93a74d7 merged into `ui` 78201e5 and on dev; dev refresh 02:57-03:19Z all SUCCESS: temp_index_daily 1991-01-01..2026-11-10 (ERA5 complete), 3,364 of 3,369 CDW days overlap, normals 365 non-null (n_years 6-25; day 366 null). Break r6 fixes at foundation-r2 cc399f2 (per-metro quarantine, index over >=45 metros, forecast_filled alert, forecast_quarantined hold; Lead rerun 309 passed, gates pass). r6 M1 reproduced by skeptic (repro-build-r6.md). cc399f2 merged into `ui` 7342f5f (531 passed, gates pass), dev redeployed (jobs PAUSED), `foundation` fast-forwarded to cc399f2. In flight: dev refresh, Lead filled_forecast integration run, break r7. Lead integration at cc399f2: filled_forecast FAILED twice (forecast_daily keeps 3 lead-3 rows; quarantine itself correct); Engineer investigating.
- Agent build committed a30b69f on `agent` (now at weather-signal/.worktrees/agent; not yet verified by the Lead); needs foundation changes 10-12 and a rebase onto foundation.
- Layout (owner, 2026-11-18, "Nest checkouts in the repo"): checkouts live in `weather-signal/.worktrees/` (git-excluded). Moved: agent, ui. Now there too: foundation-r2 (break r4 fixes). Still beside it until their runs end: weather-signal-foundation (live backfill, chain 2 PID 34617); move each with `git worktree move` then rebuild its venv.

## Standing loops

- Backfill chain 2 PID 34617 (scratchpad hl-backfill2.sh): 2026-11-18 quota spent by 01:19Z (6,984 weighted, 49 chunks landed: ERA5 2013-2023 and Previous Runs into 2022); holds until 00:00Z 2026-11-19, ~5,650 weighted left, then pipeline + score. Mid-run refresh (refresh-dev.sh: pipeline, score, UI snapshot) started 02:37Z.

## Status

| Item | State | Next |
|---|---|---|
| Plan | `targets/weather-signal/PLAN.md`; decisions through 2026-11-17 | Fold in agent and foundation designs |
| Stage 1: workspace and access | Done: Free Edition, CLI, Databricks Connect measured | — |
| weather-signal foundation | Converged at 611616c (5 break rounds); follow-ups recorded | Agent changes 10-12; then you take it live |
| weather-signal agent + crewkit-agent-sdk-auth | crewkit v0.16.0 released (main 6a480b4, pushed); agent build running, moves its pin to the tag | Review agent build |
| Unity Gateway | Works on Free Edition: Haiku via `workspace.default.claude_subscription`, logged relayed in `system.ai_gateway.usage` (measured). Owner: gateway first, direct fallback | In agent round 5 |
| crewkit-usage-hook | v0.14.2, v0.15.0 released; both crews on v0.15.0, pushed; hook installed | V-int (you restart), then commit C |
| weather-signal UI | Converged at 818c007 (4 break rounds); on dev | Should-fix; then you take it live |
| crewkit-plan-langchain | Shelved (owner chose the Agent SDK) | — |
| Cost | $0 beyond the Claude plan (Free Edition, free Open-Meteo, free Alpha Vantage) | — |
| crewkit visibility | Public on owner's word | Owner names the act |
