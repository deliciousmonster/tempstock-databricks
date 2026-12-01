# Workspace polish on dev, 2026-12-01 9:08 to 10:30 am MST

Owner's survey answers (2026-12-01): "Comments, tags, descriptions (Recommended)" and
"Experiments into the bundle". Branch `worktree-agent-a775e95f9cdb9a0b6`, cut from main at 9c84ccf;
commits bc41f30, a50b844, 72ec8b2, 3b316ba and this evidence. Not merged, not pushed; prod untouched.

## What changed

- `catalog/docs.py` (with `glossary.py`) holds a comment for every table, view and column the
  project writes, and the tags: `medallion_tier` (raw bronze, daily silver, signals and app gold,
  ops platform), `project=weather-signal` and `owner_role` (the crew role owning the code).
- The pipeline takes each dataset's comment from it. `setup` writes job-owned tables with column
  and table comments in their `CREATE`; an older guarded table gets them once, inside a guard act;
  it comments view and pipeline-table columns where they differ and tags every schema, table and view.
- Every job has a `description` and an `owner_role` tag; the pipeline has the tag (the pipelines
  API has no description field). Volumes, schemas, the three functions and the model have comments.
  The model's says score loads `@champion` only once the gate passes and holds `no_champion` otherwise.
  Train now writes each version's description from its gate tags.
- Catalog `workspace` is Free Edition's and the SQL warehouse is not the bundle's: neither is
  commented nor tagged here.
- MLflow experiments are bundle resources: `${workspace.root_path}/agent-experiment` and
  `/train-experiment`, tagged `weather_signal_experiment=<prefix>agent|train`, held on dev by
  `dev_holds`. Train gets `--experiment-id ${resources.experiments.train_experiment.id}`; the agent
  finds its own by tag and traces nothing rather than create one.

## Before (measured on dev, 8:40 to 9:00 am, before any change)

- Tables and views with a comment: 2 of 37 (raw_envelopes, prices_intraday).
- Column comments: 0 (information_schema.columns, 535 rows including `__materialization_*`).
- Schema tags and table tags: none.

## Deploy (measured)

- `bundle validate` then `bundle deploy -t dev --profile weather-signal` with wheel tag e5b95e2ad8d0
  (`weather_signal.deploy.wheel.tag`), schedule_pause UNPAUSED as dev's target sets.
  - The first deploy failed on the experiments, twice: the key `train` collided with the job's (validate),
    then experiments/create refused a missing `experiments/` parent folder. Fixed in a50b844;
    the third deploy created both experiments and their permissions and updated the train job.
  - Redeployed at 9:41 am with tag 441d9dfb0511 after 72ec8b2: 6 resources changed, 0 created or deleted.
- Pipeline update d774c25b, started by hand at 9:14 am, COMPLETED at 9:17 (incremental, no full
  refresh). It applied the new table comments.
- `weather-signal setup` ran twice from the worktree's `.venv-connect` (9:17 to 9:25, 9:42 to 9:47),
  exit 0 both times, with the runner and agent ids. Each `CREATE OR REPLACE VIEW` drops the views'
  grants, so after each run SELECT on the eight `v_ui_*` views went back to the App's principal
  and the reader. `grants get` on all eight matched the record taken before setup.
  The functions' EXECUTE for the runner is setup's own grant and was present.
- Model versions 1 and 2 described from their tags, both "failed, so not @champion; score holds
  every call no_champion"; a second pass wrote 0.

## Found on dev and fixed (72ec8b2)

- Pipeline tables kept none of the column comments carried in their datasets' column metadata.
  After update d774c25b: 273 of 397 columns commented, and every gap was a pipeline-table column.
  `COMMENT ON COLUMN` on a materialized view (metros) and a streaming table (forecast_hourly) both
  worked, and both comments survived the scheduled 9:33 update (one incremental update; a full
  refresh was not tried). setup now writes them where they differ, and the metadata path is gone.
- v_ui_outlook's six call columns had no entry; they now share v_ui_calls'.
- The version description said "9032 shuffles"; gate_n is the walk's day count (gate.py), so it now
  reads "walk days", as does the column comment.

## After (measured, 9:48 am, DESCRIBE TABLE EXTENDED per object, tags from information_schema)

- Tables and views with a comment: 37 of 37. Columns with a comment: 397 of 397.
- Tables and views with all three tags: 37 of 37. Schemas: dev_raw, dev_daily, dev_signals,
  dev_app and dev_ops each carry all three tags; dev_ops is `medallion_tier=platform`.
- Schema comments 5 of 5, volume comments 3 of 3, function comments 3 of 3.
- Jobs with a description: 5 of 5 (`jobs get`), each with an owner_role tag; the pipeline's tags
  are owner_role and project. The registered model's comment is the new text.
- Experiments: 1254185069330042 `.../.bundle/weather-signal/dev/agent-experiment` (the agent's SP
  CAN_EDIT) and 1254185069330041 `.../dev/train-experiment`; the runner has CAN_READ on both through
  the bundle's permissions. `/Shared/weather-signal-agent` (3493807221268317) and
  `/Shared/weather-signal-dev_train` (692931315693925) are still there and `active`.
- The guard: the 9:30 score run SUCCEEDED after setup's comment acts on the guarded tables;
  guard_state shows no open incident, with signal checked to version 161, past its CHANGE COLUMN commits.
- App: RUNNING, compute ACTIVE. Dashboard TempStock: published (embed_credentials true, revision
  of 2026-12-01 2:43 am MST, so not republished today), `users` CAN_READ.

## Verify (measured)

`proof verify --profile weather-signal --seed-from ~/Developer/tempstock/data --wait-min 5` from the
worktree's `.venv-connect`, against fresh copies of proof-5's bootstrap.json and bootstrap.log.

- `verify/`, 9:50 to 9:56 am: 35 of 38, 3 FAIL.
  - launch agent: the plist runs main's `.venv-connect` and the check wants the checkout it runs
    from, here the worktree. An artifact of where it ran.
  - dashboard: `databricks lakeview list` died with exit -6 and a gRPC fork stack in the
    verifier's subprocess; the same call from a shell at 9:44 answered.
  - App serves the outlook: `/api/outlook` reads snapshot.json (ui_snapshot, :15), which held the
    15:30 UTC as_of while v_ui_outlook had 16:30's from the 9:30 score. Same targets and actions.
- `verify-2/`, 10:17 to 10:20 am, after the 10:15 snapshot: 37 of 38. The dashboard and outlook
  checks passed; the only FAIL is launch agent, for the reason above. A clean 38 needs the same
  read-only command from the main checkout, which this lane doesn't touch; the 11-30 run did that.
- The bootstrap.json and bootstrap.log copies in both folders kept proof-5's sha1s (544385de...,
  2cbb4b97...).

## Experiment migration

Nothing moved. The /Shared experiments keep their runs and traces and stay reachable by name; no
bind, rename or delete. The Mac's hourly agent runs main's code, so it keeps tracing into
`/Shared/weather-signal-agent` until this branch is merged, after which it finds the bundle's
agent experiment by tag. Whether the agent's principal can find it (CAN_EDIT on the experiment,
under the owner's bundle folder) is read from the ACL, not yet seen in a run: the first merged
hourly run will show a trace id or `untraced:`.

## Left over from probing (measured)

- The `medallion_tier=silver` probe tags on dev_daily.metros and forecast_hourly were overwritten
  by setup's full tag set. The probe table and view were dropped.
