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

## After break review r1

M1 fixed: `cli.not_found` also matches the CLI's "doesn't exist" (the words `workspace export`
prints for a missing path, Lead-measured), so a dev with no state passes preflight. M2: the seed
line names the price envelopes left out per ticker. S1: an unseeded run needs `--no-seed`; with
neither flag preflight refuses with exit 2. S2: the archive holds raw files only, so the `ledger`
volume starts empty after a seed, and the seed line says so. S3: SQL and volume-listing errors
are `Unknown` (exit 1), not tracebacks. Left as notes: S4, the Genie space names `v_ui_*` views
that do not exist at a fresh land's first deploy, unmeasured until a scratch deploy; S5, the
train job's MLflow experiment is not a bundle resource, so `--destroy` leaves it and the residue
check does not list it; S6, after the schema rename the "ops without raw" guard fires on the old
set (`dev_ops` without `dev_raw`), and the old-commit match stays as a second guard.

## Round 2 (owner ruling 2026-11-18 23:47Z, coordinator's amendments)

- Schemas are `<prefix>raw`, `daily`, `signals`, `app` and `ops` (plan-r2 B2). The views and
  functions the UI reads, `v_ui_backtest` among them, sit in `app`; the `ui` volume stays in
  `signals`, so the App reads `WS_UI_SCHEMA` and `WS_UI_SNAPSHOT`. The raw volume's bundle key is
  `raw_files`, because a bundle key is unique across resource types.
- Train splits on the data: `train.split_as_of` is midnight UTC of the middle session among the
  primary's sessions with both a close and an index row; the fit sees labels known before it and the
  rest stays for evaluation. The job logs the split. Phase `train` is done when a champion of this
  fit exists, at any split; `train` itself refits when the data has moved.
- Normals: 1961-1990 when every year of it is in the index; otherwise the mean over the index days
  in the training half (first such session up to the middle one), any year counting, so no day of
  year that the half covers is null. `signals.normals.period` names the window used.
- Seeding takes whatever the data folder holds: a manifest file not on disk is left out and noted,
  a file the manifest does not list is hashed and seeded, a listed file whose bytes differ is still
  exit 2. Preflight prints per source the file count and the slot spans, and names configured
  tickers with no price history. A rerun seeds what landed since. The history fetch lives outside
  Databricks (branch local-fetch).
- Not done: a seeded rerun does not refresh the pipeline, retrain or rerun the backtest on its own
  when new files land, because those phases read as done; run `bundle run` on them by hand.

## Round 3 (owner ruling 2026-11-19: seed, then catch up)

- Bootstrap is seed-only: `--seed-from` is required, `--no-seed` and the `backfill`/`history` loops
  are gone (the repo CLI loses both on local-fetch). The seed reads `manifest.json` and `raw/` only;
  manifest entries outside `raw/` (the fetcher's `fetch/` and `state/`) are ignored.
- Phase `catchup` runs after `seed`, before `pipeline`: `bundle run ingest --params catch_up=true`.
  The ingest job (`ingest/catchup.py`) reads the newest envelope per source, and per ticker for
  Yahoo, from the raw volume and fetches from the day after its slot end to now: ERA5 to today-8,
  Previous Runs to today-2, in backfill's chunks, oldest first, inside a 2000-unit weighted budget
  per run. Chunks past it are deferred, not failed; the job also runs the catch-up at 03:05 UTC, so
  the next day continues. A ticker whose history ends before the last closed session is refetched
  whole. A weather source with nothing landed is left to the data folder. Alpha Vantage keeps its
  own ledger. On `catch_up=true` a failed chunk or ticker is exit 1, which stops bootstrap.
- Schedules: the dev and scratch presets deploy them paused and bootstrap never unpauses them, so
  none runs before the catch-up has succeeded. Unpausing is the owner's step after bootstrap exits 0.
- Expected, not measured: a budget run (about 5 ERA5 year-chunks at the 400/minute pace) fits the
  task's 900 s timeout; no job run was made in this lane.
- The agent's tables and functions (`agent_runs`, `recommendations`, `fn_agent_inputs`,
  `fn_forecast_index`, `fn_prices`, `v_guard_hold`) sit in `signals`; phase `setup` creates them and
  grants the agent principal through `setup.run` and `setup.grants`.

## Round 4 (first live run on dev, 2026-11-19)

- The bundle phase failed: Genie refused `resources.genie_spaces.ui_genie` with a 403 because the
  `v_ui_*` views did not exist yet (break r1 S4, now measured). The space leaves the bundle. Phase
  `genie`, after `setup`, lists spaces and creates `<prefix>weather-signal` from `genie/space.json`
  when absent; `--destroy` trashes the scratch one and the residue check lists any left. The space
  carries no bundle permissions; the runner's bundle-level CAN_VIEW was for the wheel, not Genie.
- The partial dev state (`.worktrees/reprovision`, read only) holds 38 keys, none for Genie, and
  every one is in this branch's bundle, so the next plan there deletes nothing (compared against
  the t9_ plan's keys; a dev plan was not run).
- A failed CLI call's Stop now carries its `Error:`/`API` lines from anywhere in the output, then
  the last lines of stderr and of stdout; the deploy's error had scrolled above eight `Created` lines.

## Round 5 (second live dev run, 2026-11-19: stopped at train)

- The champion probe's bare `MlflowClient()` built its registry from the local sqlite tracking URI
  and mlflow 3.18 refused. `command.uc_client(profile)` passes `databricks://<profile>` and
  `databricks-uc://<profile>` and sets nothing process-wide. Measured read-only on dev: the model
  exists with no aliases and `champion_tags` returns None. Training runs in the train job, where
  `databricks`/`databricks-uc` resolve to the job's own workspace.
- Preflight stops with exit 2 when `databricks.connect` is missing and a Spark phase lies ahead,
  naming `.venv-connect`; `--only preflight` prints it as a note.
- Phase `genie` waits up to 60 s, every 3 s, for a new space to list before its done-check.

## Not done here

No live deploy, destroy or run (read-only workspace access in this lane); no second workspace; no
agent; `TRAIN_AS_OF` is provisional until the WMT backtest on the fresh set picks it (B9).
