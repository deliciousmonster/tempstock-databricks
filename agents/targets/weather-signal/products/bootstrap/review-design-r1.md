---
slug: bootstrap
target: weather-signal
task: design_review
round: 1
reviewed: plan.md (round 1), 2026-11-18
read_at: ui b709bf9 (clean), agent a30b69f, main cec6c55; read-only; nothing run on Databricks, nothing cloned
second_opinion: not run
---

# bootstrap design review, round 1

Every line below is "read from source" unless it says "measured". Nothing was run against the workspace, so each must-fix is a reading plus the command that shows it. A skeptic reproduces it from that command.

## Must-fix

**M1. Phase 3 can never be `Done`, so a fresh workspace exits 1 at the pipeline.**
Phase 3's done list includes `gold.signal`. That table is created by `setup` (phase 4), not by the pipeline. The second `done` after `run` therefore answers `NotDone`, and the driver rule ("a phase whose second `done` is not `Done` fails with exit 1") stops the run before `setup`.
```
grep -n 'fq("gold"' pipelines/weather_signal.py          # temp_index_daily, normals, forecast_index only
grep -n 'signal = n.table("gold", "signal")' src/weather_signal/setup_ddl.py   # line 59, TableSpec at 63
```
Fix: phase 3 done is the pipeline's own tables (`gold.forecast_index`, `silver.prices_daily`), and a unit test builds the phase's done list from the pipeline source's `fq(...)` names so it cannot name a setup table.

**M2. Phase 5's second bundle deploy wipes the agent principal's schema grant that phase 4 made.**
`setup.grants` issues `GRANT USE SCHEMA, SELECT, EXECUTE ON SCHEMA gold TO <agent>` (`setup.py:131`). The `gold` schema's grants are `${var.gold_grants}` (`resources/catalog.yml:19`) and the README (line 77, measured 2026-11-18) says a main deploy replaces whatever else is on a bundle-managed schema. The plan's overrides file carries "the principals known so far": runner and App. Phase 5 redeploys after `setup`, so the agent loses its read on gold. Phase 5's done checks only that the App principal is listed. Nothing in verify reads the agent's grants. Expected from the source and the README's measurement; not measured on this path.
```
grep -n 'grants: ${var.gold_grants}' resources/catalog.yml
grep -n 'ON SCHEMA {gold} TO {a}' src/weather_signal/setup.py
```
Fix: put the agent entry (`USE_SCHEMA, SELECT, EXECUTE`) in `gold_grants` in the overrides file, or run `setup` after the last deploy. Verify compares `SHOW GRANTS` on each prefixed schema, volume and model with dev's, principal by principal. Ask the Lead whether dev's agent already lost this grant (`SHOW GRANTS ON SCHEMA workspace.dev_gold`).

**M3. The plan's own control fails at preflight on this Mac.**
O3 is hard and requires mode 600. The owner's key file is mode 644 (measured: `stat -f '%Lp %N' ~/.config/alphavantage/API_KEY` prints `644`; its directory is 755). The dev rerun, the scratch iterations and the acceptance all exit 2 before phase 1 finishes, and the instruction printed ("umask 077; pbpaste > ...") would overwrite a working key by hand.
Fix: warn (soft) on a mode wider than 600 and print `chmod 600 <file>`, or the check is "readable and non-empty". A file the owner already has is not the owner's step to redo.

**M4. The dev control cannot pass except in a narrow window, and a rerun on dev spends and starts things.**
The control says every `done` answers `Done` and no create, put, start or drop happens. Three phases go stale on their own:
- Free Edition stops an App 24 hours after it is started, updated or redeployed ("Apps run for up to 24 hours after being started, updated, or redeployed ... automatically stopped", limitations page, fetched 2026-11-18). The plan does not carry this. Phase 5's done needs RUNNING, so any rerun after a day does `bundle run ui_app`, which is a start and may meet the daily limit.
- Phase 8's done needs the snapshot under 75 minutes old. Dev's schedules are paused (`databricks.yml` `trigger_pause_status: PAUSED`), so the snapshot is old at any rerun, and phase 8 runs `ingest` (an Alpha Vantage call from a 24 of 25 a day budget), `score`, `backtest` and `ui_snapshot` on dev.
- Phase 8's "rows for the latest `as_of`" is self-referential: the latest `as_of` is whatever the table holds, so a year-old row passes. The rule that skips `score` ("a row for the current hour") is a different test from `done`.
Fix: split the checks into structural (exists, shaped, granted: part of the control) and freshness (reported by verify, never a reason to run `ingest`). Done for phase 8 is "each product table has a row, the snapshot exists"; a freshness run is a flag (`--refresh`). Phase 5's done is "App exists, deployment SUCCEEDED, grants present"; RUNNING is a start step only when the App is `STOPPED` and the flag allows it. State the 24 h stop in O7 and in `install.md`.

**M5. The done/run contract contradicts itself in phases 2 and 4.**
Phase 2 says done is "summary lists the pipeline and four jobs ... A rerun redeploys". If done answers `Done`, `run` is skipped and nothing redeploys: a changed overrides file, a new grant list or new code never lands (the same stale-deploy trap that wipes the dashboard, README). Phase 4 is "always runs", which is no `done`, yet `test_phase_registry.py` asserts every phase has one and `test_unknown_stops` asserts no act on `Unknown`.
Fix: phase 2's done compares the rendered overrides content and the built wheel's hash against what the deploy recorded in the bundle's workspace state; `bundle deploy` is idempotent, so the alternative is to declare phases 2 and 4 "reconcile" phases (no `done`, run every time, safe by construction) and have the registry test say so by type. Pick one; the plan holds both.

**M6. `--destroy` has gaps by target, by default and by regex.**
It cannot reach `dev_` through the prefix check as written, and no listed test shows how it reaches anything else. Three ways it still can:
1. `^t[0-9]{1,3}_$` with `re.match` accepts `"t1_\n"` (measured: `python3 -c "import re;print(bool(re.match(r'^t[0-9]{1,3}_\$','t1_\n')))"` prints `True`; `re.fullmatch` gives `False`). The prefix then lands in f-string SQL (`config.Names.schema`) and in bundle `--var`.
2. The top-level `schema_prefix` default in `databricks.yml:11` is `""`. The `scratch` target takes the prefix only from `--var`. A destroy or deploy that loses the `--var` runs against the unprefixed (prod) names: schemas `bronze`..`ops`, jobs `weather-signal*`, scope `weather-signal-`. The plan's only defence is a check in Python before the call. The `scratch` target must not inherit the default (declare the variable with no default under `scratch`, so the CLI errors).
3. `--destroy` takes `--target`. The tests cover bad prefixes, not the pair `--target dev --destroy`, nor `--target dev --schema-prefix t1_`, nor `--catalog` pointing at another catalog. `variable-overrides.json` lives at `.databricks/bundle/<target>/` (variables page), so it is per target, not per prefix, and outranks target-level `variables`. A leftover file from iteration N feeds iteration N+1's deploy (a deleted App's principal in the grants) until phase 2 rewrites it; destroy removes it only after success.
Fix: one `Scope` object built once from (target, prefix, catalog) with `fullmatch`, constructed before any call and passed to every phase and to destroy; destroy accepts `target == scratch` only; the overrides file is written under a per-prefix name and passed with `--var-file`-equivalent flags, or the generated-target fallback is the default. `test_destroy_scope.py` adds every (target, prefix) pair, `"t1_\n"`, and asserts the scratch target errors without a `--var`.

**M7. Soft owner checks stop the run when the probe cannot answer.**
The failure table sends an `Unknown` result of every owner check to "exit 1 naming the check; never treated as no", soft ones included. O5's disabled status is "unverified" in the plan itself and O4's `claude auth status` format is "unverified across versions". The first scratch run on a second workspace hits an error where the plan expects a clean no, exits 1, and needs judgment to decide whether the preview is merely off. That is the case the goal excludes.
Fix: a soft check has two outcomes only: pass, or a warning that records the raw answer; its `Unknown` is a warning. Reserve `Unknown`-stops for hard checks and for probes that gate a create or a delete.

**M8. The acceptance can pass on a half-built project, and the final one has no baseline.**
- The comparison covers seven tables by count. It leaves out `gold.forecast_index` (read by `fn_forecast_index`), `gold.signal`, `recommendations`, `agent_runs`, `ops.*`, the views, the functions, the grants, the dashboard, the Genie space, the volume contents and the snapshot's shape. A copy with wrong grants (M2), a missing function, a stopped App or a bad snapshot compares green. Counts also pass for equal numbers of wrong rows.
- `--skip-app` runs are valid iterations and verify says "App RUNNING unless skipped", so a project with no App passes. On scratch the agent phase is a dry run, so the plist path is exercised only on dev.
- On the second workspace there is no `dev_` to compare with. The plan names no recorded baseline, so the final acceptance is "each table non-empty", which is weaker than the iteration it is meant to cap.
- Dev and the copy both run `AlwaysHold` (see the champion section), so `signal_backtest` equality says the loader is deterministic, not that a model is recreated.
- Second-workspace `--target dev` runs phase 9's `install --yes`, which writes the per-Mac `dev.weather-signal.agent` label and repoints this Mac's dev agent to the second profile. The plan forbids this for scratch for exactly that reason.
Fix: (a) a recorded baseline file in the repo (`tests/fixtures/dev-baseline.json`: per-table count and an order-independent digest at a fixed cutoff, the resource inventory by type and name with the prefix removed, `SHOW GRANTS` per principal, the champion alias set), written by `bootstrap baseline --from dev_`, compared by verify on any workspace; (b) a mutation check in the acceptance run: skip one phase (a grant, the App, a function) on a scratch copy and the compare must fail; (c) `--skip-app` makes verify exit 3 (incomplete), not 0; (d) on a workspace that is not this Mac's launchd target, phase 9 either installs under a label derived from the profile or refuses with exit 2.

**M9. Preflight and `install.md` can drift without a test failing.**
`test_install_doc.py` renders the registry and compares the doc to its own rendering. The "check" shown is a string field in the registry; the check that runs is a separate callable. Changing the callable (say the mode test or the claude check) turns nothing red. Also unguarded: the prose outside the markers (the exit-code table, the two venv commands, `--destroy`, "what bootstrap does not do"), any step added to the code but not to the registry, and the owner-step list against the hand steps the record names.
Fix: a step is data: `argv` (or a named probe with its argv template), the expected exit, the instruction. Preflight executes the argv; the doc renders the same field. Test: run preflight against a fake runner and assert the argv sequence equals the rendered one. Render the exit-code table and the flag list from the same constants the CLI uses (`argparse` introspection for flags). Add `test_hand_steps_covered`: each id in a small `HAND_STEPS` list (the table above in the plan, kept in the registry) must be code-owned or an `OWNER_STEPS` entry.

## Should-fix

1. **Held chunks and refused repairs need an owner rule.** Exit 65 ("never passed automatically"), `RepairRefused`, two principals of one name, several warehouses and a catalog other than `workspace` each end the run for a person to decide. That is judgment inside a mechanical recreation, by design of the plan. Ask the owner for a rule for 65 (for example one `--retry-held` after the next quota day, logged) and say in `install.md` which of these stops can occur on a fresh workspace; on a fresh workspace there is no guard row, no duplicate principal and no held chunk until the first call fails, so the list is short.
2. **Stale branch facts.** The plan reads `ui` at `0069e0d` with four uncommitted files. `ui` is `b709bf9`, clean, and already contains `foundation-r2` (head `16f4812`, `git merge-base --is-ancestor foundation-r2 ui` succeeds). Steps 1 and 3 of the merge order are moot; "ui lacks two commits" is false. Re-read before the Lead acts on the order. The `.worktrees/ui` clean-tree rule in preflight reads the Mac's checkout, so the hard check should compare against `git rev-parse HEAD` of the Connect venv's installed wheel as well.
3. **Pinned IDs the scan would find that the plan does not list.** `src/weather_signal/ui/mcp_server.py:151` (default warehouse), `tests/integration/ui/test_mcp_local.py:9` and `tests/integration/ui/test_dashboard_datasets.py:11`, and the profile default `weather-signal` at `cli.py:184` and `mcp_server.py:145`. The scan goes red on the three IDs the day it lands; list them in modules. The 16-hex pattern unanchored matches inside the 32-hex Genie ids in `resources/ui.yml`; use `\b` and state it.
4. **Teardown check sees schemas and Apps only.** If a first deploy fails after creating a job, or `.databricks/` is gone, `bundle destroy` has no state and the residual step lists schemas only. Jobs, pipelines, the dashboard, the Genie space, the scope and the workspace folder under `tN_` stay and nothing says so. The two closing commands in "Verification" check schemas and Apps. Add `jobs list`, `pipelines list`, `secrets list-scopes` and the workspace folder to the destroy listing, and to the verification commands, matching on the exact `tN_` or `tN-` name.
5. **The App retry bound.** 20 tries at 30 minutes is 10 hours, which may not cross the reset of a daily limit measured only once. Bound by the clock (retry until after 00:00 UTC plus 30 minutes), not by a count.
6. **Cut `--issue-secret` from this slug.** It is an owner-gated act the recreation never reaches, and it adds a secret path (keychain, `~/.databrickscfg`) that the unit layer cannot test on linux. The invariant holds without it; O8 already tells the owner to wait.
7. **The history file is a local record the plan says it does not read.** The history phase's exit 0 comes from `history.json` (`still_landed` re-checks the volume, `ingest/history.py:122`, good), but `load()` hands a new target the old `untargeted` state (`history.py:50`). Say in the plan that the phase's truth is the volume check, and test a scratch prefix with an `untargeted` entry present.
8. **`bundle summary -o json` field names** are read at build, which is fine; make the parse a function with a fixture and fail with `Unknown` on a missing key.

## Where the plan holds

- Failure semantics: the yes/no/unknown table covers every create and delete, and the spies-on-zero-calls test is the right shape.
- The destroy list stays inside `tN_`: the runner, agent, provider services, experiment, warehouse and ledger are named as untouchable. By name, `dev_`, prod and `dev-` cannot collide with `tN_` or `tN-`. The App principal goes with the App per the Apps auth page ("When you delete the app, Databricks deletes the service principal", fetched). The registered model, grants and volumes live in prefixed schemas, so `CASCADE` on the four exact names takes them; the Genie space and dashboard are in the bundle state. The remaining holes are M6 and should-fix 4.
- Free Edition claims, checked against the limitations page fetched 2026-11-18: "Up to 3 Databricks Apps per account", "One SQL warehouse, limited to a 2X-Small", "No access to the account console or account-level APIs", the three sign-in methods and the compute shutdown for the rest of the day are verbatim. The plan misses the 24 h App stop (M4). The page says nothing on service principals, OAuth secrets, MCP, the gateway, secrets or Genie, so those rest on the plan's own measurements. The "free daily limit" text is measured (`findings.md`), not in these docs. Variables page: complex variables in `variable-overrides.json` is verbatim; the plan omits that the file is per target and outranks target `variables` (M6), and `root_path` interpolation is still unconfirmed, as the plan says. `lookup:` errors on duplicate names, which matches the plan's two-principals row.

## The champion finding

The finding is right. In `ui` `b709bf9` and `agent` `a30b69f` the alias appears only in readers: `jobs.py:90` to `105` on `ui` (`get_model_version_by_alias(name, "champion")`), `jobs.py:84` to `94` on `agent`, the `catalog.yml:55` comment, the schema JSON and `tests/unit/test_champion.py`. No file calls `set_registered_model_alias`, `log_model`, `register_model` or `create_model_version`. The bundle creates `cdw_signal` as an empty registered model. `champion()` turns `RESOURCE_DOES_NOT_EXIST` into `AlwaysHold` (`jobs.py:29`, `101` to `103`), which is the path dev has run since it began, so Lead's measurement (no aliases on dev) is what the code predicts.

Consequences for the plan:
1. The "one gap the record cannot close" paragraph closes: no phase for the alias, and the `if it has one, a phase before this plan is built` branch is dead. Replace it with the fact and the command that proved it.
2. A recreated project and dev both score every hour `hold`. Equal backtests are then equal because both are constant. The acceptance should say so in its output (`champion: none, AlwaysHold`), and the baseline records the alias set so a future dev with a champion makes the compare red until a registration step exists.
3. The owner should decide whether "the project" includes a trained champion. That is a design, not a bootstrap phase: no training code exists in `src/` or `notebooks/` (`notebooks/02_thesis.py` is an analysis). If the answer is yes, the bootstrap slug waits on it; if no, the analysis note and the README say the signal is a placeholder.
4. `registered-models get ... --include-aliases` is no longer needed in the Lead's list.

## A smaller change

Phases 3 and 8 can merge into "run the pipeline and the jobs in dependency order" if the `score` job's own `refresh` task already runs the pipeline (`resources/jobs.yml:65`): the first `refresh` after `setup` builds `forecast_index`, so a separate phase 3 exists only to satisfy `setup`'s functions reading `forecast_index`. Keeping phase 3 is fine once M1 is fixed. Cutting `--issue-secret`, `--from` and the second `--only` use in the verification block reduces the surface without losing an invariant.
