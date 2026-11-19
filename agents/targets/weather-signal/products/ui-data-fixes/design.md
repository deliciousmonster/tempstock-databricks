# ui-data-fixes: design

Branch `ui-data-fixes`, rebased onto `main`. Evidence: `agents/evidence/2026-11-19/ui-data-fixes/`.
Dev was read only, through the SQL statements API on warehouse 5614ef5d495acf76.

## 1. History: "No measured result is recorded for backtest run h0:threshold_wf:1"

Cause, read from the source: there was no writer and no reader. The caption was a constant since
`af538e4`, which dropped the hand-run CDW figures when WMT reused the run id. No table holds a
measured result, and the App never computed one.

Change: `app/ws_ui/measure.py` computes the result from the run's own rows, and `/api/backtest`
serves it as `measured` beside the rows (cached with them, 15 minutes). For each buy or sell it
compares the action with the move to the next session's close, and it adds always-buy and the
random baseline: the exact mean and variance of placing the run's buy and sell counts on distinct
random days, read through a normal band. `app.js` prints the figures only when `measured` names the
run being drawn. A reused run id can't attach another stock's figures, since the numbers come from
the rows on the page. That also closes wmt-switch lane2 r1 S2.

Alternatives: a table written by the `backtest` task would need DDL, a job task and grants in
`resources/` and `bootstrap/`, which are other lanes' files, and a seeded Monte Carlo would cost
seconds per App read. The normal band was measured against a 10,000-draw Monte Carlo on dev's
9,029 moves (`dev-measured.txt`): band 0.4826 to 0.5041 against 0.4827 to 0.5043, share at or above
0.0078 against 0.0084.

Measured on dev today: 6,976 trades, a hit rate of 0.5067 and 0.5024 for always buying, above the
random band. Round 2 (break r1 S1): 6,646 of those trades used the observed ERA5 anomaly in the
forecast's place and 330 used a forecast. The forecast trades hit 0.518 against 0.528 for always
buying. `summary` now carries `by_input`, and the caption gives both counts and the forecast result
on its own. It says the whole run measures mostly the observed anomaly, not forecast skill. A rate
inside the band reads "not distinguishable from random", not "no edge" (S2).

Failure semantics: a run with no buy or sell, or with rows missing `action` or `close`, gives
`measured: null`, and the page keeps the "No measured result" sentence. A failed live read stays a
503 as before.

## 2. Outlook "no normal" while a normal exists

Two causes. The writer: `score.row` wrote features with `allow_nan=True`. With any NaN feature (a
stale price), Spark's `get_json_object` reads the whole document as null, so every view and
`fn_agent_inputs` lost `forecast_anomaly_c`. Measured on dev at 06:30Z: the h0 features hold 2.97
and `NaN` for `stock_ret_1d`. The raw `get_json_object` gives null, and with NaN replaced it gives
2.97. The reader: `app.js` printed "no normal" for any null anomaly, including h6's
`horizon_unavailable`.

Change: `score.strict_json` writes NaN and infinity as null, the same rule the backtest writer
already applied (its `_strict` is removed, since it calls `score.row`). `app.js` derives the label
from `reasons`: "no normal" only for `no_normal`, a named cause for horizon, quarantine and stale
forecast, and "anomaly not recorded" otherwise. The dashboard's `anomaly_basis` follows the same
rule. `signals.signal` is append-only, so rows already written with NaN keep it; nothing rescores
them. Dev holds 12 such rows (06:30Z and 07:30Z, h0 to h5). A later `as_of` shadows each one, so
the Outlook reads the newer row. A target date whose last row was a NaN row would read "anomaly not
recorded". A teardown and reprovision starts with an empty table.

`fn_agent_inputs` changes with this too. On a stale-price hold the agent used to get null for every
JSON field. It now gets the forecast anomaly and `last_close`, both visible at `as_of`, and null for
the missing return. That is decided right: each value is point-in-time, the model's hold and its
reason sit in the same row, and a null shows the agent which input was missing.
`test_agent_inputs_of_a_stale_prices_hold_carry_what_was_known_and_null_what_was_not` pins it.

## 3. forecast_fill_check: 3 violations of 14,700

Diagnosis: an expected edge, labelled as a defect. On dev now there are 5 rows with `max_run >= 6`,
each one metro in one envelope and lead (`fill-check-dev.txt`). Two are from 2022, plus 26420 lead 5
in the 07Z and 08Z envelopes of 2026-11-19. `forecast_fill_summary` shows `n_metros = 1` for each,
and its `fill_one_metro` expectation passes. Since the foundation's design, a single-metro run is
weather, quarantined and dropped from `forecast_daily`. A fill is five or more metros, which the
summary and the `check` task catch. None of the 5 is in the 1971-1990 or 2008-2013 gap years.

Change: `sources.strip` marks `forecast_fill_check` rows of a completed update `counted`, but only
when `forecast_fill_summary` ran clean in the same update, with 0 failures of `n_metros < 5`. Round
2 (break r1 S3) removed the unchecked "one metro each". The strip reads "N runs quarantined (each
under the 5-metro fill bar, forecast_fill_summary checked; set aside)", which states only what the
summary checked. If the summary row is missing or failed, the fill check stays red. In a failed
update the label stays the update state. Other expectations are unchanged.

## 4. Headless Chrome budget

`--virtual-time-budget` goes from 3000 and 4000 to 10000 (`BUDGET_MS` in
`tests/ui/test_export_renders.py`, shared with the History tests). It's virtual time, so the wall
cost on an idle box is small.

## 5. Open should-fix in the UI and data reviews

| Item | Status |
|---|---|
| ui review-build r4 S1 hard link and swap | fixed earlier: `export.py` refuses `st_nlink > 1` (read) |
| ui r4 S2 function qualifier | fixed earlier: qualified deny cases in `tests/unit/mcp/test_sql_gate.py` (read) |
| ui r4 S3 case-insensitive overlap | fixed earlier: `os.path.samefile` in `_guard` (read) |
| ui r4 S4 marker and `--force` | fixed earlier: `--force` leaves listed plain paths alone (read) |
| foundation r10 S1 runner MODIFY on dev | not applicable here: grants and `run_as` are the bootstrap lane's |
| foundation r10 S2 view and table on two branches | not applicable: both are on main now |
| foundation r10 S3 silent missing input | fixed earlier: `check_missing` raises `TooManyMissing` past 1% |
| foundation r10 S4 no latest-run filter | fixed earlier: `v_ui_backtest` filters to `max_by(run, created_at)`. The odd anomaly row is consistent with NaN JSON (item 2) |
| wmt lane2 r1 S1 ruff exclude | fixed earlier: `extend-exclude = ["agents"]` |
| wmt lane2 r1 S2 reused run id | fixed here (item 1) |
| wmt lane2 r1 S3 retired-ticker allow-list per file | not applicable: a repository hygiene test with no UI or data path |
| wmt lane2 r1 S4 1991-01-09 hold | pinned, not fixed: `test_the_session_before_start_holds_for_stale_prices_and_start_does_not` passes on main with no code change; it records existing behaviour |
| local-fetch r1 S1 to S5 | not applicable: fetcher ledger, history state and quota code in the local-fetch lane; no view or App path |
| wmt-fetch r1 S1 to S6, r2 S1 and S2 | not applicable: send, history and validate quota paths in the fetch lane. The WMT landing they guard is done (dev `prices_daily` from 1991) |

## What this does not fix

Rows already written with NaN stay in the append-only `signals.signal`; only a fresh table is clean.
The measured result is computed on read and is not stored, so Genie and the dashboard don't show it.
The forecast slice is a measurement of 330 trades, not a test of forecast skill.

## r3: break r2 should-fix

1. Caption counts. `measure.summary` now carries `trades_by_input`, the buy and sell count per input kind, beside `by_input`. A slice is null both for "no trade" and for "under two days", so the caption takes counts from `trades_by_input` and slice text from `by_input`: count 0 says "No trade used a forecast", a nonzero count with a null slice says "too few days to measure". A payload without `trades_by_input` (an older cached result) says "Input kinds were not measured for this run" and prints no per-kind count.
2. Fill label. `forecast_fill_summary` groups by file and lead, so it cannot see one metro filled over six leads, or 2 to 4 metros at one lead. `v_ui_sources` now adds one `fill_shape` row: in the file that quarantined the most, its metro-lead cells (`n`) and metros (`n_bad`). `sources.strip` reads it and drops it. The check is counted as weather only when the summary ran clean and the worst file has one cell; any file with more stays red and its label gives the worst file's shape. No shape row means not counted. The dashboard query filters the row out. Dev on 2026-11-19: every quarantining file has one cell and one metro (evidence/2026-11-19/ui-data-fixes-r3/dev-fill-shape.txt). The limit: one cell per file is a stricter bar than the pipeline's (`FILL_ALERT_METROS`), and a real fill confined to one metro at one lead still reads as weather.
3. The label's bar comes from `check_report.FILL_ALERT_METROS`.
4. The fn_agent_inputs Spark test builds its features with `features.build` from a forecast known an hour before `as_of`, sets `forecast_known_at`, asserts by the function's declared column names and checks `forecast_known_at <= as_of`.

## r4: break r3 should-fix

1. `fn_ui_sources` returns `v_ui_sources` without the `fill_shape` row, so the MCP `sources` tool never sees it. Genie reads the view, so its space carries an instruction that the row is not rows checked and stays out of any sum. The dashboard already filters it (r3).
2. `inputs()` in app.js treats a `trades_by_input` without both kinds, `{}` included, as not measured.
3. The shape covers only files fetched within `check_report.FILL_ALERT_WINDOW` (7 days), the window the score job's `forecast_filled` check uses, and the row is always present (0 cells when no file is recent). Labels name the window. Older runs rest on `fill_one_metro` alone, so a multi-lead fill in one metro older than 7 days reads as weather: the r2 blind spot, now bounded to history the alert window has already passed over.
4. fails-on-main is taken on main 930a308. The bootstrap plan fixture's sources query now matches the dashboard.
