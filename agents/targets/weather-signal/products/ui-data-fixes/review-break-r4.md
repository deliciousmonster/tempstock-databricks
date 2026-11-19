# ui-data-fixes-r4 break review, round 1 (head 5fc2643 vs main 19c6391)

Verdict: 0 must-fix, 4 should-fix. One commit on main 19c6391. Scratch copy `scratchpad/review-ud4`; nothing under .worktrees/ touched. Main has since moved to 98df535; the base check below used it.

## Measured
- Suite (once, `-m "not integration and not live"`; integration needs Databricks Connect, a first `-x` attempt stopped at its ModuleNotFoundError): 1046 passed, 5 skipped, 40 deselected, 124 s. No load generator.
- Fails on base: the branch's four changed test files on main 98df535 source: 9 failed, 37 passed. The 9 include the lead's 7 plus two parametrized cases of the worst-file label. Claim holds (log says 7 on 930a308; count differs only by parametrization).
- View SQL: `views._sources(Names('workspace','dev_'))` run read-only via statement API on warehouse 5614ef5d495acf76, profile weather-signal: SUCCEEDED, 18 rows, fill_shape row n=1 n_bad=1 (one recent file, one cell, one metro). `fetched_at` exists on the dev quarantine table.
- Consumers: dashboard dataset filters `kind <> 'fill_shape'`; snapshot passes through `strip`, which drops it; MCP `sources` reads `fn_ui_sources()`, which now filters it (spark test). Genie and any raw `v_ui_sources` reader still see the row, covered only by the instruction. No in-repo consumer sums it.
- `inputs()` in node: `{}` and `{forecast:3}` give "not measured"; `{forecast:0,observed:4}` renders.
- Window: the view uses row `fetched_at`; `check_report` uses the summary's `max(fetched_at)` per path and lead. Same envelope, same value, so the two windows agree.

## Must-fix
None. No data-loss, destroy or quota path is touched.

## Should-fix
1. The Genie instruction does not reach the existing dev space. Bootstrap phase `genie` is `found(ctx)`-checked (`src/weather_signal/bootstrap/phases.py:251`) and `create` only runs when no space titled `dev_weather-signal` exists. `databricks genie list-spaces --profile weather-signal` shows that space, `update_time` 2026-11-19T06:00:42Z, before this branch. Genie on dev keeps reading the shape row with no instruction until the space is destroyed and recreated. A fresh create takes `serialized()` as before; the added string is valid JSON in the same text_instructions block (read, not created: no writes). Record that the dev space needs a recreate, or add an update step.
2. `inputs()` still throws on null counts: `trades_by_input: {forecast: null, observed: 5}` gives "Cannot read properties of null (reading 'toLocaleString')". Repro: node, evaluate `inputs` from app/static/app.js with that value. No producer writes nulls.
3. `docs/design.md:120-122` still says the strip is counted only when "every file quarantined one metro at one lead". The code now judges only files fetched in the last 7 days and says so in the label. The design.md r4 section is updated; the docs page is not.
4. Window limit, as the design states: a 3 or 4 metro fill in one file, fetched 8 or more days ago and below the 5-metro bar at each lead, reads as weather ("no file quarantined in the last 7 days"). At 5 or more metros per lead, `fill_one_metro` keeps it red. Covered by the new spark test (30-day file with 4 cells is outside the shape). Accepted design limit, noted so the label's "older runs under the 5-metro bar" stays the only claim for old files.
