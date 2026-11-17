---
slug: foundation
target: weather-signal
task: framing_review
round: 3
reviewed: 2026-11-17
plan: products/foundation/plan.md (round 6, 129,682 bytes, 1,251 lines)
prior: products/foundation/framing-r2.md (round 2, Verdict: revise, eight changes)
scope: owner, "Round 6, then build" (state/decisions.md, 2026-11-17): confirm framing r2's eight changes only
reviewer: maintainer proxy, Claude Opus 5.5. The plan's author is also Claude, so this is a same-family review. No second opinion ran: no key file under ~/.config/developercrew/.
---

# Framing review, round 3: weather-signal foundation

All eight of framing r2's changes are closed in round 6. None of the fixes contradicts Databricks
practice as far as this review could read it. Nothing here is new scope. The notes after the table
are wording or first-deploy checks, not verdict items.

## Read for this review

`plan.md` round 6, the sections each r2 change touches and the item map (1243-1251);
`scratch/design6/probe_b.py` and `probe_b.out`. Nothing was run against the workspace.

## Framing r2's changes

| # | r2 change | Status | Plan line |
|---|---|---|---|
| 1 | Egress probe to Alpha Vantage and Previous Runs; a failure row for Alpha Vantage refused | closed | 288: both hosts answered `HTTP 200` from a serverless Connect UDF (measured); jobs compute named as a different path, confirmed at the first `dev` ingest. 385: ingest row names F6a. 923 F6a: `unreachable`, `check` fails on 3 in a row, `stale_prices` hold, Mac takeover held as an owner question (1155-1158). Item map 1243 |
| 2 | Two principals, agent `MODIFY` on `gold.recommendations` only, `ops` schema with schema grants, 201-204 and README updated, one-principal column | closed | 302-333 (table with both columns); 247-253 (what the split leaves uncaught, per column); 335-339 (`ops`, schema-level grants); 1093 `test_agent_contract.py` as the agent. The agent's `MODIFY` also covers `gold.agent_runs`, its own unguarded log (1026); that is within the change. Item map 1244 |
| 3 | Job principal: `CREATE TABLE`, `CREATE MATERIALIZED VIEW`, `READ VOLUME` on `bronze.seed`, `EXECUTE` on the model, asserted | closed | 329 (grant statement accepted, measured round 6); 1075 `test_bundle_schema.py` with mutations "drop `CREATE MATERIALIZED VIEW`", "drop `bronze.seed`". Item map 1245 |
| 4 | `prevent_destroy` on `prod` schemas and volumes, asserted; destroy behaviour unverified | closed | 341-347; 1027-1028; 1075 (mutation on `bronze.raw`). Item map 1246 |
| 5 | Retention properties in `setup`, held in step 2, repair window named; allowlist from history and predictive optimization; row filters and masks | closed | 892-897 `setup`; 135-142 step 2; 220-228 repair's reach (30 days, read from docs, not measured); 152-156 allowlist; 1071 and 1072 tests. Item map 1247 |
| 6 | Wheel to serverless: `artifacts`, job `environments`, pipeline `environment.dependencies`, Connect matched | closed | 755-763 (environment version 4, Python 3.12.3, Connect 17.3 pinned on the Mac); front matter line 11; `performance_target: STANDARD` 749-752; 1075 asserts. Item map 1248 |
| 7 | Row tracking, audit and query history, table lineage, data quality monitoring in alternatives | closed | 967-990, each with what it gives and why adopted or not; the daily lineage and audit writer cross-check adopted as a warning (783-784, 981-986). Item map 1249 |
| 8 | `UPDATE` and `DELETE` on `gold.recommendations`; agent contract as the agent principal | closed | 1090 `test_recommendations_table.py`; 1093 `test_agent_contract.py` (refused `INSERT` and `ALTER` on `gold.signal`, `UPDATE` and `SELECT` on `ops.guard_state`). Item map 1250 |

## Does the agent own a table

No. Under the plan's grants the agent principal can create nothing, so it owns nothing. Its grant
set (330) is `USE CATALOG`, then `USE SCHEMA`, `SELECT` and `EXECUTE` on `gold`, and `MODIFY` on
`gold.recommendations` and `gold.agent_runs`. It holds no `CREATE TABLE` on any schema. The tables
it writes are made by `setup`, which runs on the Mac through Connect as the owner's profile
`weather-signal` (383, 776). So the Unity Catalog owner of `gold.signal` and `gold.recommendations`
is the human owner, which also fits `UNDROP` and `guard repair` being his acts (240).

The round 6 probe (291, 316-319) shows `MODIFY`'s reach, not ownership. In `probe_b.py` the owner
creates `recs` (line 84) and grants the probe principal `SELECT, MODIFY` (line 107). With only those
it shortened `delta.deletedFileRetentionDuration` and unset `delta.appendOnly`, and its `DROP TABLE`
was refused for lack of `MANAGE` (`probe_b.out`), which an owner would not be. This matches round 3's
finding (119-121) that `MODIFY` is enough to unset `appendOnly`. Removing ownership from the agent
would not remove the capability. The plan already counts it as detected, not prevented: guard step 2
holds both retention durations and `appendOnly` on `gold.recommendations` (135-142), and test 1072
covers both mutations.

Two loose ends in the text, neither a verdict item:

- Line 317 says "on its own table". It should say "on a table it holds `MODIFY` on (owned by the
  owner)", so nobody reads the probe as an ownership result.
- No line names who creates `gold.agent_runs` ("defined in products/agent", 360). Under these grants
  the agent principal cannot create it. If products/agent gave the agent `CREATE TABLE` on `gold` to
  make it, the agent would own `agent_runs` with `MANAGE` and could create any table in `gold`. The
  products/agent plan, or `setup` here, should create it as the owner. Read from the UC privilege
  model, not run.

## Notes, not verdict items

- r2 change 1 asked for the probe from a serverless job. Round 6 ran it from a serverless Connect UDF
  and says jobs compute is a different path. The first `dev` ingest settles it, and F6a covers a
  refusal, so that suffices. It is expected to pass, not measured on jobs compute.
- The pipeline's `environment.dependencies` takes `../dist/*.whl` (758). Bundles rewrite local wheel
  paths in job `environments`. Whether they do the same in a pipeline's `environment` was not read
  here. The plan defers it to the first `dev` deploy (760-761), which is where it fails if it fails.
- Line 335 says `gold.v_guard_hold` is "owned by the job principal". `setup` creates it as the owner
  (776), so the owner owns it. Both identities can read `ops`, so the view works either way. Only the
  wording is off.

Verdict: sound
