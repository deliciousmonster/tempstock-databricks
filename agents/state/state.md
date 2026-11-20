# State

Current truth as of 2026-11-20, under 8 KB. Status lines before this rewrite are in
`journal/2026-11-20.md`; the owner's rulings are in `state/decisions.md`; what the crew did, stage by
stage, and where the retired record lives is in `history.md`.

Workspace set up 2026-11-17; account deliciousmonster; local git, `main` is the only branch (lanes
are worktrees under `.worktrees/`, from and into `main`).

## Goal

A Databricks demo for the owner's Lovelytics application: an agentic app making hourly buy/sell/hold
calls on WMT (Walmart) from a population-weighted US temperature index, against SPY and XLP, with the
crew's record, an API, a UI and a presentation. Product track, target `targets/weather-signal/`; the
plan is `targets/weather-signal/PLAN.md`.

Agent runtime: Claude Agent SDK on the Mac under launchd at :40, on the Claude subscription
(`CREW_LLM_BACKEND=plan`), through the workspace AI Gateway, `crewkit` owning the subscription-or-key
choice.

## Product

- Symbol and range: WMT traded from 1991-01-01; SPY (from 1993-01-29) and XLP (from 1998-12-22) as
  benchmarks. Schemas `raw`, `daily`, `signals`, `app`, plus `ops`.
- Normals: the design is 1961 to 1990. The dev set measured 1991 to 2006 (the seed lacked 1978 to
  1990), so its anomalies in that span use normals from scored years. A rerun waits on the local
  fetch.
- Backtest: `h0:threshold_wf:1`, hit rate only, no returns or costs. No edge over always-buy; the
  figures and their sources are `presentation/claims.md`.
- `backtest-stale` merged at `34a7969` (an observed input older than 14 days holds as
  `stale_input`; a stale newest session fails the run). Not yet deployed to dev; the next train run
  will likely register a new model version.
- Suite at `34a7969`: 1,266 passed, gates pass (Lead rerun).

## Deployed

- Dev set built from empty by one `bootstrap` and proved on 2026-11-19: `verify` and `verify-agent`
  PASS (`evidence/2026-11-19/proof-2`). Clean run from an empty workspace in about 32 minutes
  (`evidence/2026-11-19/clean-run-2`). The App serves Outlook, History and Agent runs
  (`evidence/2026-11-19/app-check`).
- Free Edition workspace. Databricks stopped the App's compute on 2026-11-19 and again on 2026-11-20;
  the recovery is in `docs/known-issues.md`.
- `prod` has never been deployed. It validates only.

## Data

The local fetcher stays outside the repo, in `~/Developer/tempstock/data/fetch` (owner ruling,
2026-11-20); its output is `~/Developer/tempstock/data/raw` with a `manifest.json`, and bootstrap seeds
the raw volume from it. At 6 am MST today ERA5 1961 to 2026 was on disk except 1986, 2011 and 2012,
and the 2008 to 2013 span was still landing. After the fetch ends: rerun bootstrap for the 1961 to
1990 normals, re-measure the deck's numbers, rerun the metro study on WMT.

## Open

- Merged to `main` (`e021d9b`): `known-issues`, `restructure-bundle` (resources one file per resource,
  `run_as` per job so `prod` validates with the App, `aibi/`, the pipeline under `src/`, notebooks
  deleted) and `restructure-python` (dead fetch path, LICENSE). Open: `restructure-docs` (this record,
  the README) and `known-issues-2` (Genie trash of a foreign space and other follow-ups).
- Next: python phase 2 (package layout), then the proof rerun from `main`, dev deploy, backtest rerun.
- The 2026-11-20 stop came at 8:48 am MST, 4 minutes after the SQL warehouse hit Free Edition's daily
  limit; the stops are most likely that limit, not a 6 h cap (inference). It resets at 00:00 UTC.
- Planned, owner's yes pending: open the repository as a workspace Git folder, pulled to `main` after
  each push; deploys stay with bootstrap.
- Visual deck: built from `presentation/deck.md` as a private Slides artifact (11 slides with speaker
  notes), not previewed. The owner reviews it, retakes the App screenshots and rehearses two Genie
  questions before the recorded walkthrough.
- Owner calls: the crewkit bump, and making `crewkit` public so CI runs the agent layers (the Lead
  scans its tree and history for secrets first).
- Delivery harness (plan stage 8), the crewkit evaluation, a 48 h soak count from 2026-11-19 2:39 pm
  MST, the MCP recording and any publish (the owner's word).
- Owner's word held on `46d8cbe`: it carries a `Claude-Session` trailer against the no-trailer rule;
  rewriting would force-push `main`, so it stays.

## Status

| Item | State | Next |
|---|---|---|
| Plan | `targets/weather-signal/PLAN.md`; rulings in `state/decisions.md` | none |
| Foundation, agent, UI, bootstrap, WMT switch | Merged; each ended on a clean break review (`history.md`) | none |
| Proof (teardown and reprovision of dev) | PASS 2026-11-19 | rerun after the normals fetch |
| Backtest staleness | Merged `34a7969` | deploy to dev, rerun the backtest |
| Presentation | Merged `a73743a`; claims in `presentation/claims.md` | visual deck review |
| Repository layout | Bundle and python lanes merged; docs lane open | merge, then proof rerun |
| Cost | $0 beyond the Claude plan (Free Edition, free Open-Meteo, free Alpha Vantage) | none |
