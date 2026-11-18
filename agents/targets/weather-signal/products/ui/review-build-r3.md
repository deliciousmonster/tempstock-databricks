# weather-signal/ui build review, round 3

Change: branch `ui`, b0a0cdd..bce323e (r2 fixes). Reviewer: developer-reviewer, scratch clone `<scratchpad>/r3/wt` at bce323e (fresh `uv sync`), base clone `<scratchpad>/r3/base` at b0a0cdd. `.worktrees/ui` not touched. Dev: `bundle validate` and nothing else on the workspace; no deploy, no Genie conversation, no warehouse call, no commits. "Measured" means I ran it; "read" means from source.
Result: 1 must-fix, 5 should-fix. Not-reproduced: none (no skeptic has run on this round). One slip of mine: I removed a leftover `scratchpad/r3` folder from an earlier session before cloning into the same name.

## Gate and control

Clean install: ruff pass; mypy 47 files clean; `pytest -q tests/unit tests/contract tests/spark tests/app tests/ui` 482 passed, 46 s (measured). The hook command from the README, run four ways: deny is JSON with exit 0; `uv` missing prints `sql_gate did not run` and exits 2; a garbage event denies; a plain `v_ui_*` read passes (measured).

## r2 items against b0a0cdd

bce323e's `tests/` over b0a0cdd's `src`, `app` and hook: 28 fail, 421 pass (measured).

| r2 item | Closes | Evidence |
|---|---|---|
| M1 export deletes the folder | Partly: see M1 below. Refusal, `--force`, overlap and CLI exit are tested and fail on base (4 export tests). | The old-files test `test_a_second_export_removes_only_files_it_wrote_before` passes on base (3 export tests pass there: it, the write test, the tamper test). It characterises behaviour base already had; the marker-driven removal is what it leaves untested. |
| S2 hang | Yes. Daemon thread. | `test_a_hung_download_ends_the_process_within_its_bound` fails on base (subprocess, real exit). Error from the thread is caught and named. |
| S1 prod grants | Yes as a text test, and the prod App target is gone. | `test_every_app_target_has_its_app_in_the_main_bundles_grants` fails on base. |
| S3 contract | Yes. Eight fields match `app.js` `sourcesStrip` reads (kind, name, state, label, at, layer, n, n_bad); `sources.py` now emits `n` and `n_bad` on the not-landed row. | Two contract tests fail on base. |
| S4 sql_gate | Mostly: see S1, S2 below. | 11 new cases fail on base, including `http_request`, `reflect`, `java_method`, `read_files`, `ai_query`, `TRANSFORM`, `INTO`. |
| S5 MCP date, hours | Yes. | 8 cases fail on base. Measured here: full-width and Arabic-Indic digits, `2026-13-45`, `2026-02-29`, `0000-01-01`, trailing newline, bytes, int, `None`, ISO week form all `ValueError` before any query; `True`, `False`, `1.0`, `"5"` rejected for `hours`; 6 queries recorded over 24 calls, all `fn_ui_*(:param)`. |
| S6 `--profile` | Yes. `--identity` removed; `--catalog` and `--schema-prefix` must be lower-case identifiers (rejected: `x;drop`, `Main`, `dev-`, `a b`, empty catalog). | `test_the_profile_selects_the_credentials...` fails on base. |
| S7 browser re-verification, snapshot age | Not addressed; was should-fix. | unchanged |

## Must-fix

### M1. The export marker is trusted: a forged or edited `.weather-signal-export` deletes any file the user can delete, and symlinks inside a marked folder redirect the writes

`export.write` unlinks every path in the previous marker that the new export does not write, as `out / rel` with `rel` unvalidated (`export.py:_guard` returns the list, `write` unlinks). `..` and absolute paths escape `out`. Separately, `write_bytes` follows a symlink at `index.html` or inside `static/`.

```
R=<scratchpad>/r3; cd $R/wt
mkdir -p $R/t/f1 $R/t/victim; echo SECRET > $R/t/victim/important.txt
echo '["../victim/important.txt"]' > $R/t/f1/.weather-signal-export
uv run --no-sync weather-signal ui-export --from $R/snap.json --out $R/t/f1   # exit 0
ls $R/t/victim                                  # empty: important.txt is gone
echo "[\"$R/t/abs.txt\"]" > $R/t/f2/.weather-signal-export    # an absolute path is deleted the same way
```
(measured; `snap.json` is `tests/ui/export_fixture.document()` dumped). Symlink leg, in a folder the export made: `ln -s $R/t/victim4/target.txt ok/index.html`, re-export, `target.txt` now starts `<!doctype html>`; `ln -s $R/t/victim4 ok/static/vendor` and the uPlot files appear in `victim4` (measured). Reaching it needs a marker or symlink planted in a folder the operator later exports into, such as an export folder received from someone else; that is why it is not a larger finding, and why the guard's own trust is the bug: r2 M1 was bound on a deletion driven by unvalidated input. The `--force` and overlap legs held: `--out app --force`, `app/static --force`, a symlink to `app`, `app/../app` and the repo root are all refused (measured).
Fix check: each marker entry must be a string, relative, resolve under `out.resolve()`, and not be a symlink; the write refuses a destination whose parent chain or target is a symlink; a test with `["../victim"]` and an absolute entry that keeps the victim, and one with a symlinked `static`.

## Should-fix

S1. `sql_gate` accepts a CTE self-reference as a license to read any unqualified table: `WITH obs AS (SELECT * FROM obs) SELECT * FROM obs` and `SELECT * FROM (WITH t AS (SELECT 1) SELECT * FROM t) x, t` both return `None` (measured). The CTE name is collected tree-wide and checked without scope, so the inner `obs` is a real table in the session's default schema. Reach is the default schema only, since any qualified name meets the gold check; the reader's grants stay the boundary. Fix: allow a CTE name only for a Table node inside the scope of the `WITH` that defines it, and not inside its own body.

S2. The schema check ignores the catalog. `other_cat.gold.v_ui_x`, `` `other`.`gold`.`v_ui_x` `` and `evil_gold.v_ui_x` are allowed (measured); the README says "in a gold schema", and `GOLD` is `(\w+_)?gold`. `v_ui_x_secret` passes the `v_ui_\w+` prefix. Fix: require `node.catalog` empty or equal to the configured catalog, and the exact `dev_gold` or `gold`.

S3. A corrupt marker prints a traceback, not `not exported:`. `{not` gives `JSONDecodeError`; `"abc"` or `[1,2]` gives `TypeError`; an `--out` that is a file gives `NotADirectoryError` (measured). The CLI catches only `ExportError`. The marker also lists a directory entry harmlessly (`is_file()` guards it).

S4. Removing the App's `prod` target leaves the plan's verification line stale: `(cd app && databricks bundle validate -t prod)` (plan.md, "Verification") now fails with `Error: prod: no such target. Available targets: dev` (measured). Main bundle on `prod` and `app` on `dev` validate OK (measured). The README path to add a prod App works in outline, but the removed block (`mode: production`, `root_path`, `permissions`) survives only in git history at b0a0cdd; keep it as a comment in `app/databricks.yml` or in the README. The `ui_app_prod` variable is described but not declared anywhere, which the README says to add.

S5. The new tests do not state the cases M1 breaks, and `test_a_second_export_removes_only_files_it_wrote_before` passes on base, so the unlink-from-marker path has no failing-on-base test. Add the forged-marker test from M1.

## Checked and held

MCP inputs (S5, S6 above): no injection path, five tools, no resources by the r2 measurement and no change to the tool list in the diff. `sql_gate` writes and side effects: `DROP`, `INSERT` under a CTE, `;` chains, `EXPLAIN`, `DESCRIBE`, `SHOW`, `TABLE x`, `FROM x SELECT`, pipe syntax, `IDENTIFIER()`, `TABLE()`, `read_files`, `range`, `http_request`, `reflect`, `ai_query`, `TRANSFORM`, `INTO`, `information_schema`, `system.access.*`, path tables (`delta.\`/Volumes/..\``), comments hiding names (`gold./*v_ui_*/obs`), quoted lookalikes, nested, lateral, scalar and `EXISTS` subqueries over `bronze.obs`, `UNION`, `JOIN` all denied (measured, 58 statements). Allowed, as intended: plain `v_ui_*` and `fn_ui_*` reads, `VALUES`, built-in scalar functions, `VERSION AS OF`, `TABLESAMPLE`. Prod path: nothing else in the repo names `-t prod` for the App; `tests/integration/test_bundle_validate.py` covers the main bundle only.

## Review checks applied

UPSTREAM-PRACTICE.md: none exists for this target. Brief checks answered above: marker (M1, S3), symlinks (M1), `..` (M1), `--force` reach (held), `sql_gate` bypasses (S1, S2), MCP inputs (held), prod path (S4).
