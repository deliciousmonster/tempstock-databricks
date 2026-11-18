---
slug: bootstrap
target: weather-signal
task: reproduce_must_fix
round: 1
reproduced_against: review-design-r1.md, plan.md; source `ui` b709bf9 (git archive into a scratch dir, deleted), `agent` read only
skeptic: fresh Reviewer; commands run before reading the review's reasoning
---

# bootstrap design review, round 1: reproduction

Measured items ran on darwin on 2026-11-18. Databricks was read only (`grants get`, `service-principals list`, `bundle validate`); nothing was written there. Items about the plan are read from `plan.md`, since no bootstrap code exists to run.

| Item | Verdict | Basis |
|---|---|---|
| M1 | reproduced (read from source) | see below |
| M2 | reproduced (measured on dev) | see below |
| M3 | reproduced (measured) | see below |
| M4 | reproduced (docs and source; the rerun cost is read, not run) | see below |
| M5 | reproduced (read from the plan) | see below |
| M6 | reproduced, all three parts (measured) | see below |
| M7 | reproduced (read from the plan) | see below |
| M8 | reproduced (read from the plan) | see below |
| M9 | reproduced (read from the plan) | see below |

## M1: reproduced
`grep -n 'fq("gold"' pipelines/weather_signal.py` lists `temp_index_daily`, `normals`, `forecast_index` only. `grep -rn 'signal"' pipelines` finds nothing. `CREATE TABLE` appears only under `src/`, and `gold.signal` is a `TableSpec` in `src/weather_signal/setup_ddl.py:60`, built by `setup` (phase 4). `plan.md` line 157 puts `gold.signal` in phase 3's done list and line 141 stops the run when the second `done` is not `Done`. A fresh workspace therefore exits 1 at phase 3. Not executed, because no driver exists.

## M2: reproduced
Measured on dev: `databricks grants get schema workspace.dev_gold --profile weather-signal -o json` lists two principals only: the App `3d1e2e09-...` (`USE_SCHEMA`) and the runner `1b895fd1-...` (`CREATE_MATERIALIZED_VIEW`, `CREATE_TABLE`, `SELECT`, `USE_SCHEMA`). The agent `1d4f74a4-...` (`weather-signal-agent`) holds no schema grant, yet `grants get table workspace.dev_gold.recommendations` shows it holds `MODIFY`, so `setup.grants` ran for it (`setup.py:127-132` issues `USE SCHEMA, SELECT, EXECUTE ON SCHEMA gold` to it). The schema-level grant is gone while the table-level one survives, which is what a bundle-managed `grants: ${var.gold_grants}` (`resources/catalog.yml:19`, defaults and dev list in `resources/ui.yml:8-12,84-86`, no agent entry) predicts. Not measured: the order of events that removed it (a deploy after `setup`), and the plan's overrides content, which says only "the principals known so far" (line 153). The mechanism is shown; the plan's exposure is read.

## M3: reproduced
`stat -f '%Lp %N' ~/.config/alphavantage/API_KEY ~/.config/alphavantage` prints `644` and `755`. Plan O3 (line 283) is hard and requires mode 600. The key was not read.

## M4: reproduced
The Free Edition limitations page, fetched 2026-11-18, says "Apps run for up to 24 hours after being started, updated, or redeployed" and that the app is then automatically stopped. `plan.md` has no match for "24 h", "24 hours" or "24h". `databricks.yml` dev `presets: trigger_pause_status: PAUSED` is present, and plan phase 8 (lines 177-179) needs a snapshot under 75 minutes and "rows for the latest `as_of`" (self-referential, read). A dev rerun that starts jobs and an App was not run, since that would spend an Alpha Vantage call.

## M5: reproduced
Plan line 156: "A rerun redeploys", under phase 2 whose done is the summary listing; line 140-142 skips `run` when `done` answers `Done`. Phase 4 (line 160) says "Always runs" and also carries a done condition, and `test_phase_registry.py` (line 464) requires every phase to have both. The plan holds both readings. Not run.

## M6: reproduced
1. Measured: `re.match(r'^t[0-9]{1,3}_$', 't1_\n')` is `True`; `re.fullmatch` is `False`.
2. Measured in a scratch copy of `ui` with a `scratch` target added and no `--var`: `bundle validate -t scratch -o json` resolves schemas `bronze gold ops silver` and jobs `weather-signal-*`, the unprefixed names. With `--var schema_prefix=t1_` they become `t1_*`.
3. Measured: a `.databricks/bundle/dev/variable-overrides.json` holding `{"schema_prefix":"zz_"}` turns dev's `dev_` schemas into `zz_*`, so the per-target file outranks target `variables`; `--var` outranks the file. The pair `--target dev --destroy` is not in `test_destroy_scope.py` (plan line 470). Not run: a destroy.

## M7: reproduced
Plan line 229: an owner check's Unknown goes to "exit 1 naming the check; never treated as no", and the parenthetical "soft checks: warn, continue" sits in the No column only. O4's format is "unverified across Claude Code versions" (line 284) and O5's disabled status "is unverified" (line 285), both soft.

## M8: reproduced
Plan lines 393-399 compare seven tables by count; `gold.signal`, `recommendations`, `agent_runs`, `ops.*` are "reported, not compared", and grants, functions, views, App and the dashboard are not compared. Phase 10 (line 188) says "App RUNNING unless skipped". No baseline file is named (`grep -i baseline plan.md` has no match). Line 184 stops `install` only on `scratch`, and the final acceptance (lines 404-406) runs `--target dev` on the second workspace, so phase 9 runs `install --yes` on this Mac. `AlwaysHold` is the plan's own note (line 303).

## M9: reproduced
Plan lines 345 and 462: `test_install_doc.py` renders `steps.OWNER_STEPS` and `PHASES` and compares them to the doc. A step's check text and the callable preflight runs are separate (the callable is not named in the test's mechanism). No test is listed for the exit-code table, the flag list or the hand steps. Read from the plan; no code exists.

## Notes for the Engineer
- M2's agent grant is missing on dev today, independent of the plan. The Lead can decide whether that is an issue-track finding.
- Sub-claims not reproduced: none. Not executed anywhere: M1, M4 reruns, M5, M7, M8, M9 (design-level, plan is the only artifact).
