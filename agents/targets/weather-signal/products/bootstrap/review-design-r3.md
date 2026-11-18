---
slug: bootstrap
target: weather-signal
task: design_review
round: 3
reviewed: plan.md (round 3, 64 KB), 2026-11-18
read_at: ui c4d5f14, agent a30b69f, read-only; no scratch clone made, nothing deployed, nothing written to the workspace
second_opinion: not run
---

# bootstrap design review, round 3

Measured means I ran it on darwin against dev with read-only calls (SELECT, `SHOW`, `apps get`, `experiments list`, `pipelines list`, `git merge-base`, `git merge-tree`). Read means taken from source or the plan. Three must-fix candidates follow. None binds until a separate skeptic reproduces it.

## A and B

**B closes.** All 16 `__materialization_` tables in the workspace match `^__materialization_mat_0e6763d6_adb3_49ec_a92d_0973d5cd50c6_[a-z0-9_]+$`, the current pipeline's id (measured: 16 of 16, no other id, `list-pipelines` shows the one pipeline). The exclusion rule and its foreign-id test hold.

**A closes in design, with two parts unmeasured.**
- The retirement sequence is sound. `unbind`, then `plan` expecting `create`, then `destroy`: the plan is the observable of the state, and `destroy` acts on state, so a plan that shows anything but `create` stops the Lead before the destroy. Control for this is the r2 skeptic's `0 to add ... 1 unchanged` on the old bundle.
- The running App does not depend on the old folder. Measured: `active_deployment.mode` is `SNAPSHOT`, and `deployment_artifacts.source_code_path` is `/Workspace/Users/3d1e2e09-.../src/01f1e38a...`, a copy under the App principal's own path, while `source_code_path` points at the old bundle folder. Removing `.bundle/weather-signal-ui-app/dev` does not touch the served copy.
- Not measured, as the plan says: `bind` on an App, and what `unbind` and `destroy` do to a direct-engine state. Both need a write. The plan's own first dev run measures them; a rehearsal on a throwaway `tN-` App first costs one of the three slots.

## Must-fix candidates

### N1. `setup.done`'s grant equality fails on inherited rows, so phase 7 is never Done

Plan, "Setup without writes": "the grants on each object equal the expected set ... read with ... `SHOW GRANTS`". On dev, `SHOW GRANTS` on a view returns the schema's inherited grants beside the direct ones (measured). A view's expected set is the App's `SELECT` alone, so equality is false on every run: `done` is `NotDone`, `run` replaces nothing (hashes match) and the second `done` is not `Done`, which is exit 1 by the driver rule. It also breaks "a rerun on dev writes nothing". The UI Engineer's before and after files came from the REST grants call, which lists direct grants only; the plan switched to `SHOW GRANTS` without carrying that over.

```
databricks api post /api/2.0/sql/statements --profile weather-signal --json '{"warehouse_id":"5614ef5d495acf76","statement":"SHOW GRANTS ON VIEW workspace.dev_gold.v_ui_calls","wait_timeout":"30s"}'
```

Returns `1b895fd1-...|SELECT|SCHEMA|workspace.dev_gold` (the runner, inherited). `v_ui_backtest` returns the App's direct `SELECT|TABLE` row and the same inherited row.

Fix: compare only rows whose `objectKey` is the object itself, and say so in the plan and in `test_setup_done.py` (a fake that returns an inherited row).

### N2. Pass line 6 cannot pass on `scratch` or `accept`

Line 6 needs at least one row in `gold.signal`, `recommendations` and `agent_runs`. On `scratch` and `accept` phase 13 runs the agent only as `agent run --dry-run`, which writes nothing: `agent/hour.py:162` (`_write` returns 0 under `dry_run` without `store.merge`) and `hour.py:226` (`_end` skips `insert_run`). A non-dry `--as-of` run is refused outside `dev_` (`hour.py:74`). So `recommendations` and `agent_runs` stay empty on every copy and verify exits 3 on line 6, on the only targets the acceptance runs. Read from the source at `agent` a30b69f, not run.

```
grep -n "dry_run" ~/Developer/databricks/weather-signal/.worktrees/agent/src/weather_signal/agent/hour.py
```

Fix: line 6 requires `gold.signal` on every target, and `recommendations` and `agent_runs` on `dev` only; or the phase writes one row under the prefix, which the agent's own guard forbids.

### N3. Line 4 compares "the champion's tags", and train step 5 puts the git commit in them

Train step 5 tags the version with `params`, `train_as_of`, `fit` and the git commit. Phase 11's done and the mutation row name three tags. Line 4 and the baseline's "Champion: the tags" name none. A fresh clone's commit differs from the commit that trained dev, and the baseline file is committed after that training, so a literal line 4 fails on every copy. Step 3's "compare with the current `@champion`'s tags" has the same ambiguity: with the commit included, every commit registers a new version.

```
grep -n "git commit\|champion's tags" plan.md
```

Fix: name the three tags in line 4, the baseline and step 3; keep the commit as a note, never compared.

## Should-fix

1. **The probe runs where the train job does not.** Phase 5 runs `weather-signal-train --probe`, which the plan runs from the Mac; phase 11 is `bundle run train` on serverless. A probe that passes locally says nothing about the serverless job's MLflow route, so the failure the probe exists to move earlier can still land at phase 11 after the backfill; one that fails locally (artifact upload from a laptop to `dbfs:/databricks/mlflow-tracking`) is a false "cannot be created". Run the probe as the job, `bundle run train` with a probe argument; phase 4 has already deployed it. Also define which errors are the refusal (exit 2) and which are Unknown (exit 1); the table gives no predicate. No MLflow experiment from a run exists here yet (`experiments list` shows only three deleted reviewer experiments), and `dev_gold.cdw_signal` has no versions (measured), so nothing local supports the route.
2. **What the probe leaves, and `--destroy`.** It leaves `cdw_signal_probe` with one version and `@probe`, and the experiment `/Shared/weather-signal-<prefix>train`, which train shares. UC registered models appear in `information_schema.routines` (measured: `dev_gold.cdw_signal`), so the probe model is in the baseline's inventory; it is consistent while every copy runs the probe. `--destroy` removes the model through the bundle and the schema, and the experiment through the residue list with the same path (read, not run). A deleted experiment moves to `/Users/<owner>/Trash/<name>` (measured on three), so the path is free for the next iteration. On dev the probe's experiment and model stay; say so.
3. **Adopt's done counts `delete` and `recreate` as done.** "An action other than `create`" includes them, and phase 4 then runs `bundle deploy`. Done should be `update` or the no-change action. More widely, phase 4 deploys whatever the plan holds. State that `deploy` runs without `--auto-approve` (the CLI's own prompt on schemas, volumes and pipelines then fails on closed stdin) and that any `delete` or `recreate` on a schema, volume, model or pipeline is exit 1 with the plan lines.
4. **"Bind refused for the type" has no predicate.** A lock held, an auth error or a network fault would otherwise print O11 and send the owner to delete the App. Match the CLI's refusal text; anything else is exit 1.
5. **Equality also breaks on a grant the plan did not make.** The reader principal the owner approved (`decisions.md`, "dbsql bound") will hold `SELECT` on the `v_ui_*` views; equality then fails, and `replace_and_grant` drops it on the next replace. Compare a superset, and re-apply the direct grants read before the replace.
6. **Evidence predates the design.** `bootstrap-r3/plan-accept.json` still carries the seven `v-ui-*` `uc_securable` App resources the plan drops (measured, 29 entries). The accept `validate` and `plan` therefore did not run the shape the plan describes. Removing those resources on dev's bound App is expected to revoke the App's `SELECT` at phase 4 until phase 7 grants again; that is unmeasured. Rerun `-t accept` after the Engineer's `resources/app.yml`.
7. **Phase 12's done is "rows through `TRAIN_AS_OF`".** `TRAIN_AS_OF` is an instant at least 24 h past a close; backtest rows are session dates. State the comparison (the last session date at or before `TRAIN_AS_OF - 24 h`), or a weekend `TRAIN_AS_OF` leaves the phase NotDone.
8. **Function grants after a replace are expected, not measured.** The expected set for a function is the runner's `EXECUTE` (measured direct on `fn_prices`; `fn_ui_calls` has no grants at all). `DESCRIBE FUNCTION EXTENDED` shows no comment row on a function without one (measured); the `ddl:<sha>` read stays unverified until build.

## Not broken

- **Pass line 5.** `jobs.champion` (`jobs.py:90`) returns `AlwaysHold` for an absent alias and for a tag whose `kind` is unknown; the added `not AlwaysHold` assertion and the per-session comparison do exercise the registered champion. The `{"kind": "other"}` mutation fails lines 4 and 5 and is put back by a new version, which line 4 tolerates.
- **Branch checks.** Measured: `foundation-r2`, `analysis`, `foundation` and `main` are ancestors of `ui` (c4d5f14, a merge of `foundation-r2`). `agent` is 1 ahead and 62 behind `ui`, and `git merge-tree --write-tree agent ui` conflicts in `uv.lock` only (pyproject merges). PID 34617 is still alive, which is the plan's condition for keeping the foundation worktree.
- **`replace_and_grant` as a unit.** The kill-between-replace-and-grant case recovers, since the hash then matches and the grant check finds the gap, provided `run` has a grant-only path; the plan implies one and the test does not name it (add it).

## Not checked

`bind` on an App, `unbind` and `destroy` on a direct-engine state, the probe, `train` and the `ddl:<sha>` function comment (each needs a write). `bundle validate` and `bundle plan` from a scratch clone (no new fact this round; the Engineer's r3 accept run stands). The second opinion.
