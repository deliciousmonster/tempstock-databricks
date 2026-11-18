# weather-signal/ui build review, round 2

Change: branch `ui`, 18371be..b0a0cdd (3a97609 r1 fixes; b0a0cdd bundle tests, snapshot contract, `ui-export`, `weather-signal-mcp`, `sql_gate.py`). Reviewer: developer-reviewer, scratch clone `~/.../scratchpad/r2/wt` at b0a0cdd (fresh `uv sync`). Dev read only: `bundle validate -o json` and three GETs on the dev App with a profile token; no Genie conversation, no deploy, nothing created, nothing long on the warehouse, no commits. "Measured" means I ran it; "read" means from source or evidence only.
Result: 1 must-fix, 7 should-fix. Not-reproduced: none (no skeptic has run yet).

## Gate and control

Clean install: ruff pass; mypy 47 files clean; `pytest -q tests/unit tests/contract tests/spark tests/app tests/ui` 448 passed, 139 s, including the headless-Chrome export test (measured). `tests/app` collects 28 tests in the standard env (measured, `--co`).

## Must-fix

### M1. `ui-export --out <dir>` deletes the directory's own `static/` and overwrites its `index.html`; `--out app` deletes the page source

`export.write` runs `shutil.rmtree(out / "static")` on whatever the operator names, then `shutil.move(... out/"index.html")`. Nothing checks that `out` is empty or one the export made.

```
mkdir -p site/static; echo precious > site/static/mine.css; echo "<h1>mine</h1>" > site/index.html
cd wt && uv run --no-sync weather-signal ui-export --out ../site --from ../snap.json   # exit 0
ls ../site/static     # app.js integrity.js style.css vendor ; mine.css is gone; index.html replaced
```
(measured; `snap.json` is `tests/ui/export_fixture.document()` dumped). With `out` equal to the checkout's `app`, `out/static` is `APP_STATIC`: the source is removed first and `copytree` raises `FileNotFoundError`, leaving `app/static` gone (measured: `export.write(doc, Path('app'), static=Path('app/static'))` in a copy, then `ls app/static` says no such directory). The README example is `--out <dir>`, so a path typo reaches this. Fix check: export refuses a non-empty `out` that lacks the export's own marker file, and refuses an `out` that contains or equals `static`'s parent; a test with a pre-existing `static/mine.css` keeps it.

## r1 items

| Item | Closes | Evidence |
|---|---|---|
| M1 `tests/app` skipped | Yes. `httpx` and fastapi in default group `app`; the conftest has no skip; `tests/app` runs in `uv run pytest`. | 28 collected, passed (measured). Test `test_app_env` fails on 18371be (`'app' in ['dev','spark']`). It reads `pyproject.toml` and `conftest.py` as text; the mechanism check is the passing run itself. |
| S1 untyped live rows | Yes. | Fails on 18371be (measured). Live, dev App: `/api/calls/2014-04-02/evolution` gives `horizon_days: 0`, `score: 0.0`, `reasons: [...]`, `as_of` ending `:00Z`; `/api/index` gives `normal_c` as a number (measured, GET). The unit test feeds `typed()` a hand-written column list, so the `type_name` mapping in `Source.live` is covered by the live GET only. |
| S2 empty 200 for horizon 3 | Yes. | Fails on 18371be (measured). Live: `/api/calls?horizon=3` returns `source` live, one row, `integrity: awaiting` (measured). |
| S3 grants | Yes, as a text test. | `test_app_grants_bundle` fails on 18371be (measured). It reads the YAML; it does not resolve the bundle. Resolved with `bundle validate -o json`: dev gold schema carries runner and the App SP (`USE_SCHEMA`), dev `ui` volume carries runner and App (`READ_VOLUME`); prod carries the runner alone on every schema and volume, `run_as` the runner (measured). See S1 below. |
| S5 Genie today | Yes by text; behaviour not re-asked (a conversation is a write). | `test_the_next_seven_days_include_today` fails on 18371be (measured); the space now has the horizon 0-6 instruction and an example SQL. |
| S6 dead `_fit` step | Yes. | `test_degrading_has_one_step` fails on 18371be (measured). |
| S4 test rows in dev | Left by Lead ruling. | Not checked. |

Fails-on-base: with b0a0cdd's `tests/` over 18371be's `src` and `app`, 8 fail (the six above plus the two `test_calls_window` and `test_live_rows` cases), collection errors for `tests/unit/mcp`, `test_export.py` and `tests/ui` (no module); `test_snapshot_contract.py`, `test_app_bundle.py` and `test_bundle_schema.py` pass on base (measured). Those three are characterization tests of code that already existed, so the gate does not apply to them; see S3 for what the contract test lets through.

## Should-fix

S1. Nothing carries the App's grants to a prod target. The only per-target App entry is `targets.dev.variables`; `test_dev_adds_its_app_and_the_default_is_the_runner_alone` asserts prod has no variables. Grants on a bundle-managed schema or volume replace all others, so after the owner deploys a prod App, the next prod main deploy drops its `USE_SCHEMA` and `READ_VOLUME` and the App returns 503 until someone re-grants (read from the bundle and the plan's own "authoritative" note; not run, no prod deploy). Today a prod main deploy writes only the runner's grants plus what it already wrote (measured via `validate`). Add a `ui_app_prod` variable that is required when the prod App exists, or a test that fails when `app/databricks.yml` has a prod target and the main bundle lists no principal for it.

S2. `ui-export` hangs after it has failed. `download()` raises `ExportError` after the bound, but the executor thread is not a daemon and the interpreter joins it at exit. With a read that sleeps 25 s and `bound_s=2`: raised at 2.0 s, process exited at 25 s (measured, SDK stubbed). Real hang length is the SDK's own timeout. `cmd_ui_export` also does not catch `ExportError`, so a bad sha256 or a timeout prints a traceback (read: `cli.py` catches only `Busy`). README says "within 60 s".

S3. The snapshot contract is a hand-written subset of what the page reads, and its fixtures are empty where it matters. `snapshot_contract.SOURCES` is `{kind, name, state}`; `app.js` lines 74-77 read `at`, `layer`, `n`, `n_bad` and `label` on sources. `problems()` returns `[]` for a sources row lacking all of them (measured), and the contract test builds `v_ui_sources: []`, so no sources row is ever checked. Derive the sets from a list the page and `main.py` share, or add a test that greps `app.js` property reads against the contract.

S4. `sql_gate` leaves function side effects open, as its docstring says, and some are not reads: `SELECT http_request(...)`, `SELECT reflect('java.lang.Runtime','getRuntime')`, `SELECT * FROM read_files('s3://...')`, `SELECT ai_query(...)` and `SELECT TRANSFORM(a) USING '...' FROM t` all return `None` (allowed) (measured). `SELECT 1 INTO t` is allowed (Databricks rejects it; unreachable). `(SELECT 1)` is denied, a false positive. Add `exp.Into`, deny a function denylist (`http_request`, `reflect`, `java_method`, `read_files`, `ai_*`) and `Transform`. The writes asked about were all denied or unparsable: 66 cases measured, including CTE with INSERT, DELETE, MERGE and CREATE, `INSERT OVERWRITE DIRECTORY`, COPY INTO, CALL (any case), EXECUTE IMMEDIATE, BEGIN, SET, USE, RESTORE, VACUUM, fullwidth `ＤＲＯＰ`, Greek question mark as `;`, NBSP and BOM, NUL, nested comments, hint comments, CRLF, `\'` escapes, unterminated strings, 3,000-deep parentheses (RecursionError denied). The hook is not wired in (no `.claude/settings.json`), and its fail-closed behaviour holds only inside Python: a non-zero exit other than 2, such as `uv` missing, does not block in Claude Code (read, not run).

S5. MCP `calls` validates the date with `\d{4}-\d{2}-\d{2}`: `２０２６-１１-１９`, Arabic-Indic digits and `2026-13-45` pass (measured, recorder; no warehouse call). The value is bound as a `DATE` parameter, so there is no injection (measured: `2026-11-19') OR 1=1 --` rejected, and no SQL text carries a value), but a bad date costs a warehouse round trip and returns an opaque `statement FAILED`. Use `date.fromisoformat` on an ASCII string. `runs(hours)` called directly takes `1.5`; through the protocol pydantic rejects it and `True` becomes 1.

S6. MCP `--identity` is a label. The default `reader` exits with "owner-gated", so `weather-signal-mcp` with no flags fails; `--identity owner` only skips that exit and uses `--profile` (default `weather-signal`, the owner's). Nothing checks that the profile is the owner or later the reader, so the flag can say `reader` over owner credentials once the reader exists. Tools exposed: exactly five, no resources (measured via `list_tools`, `list_resources`); each is a fixed `SELECT * FROM <gold>.fn_ui_*` with bound parameters. `--catalog` and `--schema-prefix` are interpolated into SQL unvalidated (operator-set, not model-set). `fn_ui_runs` returns `detail`, free text from agent runs, to the model.

S7. The export does not re-verify in the browser and does not refuse an old snapshot. `snapshot.js` is sha256-checked at write only, so editing `shown_action` in the folder afterward still renders `verified` (read: `app.js` has no hash check). Stale data is handled by the rule: 10 variants rendered in headless Chrome against `integrity.state` all matched, covering held, not set up, flagged, awaiting, null post-verify, clock 4 min and 6 min behind, exactly 75 min and 75 min 1 s, and an unreadable `as_of` (measured). The repo's own test covers only `verified` and `stale`. `export.write` has no age bound and the mode line shows `built_at`, not its age.

## Review checks applied

UPSTREAM-PRACTICE.md: none exists for this target; no upstream check list applied. Brief checks, answered: MCP injection (held, S5), identity (S6), exposure (five tools, S6), sql_gate bypasses (held for writes, S4), export badge vs rule (held, S7), stale data baked in (held by the rule, S7), snapshot contract (S3), per-target grants (S1, prod writes only the runner's grants today).
