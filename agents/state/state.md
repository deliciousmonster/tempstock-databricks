# State

Current truth as of 2026-11-21 6 am MST, under 8 KB. Earlier status lines are in
`journal/2026-11-20.md` and `journal/2026-11-21.md`; the owner's rulings and each merge are in
`state/decisions.md`; what the crew did, stage by stage, is in `history.md`.

Workspace set up 2026-11-17; account deliciousmonster; local git, `main` is the only branch (lanes
are worktrees under `.claude/worktrees/`, from and into `main`).

## Goal

A Databricks demo making hourly buy/sell/hold calls on WMT (Walmart) from a population-weighted US
temperature index, against SPY and XLP, with the crew's record, an API, a UI and a presentation. It
is a platform comparison beside the Workato build of the same mission (REQ-046), not a job
application. Product track. The brief is `brief.md`, the requirements `requirements.md` (46 REQs,
not yet adopted), the design `design/index.md`.

The owner's objective, 2026-11-20: provisioning from scratch, with only raw data, backfilling, then
generating the model, fetching the forecast, generating the calls, and showing the UI.

Agent runtime: Claude Agent SDK on the Mac under launchd at :40, on the Claude subscription
(`CREW_LLM_BACKEND=plan`), through the workspace AI Gateway.

## Product

- WMT traded from 1991-01-01; SPY and XLP as benchmarks. Schemas `raw`, `daily`, `signals`, `app`,
  `ops`.
- Normals 1961 to 1990, all 366 days (measured on dev, proof-3).
- Champion gate: backtest P&L net of 0.001 per position day against 200 year-block shuffles; train
  sets `@champion` only on a pass, and score holds every call `no_champion` otherwise. The gate
  fails: walk -4.48 net against a shuffle p95 of -2.03; always-buy -3.95 net; hit rate 50.03%
  against 50.24% (`presentation/claims.md`, `evidence/2026-11-21/deck-remeasure/`).
- Intraday WMT bars are shown in the App and dashboard, display only.

## Deployed

- Dev rebuilt from empty on 2026-11-20 (`evidence/2026-11-20/proof-3/`): verify 37 of 38. The App
  served 6 calls for 6 of 6 targets (5 `no_champion`, 1 `horizon_unavailable`); the one fail read
  the first attempt's record. It took four resumes, each a bootstrap bug now fixed on main.
- App: https://dev-weather-signal-ui-7474649871717555.aws.databricksapps.com, running on schedule.
- Free Edition's daily limit resets at 00:00 UTC (5 pm MST); a full proof uses most of a day.
- `prod` has never been deployed.

## Data

`~/Developer/tempstock/data` (local git, no remote) at `eac126b`: ERA5 1961-01-01 to 2026-11-10 with
no gaps, Previous Runs 2021-03-24 to 2026-11-19 except 2024-01-10..23 (null at source, marked
unavailable on dev), WMT, SPY and XLP; rows-format merged. The local fetch has ended.

## Next

1. One-pass teardown and rebuild after 5 pm MST 2026-11-21, from main, expecting verify 38 of 38.
2. Sweep of stale figures in README and docs (lane running).
3. Should-fixes queued: catch-up mark files (corrupt or racing, bad `last_checked`), proof record
   rotation on a crash, a killed `finish` leaving no record.
4. Slides artifact rebuilt from `presentation/deck.md`; the owner retakes App screenshots.
5. developercrew: `workspace migrate --sdlc` pointed at agents/ plans agents/agents/.
6. SDLC rollout: employmentcrew last; Workato copies the shared files; yeti's Lead runs its own.
7. Public release lane: synthetic fixtures, redacted deck, repo name, GIT_FOLDER_URL.

## Owner's word pending

- "adopted" on `requirements.md`.
- The workspace Git folder: GitHub access for the Databricks link, and the yes.
- Mareas `brief.md` "ready".
- crewkit public; any publish.

## Tasks

Work is tracked by TASK id in `development.md`; this file carries no status table.

## SDLC

sdlc project: requirements; next: G1, the owner approves requirements.md, and the Lead records it
with `sdlc approve requirements`.
