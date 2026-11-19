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

Measured on dev today: 6,976 trades, a hit rate of 0.5067 and 0.5024 for always buying. That hit
rate sits above the random band, so the caption reads "This is above the random band." This is a
single run measured once; it says nothing about the forecast slice alone.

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
rule. Existing dev rows keep their NaN until the reprovision rescores them; until then they read
"anomaly not recorded", which is true.

## 3. forecast_fill_check: 3 violations of 14,700

Diagnosis: an expected edge, labelled as a defect. On dev now there are 5 rows with `max_run >= 6`,
each one metro in one envelope and lead (`fill-check-dev.txt`). Two are from 2022, plus 26420 lead 5
in the 07Z and 08Z envelopes of 2026-11-19. `forecast_fill_summary` shows `n_metros = 1` for each,
and its `fill_one_metro` expectation passes. Since the foundation's design, a single-metro run is
weather, quarantined and dropped from `forecast_daily`. A fill is five or more metros, which the
summary and the `check` task catch. None of the 5 is in the 1971-1990 or 2008-2013 gap years.

Change: `sources.strip` marks `forecast_fill_check` rows of a completed update `counted`. The strip
then reads "N runs quarantined (one metro each, set aside as weather; forecast_fill_summary flags
a fill)" and not a red violation. In a failed update the label stays the update state. Other
expectations are unchanged and still go red.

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
| wmt lane2 r1 S4 1991-01-09 hold | fixed here: `test_the_session_before_start_holds_for_stale_prices_and_start_does_not` |
| local-fetch r1 S1 to S5 | not applicable: fetcher ledger, history state and quota code in the local-fetch lane; no view or App path |
| wmt-fetch r1 S1 to S6, r2 S1 and S2 | not applicable: send, history and validate quota paths in the fetch lane. The WMT landing they guard is done (dev `prices_daily` from 1991) |

## What this does not fix

Dev rows already written with NaN keep it until rescored. The measured result is computed on read
and is not stored, so Genie and the dashboard don't show it.
