# weather-signal/ui build review, round 4

Change: branch `ui`, bce323e..818c007 (ce1d8d2, 818c007). Reviewer: developer-reviewer. Scratch clone of `~/Developer/databricks/weather-signal` at 818c007 (fresh `uv sync`), and a base clone at bce323e with 818c007's `tests/` copied in, both under one new directory in the session scratchpad (deleted at the end). `.worktrees/ui` not touched. No workspace call, no job, no deploy, no Genie, no commit. "Measured" means I ran it on darwin; "read" means from source.

Result: no must-fix reproduced. 4 should-fix. No skeptic has run on this round.

## Gate and control

Clean install: ruff pass; mypy 47 files clean; `pytest -q tests/unit tests/contract tests/spark tests/app tests/ui` 506 passed, 56 s (measured). Not run: `tests/integration` and anything that touches the workspace.

## r3 items against bce323e

bce323e's `src`, `app` and hook with 818c007's `tests/`: 24 tests fail in `tests/unit/mcp/test_sql_gate.py` and `tests/unit/ui/test_export.py`, 126 pass (measured).

| r3 item | Closes | Evidence |
|---|---|---|
| M1 marker deletes any file | Yes | `test_a_forged_marker_is_refused_and_removes_nothing` (3 entries: `../`, absolute, `static/../..`) and `test_a_former_file_is_left_alone_not_removed` fail on base. The export now unlinks nothing (read: no `unlink` in `export.py`). |
| M1 symlink redirects writes | Yes for symlinks | `test_a_symlink_on_a_written_path_is_refused` x4 (`index.html`, `static`, `static/vendor`, `snapshot.js`) fail on base. Hard links and a swap after the check are not covered: S1 below. |
| S1 CTE scope | Yes | 3 cases fail on base (self-reference, sibling subquery, forward reference); the two allowed shapes pass on both. |
| S2 catalog, schema, names | Yes for tables | 5 cases plus `test_the_configured_place_is_exact` and `test_the_allowed_names_are_the_views_and_the_mcp_functions` fail on base. The latter ties the name sets to `views.VIEWS` and to the `fn_ui_*` calls in `mcp_server.py`. Function qualifiers: S2 below. |
| S3 corrupt marker, `--out` a file | Yes | 4 tests fail on base. |
| S4 prod validate line | Yes in `plan.md:662` and README. Two older table rows still say the App validates on `prod` (S4 below). | read |
| S7 snapshot age | Yes | `test_a_snapshot_older_than_the_bound_is_refused_unless_asked` fails on base. Measured: 74 min exported, 76 min refused with `not exported:`, `+05:00` offset read correctly, int `built_at` refused. |

## Must-fix

None reproduced.

## Should-fix

### S1. The export still writes through an existing inode: a hard link, and a symlink swapped in after the check

Both end in the r3 M1 act, an overwrite of a file outside the folder with exit 0. Neither needs more than r3 M1's plant, but each is narrower: a hard link needs the planter to be able to link the victim file (not measured across users; a received archive cannot carry one to a path outside itself), and the swap needs a concurrent writer in the folder.

```
R=<scratch>; cd $R/wt; X(){ uv run --no-sync weather-signal ui-export --from $R/snaps/fresh.json "$@"; }
mkdir $R/hv; echo ORIG > $R/hv/target.txt
X --out $R/h; rm $R/h/index.html; ln $R/hv/target.txt $R/h/index.html
X --out $R/h; echo $?; head -c 15 $R/hv/target.txt        # 0, then "<!doctype html>": target.txt overwritten
```
(measured; the same with `static/app.js`: target.txt then starts `// The pages, for`.) `_no_links` calls `is_symlink`, which a hard link passes.

Swap: `_no_links` runs, then the files are written, with nothing holding the result. Injecting the swap between the two (`export._no_links` wrapped to `rmtree(out/'static')` and `symlink` to a victim folder after it returns) overwrote `victim/app.js` (measured). A real swapper thread toggling `out/static` every 0.2 ms against 3000 exports did not hit the window (measured, not reproduced as a race).
Fix: write each file to a temp name in its own directory and `os.replace` it (replaces the name, never the inode or a link's target), or open with `O_NOFOLLOW` and refuse `st_nlink > 1`. A test with a hard link at `index.html` and one that wraps `_no_links` as above.

### S2. A function qualifier is not checked

`_node` checks catalog and schema for `Table` nodes only; an `Anonymous` function passes on its bare name. These return `None` (measured): `SELECT other.gold.fn_ui_calls(1)`, `SELECT bronze.fn_ui_calls()`, `SELECT * FROM v_ui_calls WHERE x = evil.fn_ui_outlook(1)`. The table-function form `FROM other.gold.fn_ui_calls()` is denied, so the exact-names claim holds for tables and not for scalar calls. Reach: a function named `fn_ui_*` in another schema the reader can execute; the grants stay the boundary. Fix: for `Dot`-qualified calls apply the same catalog and schema check; add the three statements as deny cases.

### S3. The overlap guard compares paths by case, and macOS is case-insensitive

`--out <checkout>/APP --force` writes `app/index.html`, `app/snapshot.js` and `app/.weather-signal-export` into the page source; `--out <checkout>/APP/static --force` creates `app/static/static/`, `snapshot.js` and the marker (measured, `git status` shows them, `/private/tmp` is case-insensitive here). Without `--force` the non-empty folder is refused. Nothing is lost: the page files are rewritten with their own bytes. `_guard` compares `resolve()` results, which do not normalise case. Fix: compare with `os.path.samefile` up the parent chain of `out`. Test: a case-swapped spelling of `app` on a case-insensitive tmp, skipped elsewhere.

### S4. A marker from an earlier export is refused when the checkout later drops a static file, and `--force` does not help

The new rule refuses any listed file the current export does not write. Measured: export, delete `app/static/vendor/uPlot.LICENSE` from the checkout, export again into the same folder: `not exported: .../.weather-signal-export lists files this export does not write: ['static/vendor/uPlot.LICENSE']`, exit 1; with `--force` the same. The only way out is to delete the marker by hand, and the message does not say so. Any rename or removal under `app/static` (a vendor version bump) triggers it for every folder exported before. Fix: print the way out in the message (delete the marker, or the folder), or accept a listed file that is a plain relative path under `out` and leave it alone; the refusal of `..`, absolute and non-string entries is what r3 M1 needed.

Stale text: `plan.md:191` and `:215` still say the App bundle validates on `prod`; `:662` and the README say only `dev`. Not a code defect.

Minor: a snapshot whose `built_at` has no offset passes the sha check (the digest is not a MAC) and gives `TypeError` from `_age` as a traceback, not `not exported:` (measured, exit 1). The CLI catches `ExportError`, `OSError` and `ValueError`. A `built_at` in the future is exported; the App refuses it past a 5 min skew.

## Tried and held

Export, marker encodings (measured, 13 markers): UTF-8 BOM, UTF-16, empty file, `null`, `{"a":1}`, a NUL byte, `["index.html\u0000"]`, `INDEX.HTML`, `./index.html`, `static//app.js`, and a marker listing itself all refused with `not exported:`; `[]`, duplicates and the exact own list accepted. Marker as a symlink and `out` as a symlink refused (tests; read). `--out` a file, `--from` not an object: `not exported:`.
Case-insensitive paths other than the guard: a symlink spelled `Static` is detected, since `is_symlink` asks the filesystem.

`sql_gate`, 108 statements through `verdict` (measured): CTE self-reference, forward reference, sibling and nested scope, a CTE defined in one set-operation branch and used in another, `WITH RECURSIVE`, shadowing a view name, case and backtick spellings, `WITH` after `UNION`, all denied or allowed correctly. Names: `` `workspace.gold`.v_ui_calls ``, a dotted or padded or NBSP name, four-part names, a fullwidth catalog, the Turkish dotless i, `V_UI_CALLS` and `` `V_UI_CALLS` `` (allowed, as the lower-casing intends). Comments inside and after names do not change the parse. `IDENTIFIER(...)` in any form, `TABLE(...)`, `TABLE x`, `read_files`, `range`, `STREAM()`, `delta.\`/Volumes/..\``, `VALUES` aside, denied. Set operations with a bad branch (`UNION`, `INTERSECT`, `EXCEPT`, parenthesised), `LEFT SEMI`, `NATURAL`, `USING`, `EXISTS`, scalar and `array(SELECT ...)` subqueries, `LATERAL (SELECT ...)`, and a `BROADCAST(obs)` hint all denied. `LATERAL VIEW explode(...)`, `explode`, `inline`, `LATERAL fn_ui_calls()` and `FROM v_ui_calls |> SELECT *` allowed; none reads a table. `SELECT * FROM :t`, `?` and `${t}` return `None`; Databricks accepts a parameter only inside `IDENTIFIER()`, which is denied, so these fail at the server (read, not run).

Prod path: App bundle `-t prod` was not run (dev readable only).

## Review checks applied

UPSTREAM-PRACTICE.md: none exists for this target. Brief checks: TOCTOU (S1), hard links (S1), case-insensitive paths (S3), marker encodings (held, S4 from the marker rule), quoting, backticks, comments, `IDENTIFIER()`, `TABLE()`, set operations, `LATERAL VIEW` (held; S2 for function qualifiers).
