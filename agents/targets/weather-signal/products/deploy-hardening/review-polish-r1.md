# polish a715214 vs main 105dbf9, review r1

Verdict: 0 must-fix, 3 should-fix. Scratch copy: scratchpad/review-polish (detached a715214), main at review-main.

## Measured
- Action tags exist (gh api, read-only): actions/checkout v7.0.1, actions/setup-java v6.2.0, astral-sh/setup-uv v10.3.3; uv release 0.13.5 exists.
- `uv sync --locked` without extras succeeds on the scratch copy (darwin). uv.lock names crewkit only under the `agent` extra (uv.lock:1484, :1521, marker extra == 'agent'), and pyproject lists it only in [project.optional-dependencies].agent, so the default groups (dev, spark, app, mcp) do not need the private repo. Locked sync does not fetch git sources it does not install.
- Same CI commands: ruff pass, mypy pass (95 files), pytest 1152 passed, 4 skipped in 148 s on darwin; the 4 skips are the agent importorskips. No test run on linux.
- No secret in ci.yml: permissions contents: read, DATABRICKS_CONFIG_FILE=/dev/null, no `secrets.` reference.
- Preset: `bundle validate -t dev/-t scratch/-t prod` differ from main only by `presets.pipelines_development: true` on dev and scratch (and path lines); prod unchanged. `bundle plan -t dev -p weather-signal` (read-only) gives identical action lists on main and polish; pipeline weather_signal is `skip` on both, so the deployed pipeline does not change. Validate JSON no longer shows pipeline `development` (the preset is applied at deploy), and the plan agrees.
- Nothing tracked that code needs: `git ls-files | grep archive/` leaves only agents/archive/README.md and path-moves.md (a different folder); no src or tests reference agents/evidence.
- known-issues.md against decisions.md lines 130-150: ui-data-fixes-r4, agent-hardening-r4, deploy-hardening S1-S3, proof-destroy S1/S2, proof-verify three items, 46d8cbe trailer (commit exists, trailer present) are all covered. design.md:120 7-day window is fixed in this diff.

## Should-fix
1. Linux runner not exercised. Selected tests include darwin-aware modules (tests/unit/agent/test_launchd_plist.py, tests/process/agent/test_launch_gate.py, bootstrap tests use /Users or launchctl strings); the only clean-env evidence is on darwin. Expected, not measured: they pass on ubuntu. Check the first GitHub run; pyspark needs Java 17, which setup-java provides.
2. `git rm --cached` merged into a checkout that holds those files deletes them from disk (git applies the deletion to tracked paths). Main's working tree holds 83 archive .gz files now; the last commit says "archive restore after merge", so the step exists, but confirm the files are back before the next `--ledger-from` or `--resume`. Any other clone loses its copy on pull.
3. known-issues.md omits proof-destroy/deploy-hardening items "S2/S3 need two faults" (decisions.md:146) and the "design.md" caveat is gone, fine; minor. README line 22 exceeds the 100-col wrapping (`runs the pipeline in development (...)`), cosmetic.

Not run: deploy, destroy, bootstrap, proof, launchctl. One test run, no load generator.
