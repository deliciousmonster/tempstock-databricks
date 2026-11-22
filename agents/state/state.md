# State

Current truth as of 2026-11-21 8:30 pm MST, under 8 KB. Earlier status lines are in
`journal/2026-11-20.md` and `journal/2026-11-21.md`; the owner's rulings and each merge are in
`state/decisions.md`; what the crew did, stage by stage, is in `history.md`.

Workspace set up 2026-11-17; account deliciousmonster; local git, `main` is the only branch (lanes
are worktrees under `.claude/worktrees/`, from and into `main`).

## Goal

A Databricks demo making hourly buy/sell/hold calls on WMT (Walmart) from a population-weighted US
temperature index, against SPY and XLP, with the crew's record, an API, a UI and a presentation. It
is a platform comparison beside the Workato build of the same mission (REQ-046), not a job
application. Product track. The brief is `brief.md`, the requirements `requirements.md` (46 REQs,
adopted G1), the design `design/index.md` (approved G2).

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

- Dev torn down and rebuilt from empty in one pass on 2026-11-21, 6:44 to 8:19 pm MST
  (`evidence/2026-11-21/proof-4/`): bootstrap 40 min with no resumes, verify 38 of 38. The App served
  6 calls; the dashboard published 14 of 14 datasets; normals 366 days.
- The Git folder phase skips: the Databricks GitHub link has no access to the public repo.
- App: https://dev-weather-signal-ui-7474649871717555.aws.databricksapps.com, running on schedule.
- Free Edition's daily limit resets at 00:00 UTC (5 pm MST).
- `prod` has never been deployed.

## Data

`~/Developer/tempstock/data` (local git, no remote) at `eac126b`: ERA5 1961-01-01 to 2026-11-10 with
no gaps, Previous Runs 2021-03-24 to 2026-11-19 except 2024-01-10..23 (null at source, marked
unavailable on dev), WMT, SPY and XLP; rows-format merged. The local fetch has ended.

## Next

1. Slides artifact rebuilt from `presentation/deck.md`; the owner retakes App screenshots (TASK-039).
2. The owner creates public `deliciousmonster/tempstock-databricks` from the staged commit `e0ec39a`
   (`gh repo create` is on the crew's never-list); this repo is now `tempstock-databricks-private`.
3. Git folder: the owner grants the Databricks GitHub link access, then `bootstrap` reruns gitfolder.
4. Should-fix: a bare bootstrap after a recorded destroy leaves the proof record pending
   (`state/findings.md`).
5. Open: the 48 h soak count (TASK-042), the recorded MCP session (TASK-043).

## Owner's word pending

- Creating the public repo (a command for the owner to run).
- The Databricks GitHub link's access.
- Deck review and the walkthrough recording (REQ-038).
- Mareas `brief.md` "ready".

## Tasks

Work is tracked by TASK id in `development.md`; this file carries no status table.

## SDLC

G1 adopted and G2 approved on 2026-11-21; stage development. G3 (acceptance) is next.
