# ui-data-fixes-r3 break review, round 1 (head 9348e46 vs main 6083385)

Verdict: 0 must-fix, 4 should-fix. Head 9348e46 (one commit, merge-base is main 6083385). Scratch copy `scratchpad/review-ud3`; nothing under .worktrees/ touched.

## Measured
- Suite on the scratch copy: 1102 passed, 3 failed (770s). The 3 failures are `tests/ui/test_export_renders.py` headless-Chrome CalledProcessError. Rerun alone, a different 3 failed on the branch, 7 failed in another rerun, and 2 failed on main source (the chrome crash set varies run to run). Environmental flake on this box, not caused by the branch; the fill-strip test in that file passed in the full run.
- Fails on base: the branch's six changed test files on main 6083385 source: 9 failed, 51 passed. The 9 are the new r3 tests (measure count, two caption tests, five sources tests, the Spark fill-shape test). The rewritten `test_agent_inputs_...` passes on base, as in r2 (it pins existing behaviour; r2 mutation showed it defends strict JSON).
- View SQL: `_sources(Names('workspace','dev_'))` run read-only on warehouse 5614ef5d495acf76 (profile weather-signal): SUCCEEDED, 18 rows, fill_shape row n=1 n_bad=1; check n_bad 5, summary n_bad 0, update COMPLETED. The new CTEs read `forecast_fill_quarantine`, a table of the same pipeline as `forecast_hourly` which the view already reads, so bootstrap order is unchanged. `fn_ui_sources` RETURNS TABLE still matches the seven columns. Setup statements run in the Spark test world.
- Caption (node, app.js evaluated): null forecast slice with 3 trades says "3 used a forecast ... too few days to measure"; no `trades_by_input` says "Input kinds were not measured for this run." No producer emits NO_INPUT trades (held), so observed+forecast equals the whole count.
- Consumers: `snapshot.py` passes rows through `strip`, which drops fill_shape; dashboard dataset filters it; `contract` tests pass. The agent MCP `sources()` and Genie read the view raw and see the row.

## Should-fix
1. `fn_ui_sources` and the Genie space return the `fill_shape` row raw (name `forecast_fill_quarantine`, `n` = metro-lead cells, `n_bad` = metros) with no instruction; a sum of `n` over the view or function counts cells as rows checked. Filter it in the function, or add a Genie instruction and a COMMENT.
2. `inputs()` in app.js builds counts from `tb[k]` and throws if `trades_by_input` is `{}` or lacks a key (node: `trades_by_input: {}` throws "Cannot read properties of undefined"). No producer writes that shape; guard with `tb && "forecast" in tb`.
3. The shape row spans the whole quarantine history: one old multi-cell file keeps the check red for good while the label reads as a current state ("worst file: ..."). Say it is the worst file ever, or bound it to the latest update. Also, one metro filled at one lead in many separate files still reads as weather (the design's stated limit).
4. `fails-on-main.log` was taken on 680ef7e, not the current main; it matches this run (9 failed) but the log should name the base it ran on after the rebase. `plan-scratch.json` still embeds the old dashboard query (a captured fixture; not asserted).
