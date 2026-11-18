---
slug: bootstrap
target: weather-signal
task: design_review
round: 4
reviewed: plan.md (round 4, 1026 lines), 2026-11-18
read_at: ui c06d5e9, agent worktree, read-only; no scratch clone made, nothing deployed, no workspace folder created by me
second_opinion: not run
---

# bootstrap design review, round 4

Measured means I ran it on darwin against dev with read-only calls (SELECT, `SHOW GRANTS`, `jobs get-run`, `workspace list`, `ps`). Read means taken from source, the plan, or the r4 evidence JSON. One must-fix candidate (M1) follows. It binds only after a separate skeptic reproduces it.

## N1, N2, N3

All three close in the design.

- N1 closes. `direct_grants(cat, obj)` keeps only rows whose `ObjectKey` and `ObjectType` equal the object's own. `setup.done`, `replace_and_grant`, the baseline and line 2 all use it, and `test_setup_done.py` carries the three-row case. Measured again on dev: `SHOW GRANTS ON SCHEMA workspace.dev_gold` returns 8 rows, 4 of them with `ObjectType` `SCHEMA` and a different principal set from the volume's. `SHOW GRANTS ON FUNCTION workspace.dev_gold.fn_prices` returns the schema's `EXECUTE` row as well as the function's own, so the inheritance N1 describes is real and the filter is what stops it.
- N2 closes. Line 6 is split by target: `gold.signal` everywhere, `recommendations` and `agent_runs` on dev only, copies check that the tables exist with their columns. This matches `hour.py` lines 74, 162 and 226 (read): `--dry-run` writes nothing, and an `--as-of` run refuses non-`dev_` names.
- N3 closes. `params`, `train_as_of` and `fit` are named in phase 11, train steps 3 and 5, the baseline and line 4. `git_commit`, `mlflow_run_id` and `trained_at` are noted and never compared.

## Must-fix candidate

### M1. The line-3 digest includes `path`, which differs on every copy

`silver.weather_observed_daily` carries `path` (from `_metadata.file_path` in `transform.bronze`, and part of `FILL_KEY`). The path embeds the volume prefix. A copy's value is `/Volumes/workspace/t2_bronze/raw/...`; dev's is `/Volumes/workspace/dev_bronze/raw/...`. The plan's rule digests "every column except named fetch-time columns", and `path` is not a fetch-time column and is not named. So the line-3 digest for `weather_observed_daily` differs on every copy, whatever the data, and the "each column mutated in turn" test would demand that mutating `path` fail the compare.

Measured: columns on dev are `['rank','path','fetched_at','date','t_mean','t_max','t_min','cbsa_code']`, with `path` = `/Volumes/workspace/dev_bronze/raw/open-meteo-era5/1991/01/01/00/5e7a66...json.gz`. The other compared tables carry no `path` (`sessions`, `metros`, `prices_daily`, `temp_index_daily`, `normals`, `forecast_index` checked).

Reproduce:

```
databricks api post /api/2.0/sql/statements --profile weather-signal --json '{"warehouse_id":"5614ef5d495acf76","statement":"SELECT path FROM workspace.dev_silver.weather_observed_daily LIMIT 1","wait_timeout":"30s"}'
```

The result contains `dev_bronze`. Any copy of the same table under prefix `tN_` will contain `tN_bronze`, so the plan's digest cannot match.

Fix: strip `/Volumes/<catalog>/<prefix>bronze/` from `path` before the digest, or exclude it, and name it in the rule and in the mutation table.

Related, not binding: under the fetch path (`t1_`), `fetched_at` and price `known_at` also differ, and `_primary` picks a price source by `src_known_at`, so `prices_daily` could differ by design. The plan already says the first iteration measures; add one line saying which columns are excluded for that reason.

## The two new facts

### Runner identity

The owner-step list does not carry the 403. `grep servicePrincipal plan.md` finds nothing, and O1 to O11 and `HAND_STEPS` do not name a grant. `run_as` for the runner exists only in `databricks.yml:59-60` under `prod`; dev, scratch and accept have none, so the train job runs as the deploying user. The 403 therefore does not block any path this design runs. It blocks a prod deploy, which is out of scope.

Recommend a go-live-only owner step: grant the owner `servicePrincipal.user` on `weather-signal-runner` (the owner is an admin, so the permissions API works), have prod preflight print it, and note it in `install.md`. The runner's declared grants are never exercised on dev because jobs run as the owner; say so rather than imply they are tested. Should-fix, not must-fix.

### Leap years

The baseline compare is not sensitive to it. Dev and the copy run the same code on the same data, so both sides carry the same one-day shift and the digests agree. `transform.py:360` (normals, `F.dayofyear("date")`) and `:403` (forecast_index, `F.dayofyear("target_date")`) both key on day of year, and `jobs.py:171` and `ui/views.py:102` join on it.

Two consequences for the plan. The baseline bakes the flaw in: day 366 has only leap-year contributions, and every leap-year date after Feb 28 draws on the wrong normal. Fixing the pipeline later changes the `gold.normals` and `forecast_index` digests (lines 3 and 5) and possibly the fit and the calls, so the baseline, `TRAIN_AS_OF` and params must be rewritten in the same commit as the fix. Also keep `TRAIN_AS_OF` and `D` out of a leap year after Feb 28, or the fixture shares the shift. Say both in the baseline section.

## Should-fix

- S1 (read). Phase 4's destructive-plan guard lists schema, volume, registered model, pipeline and App. The plan JSON also has `resources.secret_scopes.alphavantage` (and `.permissions`), dashboards, genie and `model_provider_services`. A `delete` or `recreate` on the scope loses the key, and phase 2's done on rerun runs before phase 4. Make the guard default-deny: any `delete` or `recreate` exits 1 except a named-safe list (jobs). Classify `.grants` entries by the type segment.
- S2 (measured). `jobs get-run-output <parent run_id>` fails: "Retrieving the output of runs with multiple tasks is not supported" (run 367052964657732). The task run id (948457170930916) returns `logs` on serverless python_wheel_task. The plan must say to take the task run id from `jobs get-run`, how bootstrap gets the run id from `bundle run`, and whether the probe exits 0 on `PROBE refused`.
- S3 (read). The seed done check says "equal bytes, read by walking the Files API listing". A listing gives length only, and `archive-bronze.py` also compares length only (local against remote, lines 107 to 124). Say "equal length" and rely on the bronze `sha_ok` check or an explicit sha read.
- S4 (read). Coverage for `prices_daily` comes from `tables/` CSV ranges, but `raw/` is what uploads. In `archive-bronze.py` raw is copied and length-checked first and the tables are read afterward (lines 105 to 144), so a landing between the two gives tables newer than raw. Check coverage from the raw paths.
- S5 (read). A kill mid-upload may leave a partial file at a manifest path; the next run then hits "present with different bytes, exit 1" with no recovery line. Name one (delete that path and rerun). Whether the Files API PUT is atomic is unverified.
- S6. Ledger byte-identical, read from `backfill.py`, `om_ledger.py` and `lock.py`. Only a send appends to the ledger; `sender_lock` creates a separate `om-ledger.jsonl.lock`. Under `--seed-from` no phase sends, since phase 12 skips ingest, so the ledger can stay identical. The new `--check` mode must not call `append_local`, and should not take the sender lock or it exits 75 while dev's backfill holds it. Dev's chain is running now (PID 34617, ledger at 121 lines, measured), so the byte-identical assertion holds only after it ends or with dev's sends excluded. The plan already starts `t1_` after dev's backfill; say it for the seeded iterations too.
- S7 (measured). `scratch-t9_` and `accept` folders remain under `.bundle/weather-signal/`; the unprefixed `scratch` is gone. Destroy step 3's statement about it is stale. Neither is `dev` or `prod`.
- S8. Phase 4's "no entry other than no-change": the spelling of the no-change action is unverified, and the wheel rebuilds at deploy, so a perpetual `update` is possible. The plan marks it Unknown-safe; keep that.
- S9. `replace_and_grant` reads direct grants, replaces, and grants the union. The kill-between-replace-and-grant case is covered by the grant-only path. Whether a function replace drops grants is expected, not measured.

## Not broken

- Probe as the train job: `--params mode=probe` is a valid flag (CLI help), and the train job's `mode` parameter defaults to `train` (measured from `plan-accept.json` and `plan-scratch.json`). The Unknown stop and the `FEATURE_DISABLED` or `NOT_IMPLEMENTED` predicate are sound.
- The subset grant check: a reader's extra grant survives and the check still passes, which is the intent.
- The r4 evidence: validate and plan rc 0, 31 entries all `create`, App resources only `sql-warehouse` and `ui-volume`, and `gold.grants` depends on `apps.ui_app`. The `.err` files hold only the `development` deprecation warning.
- Seed upload without overwrite: the manifest checks and the never-overwrite rule hold up on a read, apart from S3 to S5.

## Not checked

- Phase 4 deploy on closed stdin without `--auto-approve`: expected to fail rather than proceed, not measured.
- `SHOW GRANTS` on a registered model: not supported on this workspace (`REGISTERED_MODEL is not enabled` on the grants API; SQL syntax rejected), so the model's grant rows are unmeasured.
- Atomicity of the Files API PUT.
- No second opinion run; no scratch `bundle plan`, since the r4 evidence stands.

## Verdict

One must-fix candidate, M1, with a one-command reproduction. It binds only after a separate skeptic reproduces it. No other finding blocks.
