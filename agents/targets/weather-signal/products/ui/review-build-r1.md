# weather-signal/ui build review, round 1

Change: branch `ui`, 62e481a..18371be. Reviewer: developer-reviewer, scratch clone only. Live dev read only (SELECT/DESCRIBE, GET requests, effective-permissions reads); no throwaways created, so none to delete. No deploys, no commits.
Result: 1 must-fix, 6 should-fix. "Measured" means I ran it; "read" means from source or evidence only.

## Must-fix

### M1. `tests/app` is skipped in the standard gate, so a green run proves nothing about the serve-time U1/U2 tests

`tests/app/conftest.py` sets `collect_ignore_glob = ["test_*.py"]` when fastapi/httpx are missing. The root env does not install them, and the README gives no command that does.

Reproduction (clean clone of 18371be):
```
uv sync
uv run pytest -q tests/app                                   # prints "no tests ran" (measured)
uv run pytest -q tests/unit tests/contract tests/spark tests/app   # 377 passed, App tests not among them (measured)
```
The 24 App tests pass only in a separate Python 3.11 env with `app/requirements.txt` + pytest + httpx (measured, 24 passed). Those tests carry the auth, 405, 503, tampered-snapshot and last-good-copy behaviour. A skip that reports success is the failure mode; either install the deps in the dev group and make the skip an error, or add the command to the gate and README.

Fix check: `uv run pytest -q tests/app` must collect and run 24 tests.

## Should-fix

S1. Live-read rows are untyped strings with another timestamp shape (measured, dev App). `GET /api/index?from=2013-07-01&to=2013-07-10` returns `"normal_c":"24.289..."` where the snapshot path returns numbers. `GET /api/calls/2014-04-02/evolution` returns `"horizon_days":"0"`, `"score":"0.0"`, `"reasons":"[\"stale_forecast\",\"stale_prices\"]"` and `"as_of":"2014-04-02T07:30:00.000Z"`. The API `AS_OF` regex and the JS route regex both reject `.000Z`, so a live evolution row cannot be drilled into. The plan promises pydantic validation; none exists. The shipped page does not call these live routes, hence should-fix. Fix: cast in `source.live()` and normalise timestamps.

S2. `/api/calls?horizon=3` returns 200, `source: snapshot`, `data: []` (measured). The snapshot keeps horizons 0 and 6 only; 1-5 and ranges before the 400-day window are silently empty. Restrict the parameter or fall back to live.

S3. Grants. Measured: the App SP's effective grants match U1 (USE_CATALOG, USE_SCHEMA `dev_gold`, READ_VOLUME `ui`, SELECT on six views; nothing on signal, recommendations, prices_daily). It also inherits the five CREATEs on `workspace.default` through `users` (known open owner item). Measured with `bundle validate -o json`: `dev` carries the App SP grants on schema `gold` and volume `ui`; `prod` carries none and sets `run_as`, so a prod main deploy would reset those grants (authoritative) and drop the App's access. The `ui_app_principal` default is the hard-coded dev SP id and is documented as "after app/ has deployed once", a chicken-and-egg on a fresh target. `test_app_grants` is not built, so "holds only what the plan names" is untested in-branch. Redeploy order: main bundle first drops nothing in dev (measured effective grants after the fix); app bundle first on a fresh target has no SP id to give main.

S4. Test rows in dev surface in the product (measured). Status shows `latest_agent_as_of: 2014-09-10T11:32:00Z` and `audit_problems: 4` from rows in `dev_gold.recommendations` ('it', 'stub', a null-metadata row); `v_ui_calls` has 45 rows, 1 with a non-:30 minute, 1 with null `signal_action`, 4 with an audit problem. Dashboard datasets `history_calls`, `firmed_changed`, `audit` count them. No fan-out (0 duplicate signal or recommendation keys). Dev data, not code; clear the rows or filter before the demo.

S5. Genie (read from `genie-ask-dev.json`, not re-asked: a conversation is a write). The sample "What did the agent call for each of the next seven days?" generated SQL on `v_ui_outlook` with `target_date > CURRENT_DATE`, which drops today (horizon 0) and answered "no agent calls". Right view, `shown_action` respected. Add a space instruction: the outlook is today plus six days, horizons 0-6.

S6. `snapshot.py::_fit` step 2 (null rationales older than 7 days) is dead code after step 1 removes evidence older than 7 days (read). `test_a_payload_over_4_mb_degrades_and_writes` exercises step 1 only. Remove it or test it.

## Checked, held

- Views (measured, dev): `v_ui_index` 9,574 rows, 3,369 with a close, 6,205 with an index value, 0 index days lacking an anomaly, 0 rows between 2008-01-01 and 2013-06-26 (the 2008-2013 gap is not invented). The r4 M1 fix holds; control mutation FULL OUTER JOIN to LEFT JOIN turns `test_index_keeps_price_only_and_index_only_days` red (evidence log). Null normals: dev `normals` has none, so only the spark test `test_index_anomaly_is_null_where_the_normal_is_null` covers that path.
- Integrity: Python and JS agree on the shared fixture and on r4 M2 cases (offset bound, year 0000). Differential fuzz of `state()` Python vs JS, 6,000 random rows (malformed timestamps, offsets, year 0000, mixed types): 82 differ, all one case, `open_incident` given as `[]` (Python verified, JS held, JS truthiness). The view emits a boolean, so unreachable today; harmless, note only. A live-fetched 2014 call reads `verified` while the snapshot is under 75 min; `integrity_at_read` is reported separately. `with_integrity` fails safe to `not_set_up` on empty status.
- App auth and routes (measured): no token gives 401 except `/healthz` 200; POST gives 405 with `allow: GET`; 422 on `horizon=9`, a 400+ day range, `limit=0`, 2026-02-30; `/docs` and `/openapi.json` 404; static traversal 404. Stale snapshot keeps the last good copy; none gives 503 "no snapshot has been read yet" with `/healthz` and `/` still 200; a tampered doc is refused (tests, passing under the 3.11 env). App permissions: `admins` and the owner CAN_MANAGE only.
- `app.js` `route()` calls `decodeURIComponent(location.hash)` outside a catch; a malformed `%` hash would throw (read, not run in a browser). Cosmetic.

## Gate, control, revert

- Clean install, scratch clone: ruff pass; mypy "no issues found in 44 source files"; pytest 377 passed (unit, contract, spark, app-skipped, see M1); 24 App tests pass under the 3.11 env.
- Revert: tests of 18371be run on the 62e481a source: 8 collection errors in unit/contract/spark (`No module named weather_signal.ui`, missing dashboard and fixtures) and 24 errors in tests/app. Every new layer fails without the change; nothing new passes on base.
- Mechanism check: the view tests read real data shapes (spark) and the control proves the join test bites; the integrity fixture drives both implementations; the `_fit` test covers one of two steps (S6). `tests/integration/ui` ran against dev per `test_ui_views_dev.log`; I did not rerun it.

## Review checks applied

UPSTREAM-PRACTICE.md: none exists for this target (searched `agents/targets/weather-signal/`), so no upstream check list applied. Checks from the brief, each answered above: views on the gap/null normals/test rows (held, S4); integrity at call time and in snapshot (held); App auth, routes, stale/missing snapshot (held, S1, S2); grants (S3); Genie views (S5).

## Out of scope

Static export, local MCP server, sql_gate, snapshot contract test, App bundle validate tests (known not built).
