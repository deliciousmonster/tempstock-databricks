# intraday: notes

Hourly WMT bars from Yahoo's 60-minute chart, for display only, on branch
`worktree-agent-a34dd3588d46a09ca` from `main` at `4ee62e5`. Spec: `parity/workato-definitions.md`,
Intraday and Dashboard. Nothing pushed, merged or deployed; no Databricks writes.

## What deploys

- **Ingest job, new task `intraday`** (`resources/ingest.job.yml`): console script
  `weather-signal-intraday` (`src/weather_signal/jobs/intraday.py`), beside `ingest` with no
  `depends_on` either way, 300 s timeout, the job's :05 schedule and prod `run_as` (the runner).
  Inside an XNYS session from `seed/sessions.csv`, up to an hour past its close, it fetches
  `query1.finance.yahoo.com/v8/finance/chart/WMT?interval=60m&range=5d` and lands one
  `yahoo-intraday` envelope per hour in the raw volume. Outside the window it makes no call. A failed
  or unparseable fetch logs a warning and the task exits 0.
- **Pipeline table `daily.prices_intraday`** (ticker, bar_start UTC, open, high, low, close, volume,
  source `yahoo_chart_60m`, final, fetched_at), built from the envelopes: points on the session hour
  grid only, the trailing quote dropped, `final` once the bar has ended (next hour or the close), each
  envelope replacing rows from its oldest bar on, the last five sessions kept. One expectation,
  `intraday_close_positive`, drops rather than halts. `prices_raw` still keeps only `alphavantage`
  and `yahoo`.
- **View `app.v_ui_intraday`**, created by `setup` (rerun it, or bootstrap's setup phase); the App
  gets `SELECT` on it. It is outside `views.VIEWS`, so Genie, the MCP tools and the SQL gate are
  unchanged.
- **Snapshot**: `snapshot.json` gains `payload.intraday` ({bars, calls}); schema stays 3, and the
  job reads the view apart so a missing view gives an empty chart, not a failed snapshot.
- **App**: route `/api/intraday` and page `#/intraday` (nav link "Intraday"): hourly closes with a
  buy, sell or hold dot at each horizon-0 call in the session, a hollow est_price dot, and a recent
  calls table whose est. price reads `-` and the reason when null.
- **Dashboard**: page "Intraday" with the same chart (datasets `intraday_chart`, `intraday_calls`).
- **Proof and teardown**: `pipeline_tables` picks the table up, so the proof counts it;
  `MAY_BE_EMPTY` lets it be empty outside session hours. Teardown removes it with the `daily` schema,
  the envelopes with the raw volume and the task with the ingest job.

## Depends on the est lane

The App and snapshot read `est_price` and `est_reason` with a fallback, so they work before the
parallel lane adds them to `v_ui_calls`. The dashboard's two datasets select them from `v_ui_calls`
directly, so the dashboard deploy fails or shows errors until that lane merges. Merge the est lane
first, or deploy this one without the dashboard.

## Expected, not measured

- Display lag: fetched at :05, in the table at the :30 pipeline refresh, in the App with the next
  :15 snapshot, so up to about 70 minutes behind.
- The response shape comes from the one allowed live probe on 2026-11-20 (shape only, body
  deleted): bar starts on :30 UTC in winter, a trailing point stamped at the fetch with volume 0,
  the newest grid bar still running. Nothing here has run against Yahoo since; tests use
  synthetic bodies (`tests/unit/yahoo_60m.py`).
- Run-time behaviour on serverless (egress to Yahoo from jobs compute was already measured for the
  backfill; the UDF loading the seed calendar inside the pipeline was not).

## Review round 1 fixes

From `intraday-review-r1.md` (no must-fix), three should-fixes, each with a test that fails on
`963c30f`:

- `udf_rows` returns no rows and logs for an unreadable envelope (empty, HTML, null result, a
  timestamp or volume out of range), so one bad file cannot halt the pipeline update.
- `fetch_and_land` catches `UNREADABLE`, which adds `ArithmeticError` (so `OverflowError`); an
  overflowing body is "invalid" and the job exits 0.
- `v_ui_intraday` carries `session_close` from `daily.sessions`; the snapshot and both dashboard
  datasets show calls from the session's first bar to an hour past that close, so the 2026-11-27
  early close stops at 19:00Z instead of 21:30Z. A bar row without `session_close` (a snapshot
  built from the old view) keeps the 7 h span.

Not fixed here: a `Decimal` est_price in `snapshot.iso` (should-fix 4, the est lane's type) and the
dashboard's dependency on the est columns (should-fix 5, in the section above).
