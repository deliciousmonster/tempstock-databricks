# proof-3 catch-up failure

Bootstrap exited 1 at catchup, 18:14 MST ("catch-up: 1 failed"). Source: get-run-output of the redeployed
`dev_weather-signal-ingest` job (id 475787190595902). Read only; no fetch was made to collect this.

Job run: https://dbc-7e43cec9-2c0f.cloud.databricks.com/?o=7474649871717555#job/475787190595902/run/511975971160441
Two ingest task runs failed inside it, each with `CatchUpFailed: catch-up: 1 failed`; the `intraday` task succeeded:
- https://dbc-7e43cec9-2c0f.cloud.databricks.com/?o=7474649871717555#job/475787190595902/run/941963720812776
- https://dbc-7e43cec9-2c0f.cloud.databricks.com/?o=7474649871717555#job/475787190595902/run/748066321588478

## The failed fetch

Source open-meteo-previous-runs, span 2024-01-10..2024-01-23. Not an HTTP error: the response arrived and
failed the loader's validation. Identical in both task runs:

    backfill open-meteo-previous-runs 2024-01-10..2024-01-23 not landed: temperature_2m_previous_day6 null at every location

No HTTP status appears in the output. The ingest report lists the span only as a hole; the warning above is the only line that names it as the failure.

## What landed and what was deferred (ingest report JSON, no token in it)

| task run | planned | landed | failed | deferred |
|---|---|---|---|---|
| 941963720812776 | 36 | 32 | 1 | 13 |
| 748066321588478 | 17 | 13 | 1 | 0 |

- First run landed era5 2026-11-11..2026-11-13 and 1986-01-01..1986-12-31, previous-runs 2022-11-30..2022-12-13,
  2024-05-29..2024-06-11 and the 14-day spans 2025-05-14..2026-06-09. It deferred 13 spans, 2026-06-10..2026-11-19.
- Second run landed the deferred spans and retried 2024-01-10..2024-01-23 with the same null result.
- Yahoo WMT, SPY, XLP: no fetch; "newest session 2026-11-20 not settled".
- Alpha Vantage: first run `claim_exists`, second run `landed` for WMT. That is the ingest job's own call and is outside the brief's list of expected calls.

## Calls spent

Planned fetches: 36 plus 17 = 53, against the brief's expected 23 Open-Meteo calls. The count comes from the report's planned numbers, not a call log (expected, not measured).

## Retry

A retry of that span is unlikely to succeed: it failed identically twice, and the cause is a null in
`temperature_2m_previous_day6` at every location, a property of the source's data for that window. The resume choice is the owner's.
