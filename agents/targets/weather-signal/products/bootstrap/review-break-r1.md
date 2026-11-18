---
slug: bootstrap
task: break_change, round 1 (lane 3)
read against: 4b7bed9 (branch bootstrap) vs ui e3cbd47
reviewer: developer-reviewer; scratch worktree detached at 4b7bed9, removed
---

# break_change r1, bootstrap

Bar: the owner's POC bar. Citations are `path:line@4b7bed9`.

## Must-fix

### M1. Preflight stops with exit 1 on a workspace with no dev state, so the first bootstrap after the Lead's destroy cannot start

`src/weather_signal/bootstrap/preflight.py:96@4b7bed9` calls `not_found(r)` on `workspace export` of the dev
`state/metadata.json`. `src/weather_signal/bootstrap/cli.py:64-66@4b7bed9` matches "does not exist",
"not found" or "404". The real CLI says "doesn't exist", so a missing file is not recognised and
`_old_state` raises `Unknown` ("workspace export ... : exit 1"). Every `--target dev` run (bootstrap,
`--write-baseline`, `--compare`, `--only preflight`) stops at preflight once the old set is gone,
which is the state the spec requires. The unit fake hides it: `tests/unit/bootstrap/conftest.py:97@4b7bed9`
invents the text "404 not found". Scratch is unaffected (`_schemas` returns before `_old_state`).

Measured, read-only, databricks CLI v1.26.0, profile weather-signal:

```
cd <worktree at 4b7bed9> && PYTHONPATH=src python3 -I - <<'P'
import sys; sys.path.insert(0,'src')
from weather_signal.bootstrap.cli import subprocess_runner, not_found
r=subprocess_runner()(["databricks","workspace","export","/Workspace/Users/<me>/.bundle/weather-signal/zz9/state/metadata.json","--profile","weather-signal"])
print(r.rc, repr(r.err), "not_found=", not_found(r))
P
1 "Error: Path (/Workspace/Users/<me>/.bundle/weather-signal/zz9/state/metadata.json) doesn't exist.\n" not_found= False
```

Fix: match "doesn't exist" too (or key on the CLI's error class), and make the fake return the real text.
The same text is what a destroyed dev root returns, so M1 is hit by the exact sequence the owner ruled.

### M2. The seed drops archive files and never says how many

`src/weather_signal/bootstrap/seed.py:79-92@4b7bed9` (`kept`) silently omits every Yahoo or Alpha Vantage
envelope whose ticker is not in `config.TICKERS`; `src/weather_signal/bootstrap/phases.py:128@4b7bed9`
prints "uploaded N of len(ctx.seed)", where `ctx.seed` is already the filtered list, so "N of M" reads as
complete. An operator seeding a data folder with other tickers gets a raw volume that looks full and is
not. Fix: print `seed: kept K of T manifest files; skipped S price envelopes for tickers outside CDW,SPY,XLK`
(list the skipped tickers). Read from source; the archive folder is empty today, so no run was possible
(see Not measured).

## Should-fix

- S1. An unseeded run (no `--seed-from`) goes to `backfill --send` and the Yahoo history loop with no
  confirmation (`phases.py:218-219@4b7bed9`), spending Open-Meteo and Yahoo quota. When
  `~/Developer/tempstock/data/manifest.json` exists and the raw volume is empty, refuse and name
  `--seed-from`, or require `--no-seed`.
- S2. A seeded run leaves the `ledger` volume empty, so the next unseeded `backfill` or the quota ledger
  starts blind. Say so in the seed line, or document it in the spec.
- S3. `list_volume_sdk` (`seed.py:132@4b7bed9`) and `refresh_done`'s `ctx.sql` (`phases.py:200@4b7bed9`) let
  SDK and Spark errors out as tracebacks, not `Unknown`; no write follows, but the line "a probe that
  cannot answer stops with exit 1" is only kept by accident.
- S4. The genie space declares tables `v_ui_*` (`resources/ui.yml:41-42@4b7bed9`) that do not exist at a
  fresh land's first `bundle deploy` (phase 3 runs before pipeline and setup). Whether the Genie API
  accepts a space over absent tables was not measured (deploy is out of bounds). One scratch
  deploy on the lane 2 landing will show it; if it refuses, phase 3 cannot pass on a fresh workspace.
- S5. The train job's experiment `/Shared/weather-signal-<prefix>train` (`train.py:169@4b7bed9`) is not a
  bundle resource, so `--destroy` leaves it and the residue check (`destroy.py:20-42@4b7bed9`) does not list it.
  Cosmetic at POC.
- S6. In this commit `RAW_SCHEMA` is `bronze` and the old set also has `dev_bronze`, so the
  "ops without raw" refusal (`preflight.py:79@4b7bed9`) cannot fire; the only dev guard is the
  `metadata.json` commit match. That match works on the real file (measured: it holds
  `9f88ad902075...`), but a dev state last deployed from another commit passes silently. Widen the
  guard to "any dev state exists" (`metadata.json` or `resources.json` present) for dev.

## Review checks and what ran

POC bar, point by point:

- Writes outside the target prefix: none found. `bundle validate -t scratch` with `schema_prefix=t9_`
  (measured) names every resource with the prefix: app `t9-weather-signal-ui`, jobs, pipeline,
  dashboard `t9_weather-signal`, schemas `t9_*`, secret scope `weather-signal-t9_`, root path
  `.../weather-signal/scratch-t9_`. The genie title takes the prefix. Destroy is refused for any
  target but scratch with `t[0-9]{1,3}_` fullmatch, before any call (`destroy.py:10-17@4b7bed9`).
  Dev raw schema and its `raw` and `ledger` volumes carry `prevent_destroy` (`databricks.yml`, dev target).
  `scope.py` has no path that yields an empty prefix; the global `--schema-prefix` default of "" is
  always overridden by `_weather_signal` (`command.py:137@4b7bed9`).
- Key or secret in argv or logs: none. The key goes over stdin (`phases.py:108-113@4b7bed9`) and the
  failure text omits it; `Result.tail` prints only the CLI's own output.
- Quota: a seeded run makes no vendor call (read from source: phases 6 and 7 are skipped when
  `seed_from` is set; `_seeded` returns DONE). The unseeded path is S1.
- Real-workspace shape, measured read-only against the CLI: `warehouses list`, `service-principals list`
  (`applicationId`, `displayName`), `current-user me` (`userName`), `schemas list`, `apps list`,
  `jobs list` (`settings.name`), `pipelines list-pipelines` all return the fields the code reads.
  `bundle plan -t scratch ... -o json` returns `plan_version 2` and `plan.<key>.action` ("create" on a
  never-deployed prefix); the "skip" no-change value comes from the recorded r4 fixtures, not
  re-measured. `workspace export` of the dev `metadata.json` returns the JSON with `git.commit`.
  Missing-path text for `catalogs get`, `apps get` and `secrets list-secrets` matches `not_found`;
  `workspace export` does not (M1).
- Old-set destroy from `old-dev-destroy-base`: that tag equals `ui` (e3cbd47). From a worktree at the
  tag, `databricks bundle summary -t dev` (read-only) finds no `terraform.tfstate`, reads
  `state/resources.json` (direct state, serial 13) and lists the old dev resources, so the tag's CLI
  run sees the state without `engine: direct` in its yml. `DATABRICKS_BUNDLE_ENGINE` is unset here.
  Nothing in the branch writes to the dev root or state: preflight refuses before phase 3 on the old
  commit, and `plan` (phase 3) is read-only. The old App lives in a separate bundle root
  (`.bundle/weather-signal-ui-app`); that destroy also needs the tag's `app/databricks.yml`, which the
  branch deletes, so run both from the tag. The branch's dev bundle shares the old dev root path, so
  a `bundle deploy -t dev` from the branch before the destroy would write into it; M1 aside, preflight
  prevents that for bootstrap, not for a hand-typed `bundle deploy`.
- Tests: `uv run pytest tests/unit/bootstrap tests/unit/test_train.py tests/unit/test_bundle_schema.py tests/unit/ui`
  gave 245 passed on the clean checkout (measured). Not run here: the fails-on-base removal and the
  engineer's control, which the Lead reran (`lead-rerun.txt`).

## Not measured

- Seed against `~/Developer/tempstock/data`: the folder is empty (no `manifest.json`, no `raw/`), so
  `seed.load` would exit 2; the seed path, B4 and the upload were read, not run.
- No deploy, so: Genie over absent views (S4), App deployment states, `bundle run train`, the MLflow
  UC registration, `plan` returning "skip" after a real deploy.
- A skeptic has not yet reproduced M1 or M2 (M1 is a single command above).
