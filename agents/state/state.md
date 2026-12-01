# State

Current truth as of 2026-11-29 3:25 pm MST, under 8 KB. Earlier status lines are in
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

- Proof-5, 2026-11-24 (`evidence/2026-11-24/proof-5/`): dev destroyed at 12:52 pm MST and rebuilt
  from data/ with an empty ledger (`proof --fresh-ledger`); finish exited 0 at 6:19 pm; verify 38 of
  38. Catch-up fetched only after data/'s ends (Previous Runs from 11-17, as the owner allowed); the
  2024-01 gap was never fetched; the first hourly ingest fetched tails only.
- Sourcing rule (owner, 2026-11-24): history only from data/, new data fetched only in the app.
  Holds on Databricks (fixes a11c4d8, ced5ff2; `evidence/2026-11-24/sourcing-audit/`).
- App: https://dev-tempstock-7474649871717555.aws.databricksapps.com (renamed from dev-weather-signal-ui 2026-12-01), RUNNING; four jobs
  UNPAUSED; Mac agent loaded. Databricks has stopped the App's compute several times; the agent's
  app check restarts it.
- Free Edition's daily limit resets at 00:00 UTC (5 pm MST). `prod` has never been deployed.

## Data

`~/Developer/tempstock/data` (local git, no remote) at `eac126b`: ERA5 1961-01-01 to 2026-11-10 with
no gaps, Previous Runs 2021-03-24 to 2026-11-19 except 2024-01-10..23 (null at source, marked
unavailable on dev), WMT, SPY and XLP; rows-format merged. The local fetch has ended.

## Next

Delivery accepted at G3 on 2026-11-24. Since then (journal/2026-11-25.md, journal/2026-11-29.md): calendar-day normals moved the gate to -2.44 net against p95 -1.41, still failing; the users group's CREATE on workspace.default is revoked; a project .mcp.json reads as weather-signal-reader; the History fix is live; the hourly agent relays to Claude as weather-signal-agent, not the owner (merged 1c742ea, proved on the 2:40 pm hour 11-29). Nothing is in flight.
Should-fixes remain in `state/findings.md`. The deck is
https://claude.ai/artifact/7gf16gsfT9FYdPM7843Hwy (v19: product named TempStock 2026-12-01; the second build unnamed); the walkthrough
recording was waived (CR-001).

## Now

Workspace cleanup, owner's choices of 2026-12-01 (state/decisions.md):
- Removals: orphan SP folders, old wheels, empty bundle roots incl. prod, Bakehouse Genie, probes, trash purge, plus destroy sweeps (ws-data-engineer lane).
- Polish: comments, tags, descriptions, experiments into the bundle (ws-data-engineer lane, deploys dev).
- Then: rename everything to TempStock (changes the App's URL); last: sync the workspace Git folder to the final main.
Standing loop: CronCreate wake check every 15 minutes while lanes run.

## Tasks

Work is tracked by TASK id in `development.md`; this file carries no status table.

## SDLC

G1 rev 2, G2 rev 1, G3 rev 1 (owner, 2026-11-24); stage done.
