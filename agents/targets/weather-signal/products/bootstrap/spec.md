---
slug: bootstrap
target: weather-signal
task: build_change (reconciled spec, review r5 S4)
written: 2026-11-18
branch: bootstrap off ui, worktree .worktrees/bootstrap
sources:
  - plan.md round 5 and review-design-r5.md (R5-1 to R5-4)
  - ../wmt-switch/plan.md r5, "Bootstrap, amended (lane 3)"
  - ../wmt-switch/scratch/plan-r3.md and plan-r2.md, B1 to B10 as r3 and r5 keep them
  - state/decisions.md, owner rulings of 2026-11-18 (fresh land, destroy then bootstrap, schemas
    <prefix>raw/daily/signals/app, prefixes now and a second workspace later, train and register,
    "its a poc")
supersedes: plan.md wherever the two differ
---

# bootstrap: one command from the repo and the raw archive

## Invariant

From a clone and `~/Developer/tempstock/data` (the archive `agents/tools/archive-bronze.py` writes),
`weather-signal bootstrap --profile <p> --target dev --seed-from ~/Developer/tempstock/data` builds
the whole project on an empty workspace: principals, bundle (schemas, volumes, jobs, pipeline,
dashboard, Genie space, App, registered model, secret scope), the raw volume from the archive, every
derived table, setup's tables, views and grants, the App deployment, a trained `@champion`, the
backtest and the snapshot. Each phase asks the workspace whether it is done; a probe that cannot
answer stops the run with exit 1 before it writes. A seeded run makes no Open-Meteo, Yahoo or Alpha
Vantage call.

## What is kept, what is cut

Kept from plan r5: the frozen `Scope` and its rules; `checked` phases with done, run, done again;
`bundle plan -o json` as the bundle's done, with phase 4's default-deny guard (only `jobs` may be
deleted or recreated); the App in the main bundle, its grants by
`${resources.apps.ui_app.service_principal_client_id}`, `setup` granting it `SELECT` on the views;
principals by `lookup:`; no pinned runner, App or warehouse id; `schema_prefix` with no default;
the train job and the champion's three compared tags; `--seed-from`; the backfill and history loops
for an unseeded run; the baseline with the path rule (owner, "Normalize, one confirm"); `--destroy`
for `scratch` only.

Kept from the amendments: B1 (tickers come from `config.TICKERS`; the model name follows lane 2),
B2 (the schema rename, a last commit after lane 2 merges), B4 (seed skips Yahoo and Alpha Vantage
envelopes whose ticker is not in `config.TICKERS`, read from the envelope's request), B5 (the seed
reads the archive tool's manifest: `files[].path|bytes|sha256`), B7 (the baseline is written from the
fresh dev set, which closes R5-1), B8 (the Lead's `t1_` seeding is a choice of archive, not code),
B9 (tickers and floors from config), B10 with R5-2 to R5-4; the dev preflight refusal over old state;
`prevent_destroy` on dev's raw schema and its `raw` and `ledger` volumes.

Cut (owner rulings or "its a poc"): the adopt phase and bind (the old App goes with the Lead's
destroy); the retire tool; coexistence, B3 and B6; the model probe phase (train is the probe, and a
seeded run spends no quota before it); `archive export` (the tool is the exporter); the read-only
`setup.done` with DDL hashes (setup reruns and re-grants in the same phase); the agent phase,
launchd and the provider service (the agent is on its own branch); the generated `install.md` and
the acceptance runner; the busy-workspace wait; the mutation table run live; the `--check` coverage
modes. Each is a later change if the POC needs it.

## Command

```
weather-signal bootstrap --profile <p> --target dev|scratch [--schema-prefix tN_] [--catalog workspace]
    [--warehouse-name <name>] [--seed-from <dir>] [--only preflight] [--skip-app]
weather-signal bootstrap ... --write-baseline <file> --cutoff <date>
weather-signal bootstrap ... --compare <file>
weather-signal bootstrap --profile <p> --target scratch --schema-prefix tN_ --destroy --yes
```

Scope: `--profile` required; `dev` is prefix `dev_`, app prefix `dev-`; `scratch` needs a prefix
matching `t[0-9]{1,3}_` (`fullmatch`) and its app prefix is the same with `-`; `prod` and `accept`
are refused (accept waits for the second workspace). `--catalog` matches `[a-z_][a-z0-9_]{0,254}`.

Exit codes: 0 done; 1 a phase failed or a probe could not answer; 2 an owner step is missing, a
refusal, or a usage error; 75 another bootstrap of this scope holds the lock, or a sender lock is
held.

## Phases

1. preflight, reads only: `current-user me`; CLI version at least 1.26.0; Alpha Vantage key file
   readable; catalog exists; exactly one warehouse (or the named one); no
   `variable-overrides.json`; for `scratch`, no other `t*_` schema alive; for `dev`, refuse when
   the ops schema exists without the raw schema, or the bundle's `dev` state `metadata.json`
   records the old commit `9f88ad9`. This departs from the amendment, which also refused an absent
   `metadata.json`: the direct engine may write none, and that rule would then refuse forever. Under `--seed-from`, the archive verifies locally (each
   manifest file present with its bytes and sha256, no unlisted file under `raw/`).
2. principals: `weather-signal-runner` and `weather-signal-agent` each exist exactly once, else
   create with `workspace-access` and `databricks-sql-access`. Two of one name is exit 2.
3. bundle: done when `bundle plan -o json` lists only the no-change action. A `delete` or
   `recreate` on any type but `jobs` is exit 1 with the plan lines and no deploy; an unknown action
   or a missing key is exit 1. Run is `bundle deploy` with stdin closed and no `--auto-approve`.
4. secret: done when the scope holds `alphavantage-api-key`; run puts it over stdin.
5. seed (only `--seed-from`): done when the raw volume holds every kept manifest path at its bytes.
   Run uploads the missing ones with create-if-absent (never overwrite). A path present at another
   size is exit 1 naming it and the `databricks fs rm` line. Without `--seed-from`, phases 6 and 7
   take its place.
6. backfill (unseeded): `backfill --send` until exit 0; 65 runs `--retry-held` once at once and a
   second 65 is exit 1; 75 is exit 75; 1 sleeps 600 s, at most 6 passes.
7. history (unseeded): one pass each :20 UTC until exit 0, at most 72 h.
8. pipeline: done when every table the pipeline source names (`fq(...)` in
   `pipelines/weather_signal.py`) exists; run is `bundle run weather_signal`.
9. setup: always runs `setup.run` and its grants, then grants the App principal `SELECT` on every
   `v_ui_*` view in the same phase, so a replaced view never stays ungranted past the phase. This
   is the one phase that writes on a rerun.
10. app (`--skip-app` skips): done when the App's active deployment SUCCEEDED; run is
    `bundle run ui_app`.
11. train: done when `@champion` exists with tags `train_as_of` equal to `train.TRAIN_AS_OF` and
    `fit` equal to `threshold_wf v1`; run is `bundle run train`. The job fits at `TRAIN_AS_OF`,
    compares `params`, `train_as_of`, `fit` with the current champion (equal: writes nothing),
    else logs a pyfunc with a signature, registers a version, tags it, checks the tag-built model
    and the pyfunc agree on every training value, then sets `@champion`.
12. refresh: done when `signal_backtest` has rows and the `ui` volume holds `snapshot.json`; run
    is `bundle run backtest` then `bundle run ui_snapshot`. Live `score` is left to the schedule.

Every phase prints one line: its name and `done`, `ran`, or why it stopped.

## Baseline and compare (B7, the path rule)

`--write-baseline` reads the scope and writes JSON: per pipeline table in the compared list, the row
count and `sum(xxhash64(...))` over every column at or before the cutoff, with `fetched_at` and
`known_at` left out and every column called `path` normalized: it must begin
`/Volumes/<catalog>/<prefix><raw schema>/`, which is stripped; a value that does not is a failure
naming the table, the count and one example (R5-2: the file name is the request key, so the path
proves the request and slot, the values prove content). It also records the champion's three tags
and the backtest's calls digest at or before the cutoff. `--compare` recomputes on the scope and
exits 0 on equality, 1 naming each difference. The `read_files` paths of R5-4 are not used: the
seed's done reads the Files API listing, which returns `/Volumes/...` paths.

## Destroy

`--destroy --yes` only for `scratch` with a valid prefix, checked before any call. `bundle destroy
--auto-approve` for that scope, then a listing of schemas, Apps, jobs and pipelines carrying the
prefix; any residue is printed and exit 1. Nothing is deleted outside the bundle.

## Tests (unit, linux leg; nothing live in this lane)

`tests/unit/bootstrap/`: `test_scope.py`, `test_phases.py` (order; all done means zero writes;
unknown stops with zero writes), `test_plan_parse.py` (recorded r4 plan fixtures; default-deny),
`test_seed.py` (verify, upload only missing, size mismatch, B4 exclusion), `test_loops.py`,
`test_preflight.py`, `test_destroy_scope.py`, `test_baseline.py` (path rule cases),
`test_no_pinned_ids.py`, `test_pipeline_done.py`; `tests/unit/test_train.py`;
`tests/unit/test_bundle_schema.py` and the ui bundle tests updated for the App in the main bundle.
The schema rename adds `test_schema_names.py` in its own commit.

## Not done here

No live deploy, destroy or run (read-only workspace access in this lane); no second workspace; no
agent; `TRAIN_AS_OF` is provisional until the WMT backtest on the fresh set picks it (B9).
