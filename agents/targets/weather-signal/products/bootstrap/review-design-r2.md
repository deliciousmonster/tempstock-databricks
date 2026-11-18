---
slug: bootstrap
target: weather-signal
task: design_review
round: 2
reviewed: plan.md (round 2, 622 lines), 2026-11-18
read_at: ui e430a4d (clean), read-only; read-only SQL and `apps get` on profile weather-signal; no scratch clone made, nothing deployed
second_opinion: not run
---

# bootstrap design review, round 2

Measured means I ran it against dev. Read means I took it from source or the plan. Two must-fix candidates follow; neither binds until a separate skeptic reproduces it.

## Must-fix (candidates)

### A. The dev App has no way into the main bundle

The plan puts the App in the main bundle for dev, scratch and accept (phase 3, item map M2). Dev's App `dev-weather-signal-ui` already exists and belongs to the old `weather-signal-ui-app` bundle. Dev's main-bundle state has no apps. Phase 3 on dev therefore plans `create` for a name that exists. The plan has no bind and no delete-and-recreate step, so bringing dev to the design (which the baseline needs) stops at phase 3, or takes the App out from under the running UI.

Reproduce:

```
databricks apps get dev-weather-signal-ui --profile weather-signal -o json
python3 -c "import json;print([k for k in json.load(open('$HOME/Developer/databricks/weather-signal/.worktrees/ui/.databricks/bundle/dev/resources.json'))['state']])"
```

The first returns the App. The second lists no `resources.apps.*` key (27 resources, none an app; measured). The deploy failure itself is expected from that, and I did not run it.

Fix: name the dev migration. Either `bundle deployment bind` for the App, or retire the `app/` bundle and say who deletes the old App.

### B. Baseline inventory line 1 cannot pass

Pass line 1 compares every table, view and function in the four schemas with the baseline. Dev holds 15 `__materialization_mat_0e6763d6_..._*` tables whose names embed the pipeline id (measured). A copy gets a new pipeline id, so those names are never reproduced, and the baseline file would carry names no run can match.

Reproduce:

```
SELECT table_name FROM workspace.information_schema.tables
WHERE table_schema LIKE 'dev_%' AND table_name LIKE '__materialization_%'
```

Fix: exclude the `__materialization_` prefix from the inventory, and say so in the baseline format.

## Should-fix

1. Pass line 5 does not exercise the registered champion. Line 4 compares tags only, and `jobs.champion` builds the model from the tag `params` through `from_params`, where any `kind` other than `threshold` becomes `AlwaysHold`. A bad tag scores silently as hold. Compare the `gold.signal` outputs on a fixed fixture, or the model version rows.
2. The pyfunc artifact the train phase logs is read by nothing (read).
3. Probe that a UC model version can be created on Free Edition in preflight. The plan finds out at phase 9, after days of backfill. The limitations page says nothing on MLflow or UC models (read).
4. `TRAIN_AS_OF` has no stated margin rule. Labels are deterministic now (measured: all CDW price lags 24.0 h, Yahoo `known_at` = close + 24 h), but the plan should say `TRAIN_AS_OF` must sit past the last landed close by that lag and that Yahoo history must land completely first.
5. The runner has only EXECUTE on the model (`resources/catalog.yml`), so a prod `train` lacks CREATE_MODEL_VERSION and alias rights. State which principal trains.
6. `--retry-held` waits to 00:00 UTC with no stated reason: `om_ledger.earliest_send` already enforces the 7000 cap. The wait is once per invocation, not per day, and bounded. Drop the wait or give the reason.
7. `setup` is a `reconcile` phase and does DDL and the guard-act reconcile each run (read, `setup.run`). That contradicts "a rerun on dev starts nothing and spends nothing", and it can raise `RepairRefused` on dev.
8. Digests cover key columns only, and the mutation check has three mutations. A changed value in a non-key column passes.
9. Drift detection by direct-engine `plan` is unverified, so "put back by rerunning" is uncertain for the grant mutation. Run it once and record it.
10. Line 7 accepts a stopped App. Free Edition stops Apps 24 h after start or update (read), so line 7 passes on a dead App.
11. Stale facts: `ui` is at e430a4d, not 1c0499d (S2 says rewritten from 1c0499d).
12. The Engineer's validate runs left workspace folders `scratch` and `scratch-t9_`. The unprefixed `scratch` folder is outside destroy's residue listing.
13. `--catalog` is not validated and lands in SQL. Validate it like the prefix.
14. The `accept` target was not exercised by the validate and plan evidence (dev, prod, scratch were).

## R1 mapping table

M1 closes (phase 4 done list from the pipeline source). M2 closes for the agent and the App by reference; the dev App case is candidate A. M3, M4, M5, M7, M9 close as stated. M6 closes: `fullmatch` on `t[0-9]{1,3}_`, scratch-only destroy, `schema_prefix` without default (scratch with no `--var` refused; measured in `validate.log`). M8 closes in shape, but see B, should-fix 1 and 8. S1 is partly open (should-fix 6). S2 is stale (11). S3 to S8 close.

## Where the plan holds

- `fullmatch` on the prefix, and destroy only on `scratch`.
- The provider service is schema-scoped, so `--destroy` takes it with the prefix.
- `checked` phases use structural `done` plus `--refresh`; the `Unknown` result stops rather than acts.
- The per-view grants moving to `setup`: the order is correct.
- The backfill loop's exit codes (0, 1, 65, 75) match the README.

## Not checked

Train determinism end to end (not run; I did not train). Whether a UC model version works on Free Edition (not run). `bundle plan` on `accept`. The second opinion.
