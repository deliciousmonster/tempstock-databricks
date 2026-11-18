---
slug: bootstrap
target: weather-signal
task: design_review
round: 5 (the owner's one confirm)
reviewed: plan.md (round 5, diffed against scratch/plan-r4.md), 2026-11-18
read_at: ui 124766b for source; dev workspace for measurements
second_opinion: not run
---

# bootstrap design review, round 5

Measured means a read-only SELECT on dev (profile `weather-signal`, warehouse `5614ef5d495acf76`) or a read of the plan fixtures and source on darwin. Nothing was deployed, written to Databricks, committed or sent. No scratch copy was made.

Verdict: no must-fix remains. M1 closes. All five r4 should-fix items close in the design. Four new should-fix items follow; R5-1 is the one the Lead should settle before the first `t1_` run.

## M1: closes

- Measured: `SELECT count(*), sum(path LIKE '/Volumes/workspace/dev_bronze/%'), sum(path IS NULL), count(DISTINCT path) FROM workspace.dev_silver.weather_observed_daily` returns 554,500, 554,500, 0, 31. A second pass with a strict shape regex (`raw/<source>/yyyy/mm/dd/hh/<64 hex>.json.gz`) finds no row outside it. Every value begins with the prefix the rule requires, so the rule's "any other value fails" branch does not fire on dev.
- Measured: no other digested column carries `/Volumes/`. Line 3's string columns are `weather_observed_daily.cbsa_code` and `.path`, `metros.cbsa_code`, `cbsa_name`, `point_place`, `state`, and `prices_daily.ticker`; `LIKE '%/Volumes/%'` returns 0 on each. A type query over the seven tables finds no non-numeric, non-date, non-STRING column, so no array or struct hides a path. The `dev_gold` string columns sit in tables line 3 does not digest.
- Read, then checked against the source: the rule would let a `t1_` copy match on the path column. `normalize_path` strips `/Volumes/<catalog>/<prefix>bronze/`, and the rest is `raw/<source>/yyyy/mm/dd/hh/<key>.json.gz`. The key is `landing_key(source, endpoint, params, slot)` (`envelope.py:17-23`), which holds no scope name, so a copy fetched under `t1_` and dev both normalize a given slot to the same string. `t1_bronze` and `t10_bronze` cannot collide, since the strip includes the trailing `_bronze/`. The path column therefore does not stop a `t1_` match. R5-1 below is why the rows still will not match.
- Read: the mutation tests catch a wrong-file path. Line 3 digests the normalized `path` per row, so pointing one row at another in-scope file changes its tuple and the order-independent digest. `test_compare.py` carries that case, the `dev_bronze`-on-`t2_` case, a null, a relative path and a stray `/Volumes/` value in another column, and the plan's table has the matching row. Unit-only, as stated, because the table is pipeline-owned. Not run; the test does not exist yet.

## r4 should-fix items

- S1, phase 4 default-deny: closes. The type is the second key segment. The recorded fixtures (`evidence/2026-11-18/bootstrap-r4/plan-scratch.json`, `plan-accept.json`) hold keys of three segments, and four for the `.grants` or `.permissions` children of `schemas`, `volumes`, `registered_models` and `secret_scopes`, all beginning `resources.<type>.`. `jobs` is the only safe type and an unknown type is denied. `secret_scopes` is judged as itself, including its child entry. The `test_plan_parse.py` row covers it.
- S2, run-ID retrieval: closes, with one wording fix (R5-3). The `train` job's task key is `train` (`plan-scratch.json:366-410`), so the lookup finds it. The `Run URL:` line exists in recorded runs (`evidence/2026-11-18/backtest/r10-run1.log:5`).
- S3, sha256 seed check: closes. Measured: `SELECT path, length, sha2(content, 256) FROM read_files('/Volumes/workspace/dev_bronze/raw/open-meteo-era5/1991/01/01/00/', format => 'binaryFile', recursiveFileLookup => true)` runs on dev and returns one row of length 89,661. Cost on the full archive is unmeasured, as the plan says. See R5-4 for the path format.
- S4, coverage from `raw/`: closes. No coverage rule reads `tables/` now; the price check opens the `raw/` envelopes with the ingest's own parser and the calendar `jobs.load_calendar` reads.
- S6, the `--check` ledger rule: closes. Read: `record` is `backfill.py:185`, `append_local` is `om_ledger.py:73`, and `sender_lock` is taken at `backfill.py:270` and `history.py:189`. The plan names all three as never called by `--check`, and `test_seed.py` asserts it, including success while the lock is held. Dev's chain (PID 34617, `hl-backfill2.sh`) is still in `ps`, so the exit-75 refusal for seeded runs has a live case today.
- S5, S7, S8, S9, runner identity and leap years: read in the diff; each is stated as the r4 review asked, and none opens a finding.

## New should-fix items

### R5-1. A `t1_` fetch copy cannot equal dev's baseline on `weather_observed_daily` or `normals`

Measured: dev holds 310,250 of its 554,500 `weather_observed_daily` rows dated before 2013-06-27 (minimum date 1991-01-01), in 17 of its 31 files. Read: at `ui` 124766b, `ERA5_START = HISTORY_START` (`backfill.py:30`) and `HISTORY_START = date(2013, 6, 27)` (`history.py:28`), so `backfill.plan` asks for ERA5 from 2013 only. A clone's fetch path therefore lands 14 files, not 31. Line 3's digest of `weather_observed_daily` rows dated at or before `D` differs, and `gold.normals` (`NORMALS_YEARS = (1991, 2020)` over the years present, `index.py:8`) differs with it. Seeded iterations are unaffected, because the archive carries the 1991 to 2007 files. The plan never mentions this; its only "1991" is the example path. The design predicts a red first iteration that costs about three Open-Meteo quota days and says nothing is wrong. Nothing destructive follows, so this is not a must-fix, but the Lead should settle it before build: restrict the `t1_` comparison to rows from 2013-06-27 with `normals` named as the expected difference, or seed `t1_` with the 1991 to 2007 `raw/` files only, or record the baseline from a clean fetch.

### R5-2. The plan's reason for the path rule's strength is wrong

The text says file names are the sha256 of the content. Measured: the file named `5e7a66192d83...74e0a.json.gz` has content sha256 `dbbae8234078...a0b957`. Read: the name is the request key (`envelope.py:17-23`). The wrong-file test still works, since a different slot or request is a different key. The text should say the name names the request and slot, and that value columns, not the path, prove content. It also means a `t1_` refetch keeps the same path.

### R5-3. The `Run URL:` line carries a query string

`evidence/2026-11-18/backtest/r10-run1.log:5` reads `.../jobs/396313915233032/runs/403049366694521?o=7474649871717555`. "The last path segment" taken by a string split returns `403049366694521?o=7474649871717555`. Say "the last segment of the URL's path, query dropped", and put a `?o=` line in the `test_model_probe.py` fixture.

### R5-4. `read_files` returns `dbfs:/Volumes/...`

Measured above: the `path` column opens with `dbfs:`. The seed comparison to the manifest has to strip the scheme and the volume root, or every file reads as missing. State it in the phase 5a text and test it in `test_seed.py`.

## One confirm: is the first-iteration paragraph sound?

Sound on its own terms, with three limits.

- It is a diagnostic, not a gate. `path` is in line 3's digest, so equal digests already imply equal path sets. The paragraph adds a readable set diff and nothing the compare would miss.
- "The first seeded iteration" is `t2_`, since `t1_` is the fetch run (plan, "Seeded or fetched"). `t1_` cannot make the check pass, because its path set is 14 against dev's 31 (R5-1). The rule's first live use is therefore on a run that is expected to differ.
- "Before line 3's digest is trusted" implies a state where the digest is untrusted; nothing in the plan defines it. Say that a failed set equality fails line 3 and stop.

The owner's "one confirm" meant this review round. The paragraph reads it as an extra run-time check; it can stay as a diagnostic under another name, or go, with no loss.

## Not checked

- Phase 4 on closed stdin without `--auto-approve`, Files API PUT atomicity, and the grants on a registered model: unmeasured, as in r4.
- `read_files` cost over the full archive.
- The `test_compare.py` and `test_seed.py` cases: they are specified, not written.
- No second opinion run.
