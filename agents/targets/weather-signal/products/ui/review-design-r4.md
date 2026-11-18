# UI design review, round 4

Target: weather-signal/ui. Plan: `plan.md` (round 4). Foundation 62e481a. Profile `weather-signal`, dev read-only.
A must-fix binds only once a separate skeptic reproduces it. Measured and read are marked.
Scratch: session scratchpad `r4/` (`q.py` one-statement runner, `t.json` and `t2.json` extra integrity cases,
`gate2.py`). Evidence copies the plan cites were rerun from `evidence/2026-11-17/ui-design-r4/`.

Build verdict: M1 blocks the History view, the dashboard's History page and the App's `/api/index` on dev; it is
a one-view change. M2 is a fixture row and two lines, closable at build. Nothing else blocks building the six
views, the AI/BI dashboard and the App. The reader principal and the gateway token bear only on the Claude beat
and are build-time or owner-gated (see "Beat-only").

## Must-fix

### M1. `v_ui_index` is driven from `temp_index_daily`, so on dev it returns no CDW close at all

`v_ui_index` (plan-r1 text, kept by "as round 2") is `FROM temp_index_daily t LEFT JOIN normals ... LEFT JOIN
prices_daily p ON p.trade_date = t.date`. A price day with no index row is dropped. Dev now holds the index for
1991-01-01 to 2007-12-27 and CDW prices from 2013-06-27, so the two never overlap. The History page ("line of
CDW close with every day's call", walkthrough step 5, `/api/index`, 400-day snapshot window) reads this view.

Reproduce (measured, dev, warehouse single statement, about 5 s):

    S=/private/tmp/claude-502/-Users-jrepp-Developer-databricks/5c423971-5878-4759-abd9-c73208af1385/scratchpad/r4
    python3 $S/q.py "WITH v AS (SELECT t.date, p.close AS cdw_close FROM workspace.dev_gold.temp_index_daily t LEFT JOIN workspace.dev_silver.prices_daily p ON p.ticker='CDW' AND p.trade_date=t.date) SELECT count(*), count_if(cdw_close IS NOT NULL), CAST(max(date) AS STRING), (SELECT count(*) FROM workspace.dev_silver.prices_daily WHERE ticker='CDW') FROM v"

    ['6205', '0', '2007-12-27', '3369']      6,205 rows, 0 with a close, last date 2007; 3,369 CDW closes exist

It stays wrong after the ERA5 backfill: the newest closes (today's, before the archive lands, a few days) and every
2008 to 2013-06-26 index gap day are missing or one-sided. Fix: build the spine as the union of dates
(`FULL OUTER JOIN` index and CDW prices on `date`, normals joined on `dayofyear(coalesce(...))`). Measured on dev
with that shape: 9,574 rows, 3,369 with a close, 6,205 with an index value, 0 index days lacking an anomaly. Add
to `test_ui_views.py` a price-only day and an index-only day, and to `test_ui_views_dev.py`
`count(cdw_close) = count of CDW closes in range`.

### M2. Python and JS disagree on the offset bound and on year 0000; the fixture has neither

U2 states "offset of at most 18 hours". Only JS enforces it; Python's regex accepts any `\d{2}:\d{2}` and
`fromisoformat` accepts up to 23:59. The 34-case fixture's `+25:00` case passes only because `fromisoformat` refuses
it. So the two implementations differ on a well-formed timestamp, the class of defect r3 M1 was.

Reproduce (measured, Python 3.14.5, Node 24.16.0; `t.json` is `integrity_cases.json` with only `read_at`
replaced, `now` 2026-11-17T20:00:00Z; `want` is a placeholder, read the state column):

    cd $S && python3 integrity.py t.json ; node integrity.js t.json
    read_at 2026-11-17T08:15:00+19:00   python stale        node unreadable
    read_at 2026-11-17T08:15:00+02:60   python stale        node unreadable
    read_at 2026-11-17T08:15:00+23:59   python stale        node unreadable
    read_at 0000-01-01T00:00:00Z        python unreadable   node stale

Reach is nil in practice (the platform writes `Z`; expected). The result differs only between two non-verified
states, so it is not an integrity leak, but the plan states one rule and tests it as one. Fix: in `ts()` Python
checks `abs(utcoffset) <= 18h`, minutes of an offset under 60, and year at least 1; JS the same for year; add the
four strings to `integrity_cases.json`. Per-leg: `test_integrity_js.py` already compares case by case, so it
catches the next one only if the row exists.

## Should-fix

- **Null normals and the data gap are not in the design (the owner asked).** Dev's `normals` has 366 rows and
  no `n_years` column (measured; dev has not rebuilt from 62e481a), so today nothing is null. After the rebuild
  day 366 has 6 leap years under `MIN_NORMAL_YEARS = 10` and reads null (read from `transform.normals`, not run).
  Then `forecast_anomaly_c` is null for a 2028-12-31 call and `anomaly_c` null on 31 December of leap years. The plan
  says nothing about a null anomaly: state that the card shows "no normal (n years)", the chart breaks the line,
  and the dashboard colouring has a null bucket. Do not add `n_years` to a view until dev is rebuilt; the
  spark test makes the column optional. The 2008-06-27 to 2013-06-26 gap needs `spanGaps: false` with null
  insertion in the uPlot series, else the line joins 2007 to 2013; the dashboard's History page needs a default
  range that holds data (on dev today the last 400 days of the index is empty).
- **Sources strip on dev** shows `temp_index_daily` fresh as 2007-12-27 and `fresh` rows carry no cadence, so
  nothing marks it old. Give the gold freshness rows a stale rule or label the date as "latest day".
- **The fallback gate covers `execute_sql` only.** With the owner's OAuth on the HTTP servers the model also has Bash
  and the Databricks CLI; Claude Code's per-call prompt is the only control there. Say so in U1 and the README,
  or deny `Bash(databricks *)` in the same `settings.json`.
- **Gate parser limits** (measured, `gate2.py` over sqlglot 30.33.0): all 15 plan cases hold (rerun, 0 mismatches)
  and 31 further probes held (EXECUTE IMMEDIATE, COPY INTO, INSERT OVERWRITE DIRECTORY, WITH ... INSERT, trailing
  comment after `;`). Allowed by design and worth a line: `SELECT reflect(...)`, `SELECT ai_query(...)`,
  `SELECT * FROM read_files(...)`. `test_sql_gate` should also assert deny when `tool_input.query` is absent.
- **Default warehouse for the reader.** `dbsql` runs "on the caller's default warehouse unless one is selected";
  `CAN_USE` on the warehouse does not set a default for a service principal (expected, not measured). The reader
  probe table should include `execute_sql` with the warehouse selected explicitly.
- **`setup --reader` does not exist** (`cli.py:187-188` has `--runner` and `--agent`); it is new ui-slug code and
  should be listed under Modules with its test.
- **Effective-grants log labels inherited grants `<-direct`** (`grants-effective.log`); the group is the source.
  The plan's "from the `users` group" is right from `SHOW GRANTS`; the test should read the source field
  instead of trusting the label.

## Item map, by row

| Row | Verdict |
|---|---|
| r3 M1 impossible dates, 34-case fixture | holds for dates: reran Python and JS, 0 mismatches each, `TZ=UTC` and `Asia/Tokyo`; Feb 30, Apr 31 and Feb 29 of 2026 are unreadable in both, Feb 29 of 2028 is valid in both. Does not close for offsets and year 0000: **M2** |
| effective grants per principal | holds: `SHOW GRANTS` reproduced in the log; `users` five CREATEs on `workspace.default`, `account users` four on `system.ai`; runner and agent effective set matches. App principal and reader are inferred, not measured (neither exists); the plan marks the App's as a probe-App test |
| `test_app_grants` design | sound; it needs a probe App, which the plan lists. Marked build-time |
| App bundle, six views | holds: `app-databricks.yml` has eight resources; `validate-app-r4.log` OK on `dev` and `prod`, no `run_as`; `.bundle` lists only `weather-signal` afterwards (measured) |
| reader procedure (designed, not created) | consistent and honest about it; the keychain and token path is stdin-only; the owner-gated step is stated. Build-time: default-warehouse and `setup --reader` notes above |
| PreToolUse fallback | holds on 46 statements (15 plan, 31 mine), limits named |
| views over the changed data | **M1** for `v_ui_index`; `v_ui_calls`, `v_ui_outlook`, `v_ui_status`, `v_ui_sources` are not touched by the gap; null normals are the should-fix |

## What I tried that held

Python and JS agree on the plan's 34 cases and on 13 of my 17 additional timestamps (fractional seconds to 7 digits,
`-00:00`, `+18:00`, trailing newline unreadable in both, year 9999 both stale). The App name `dev-weather-signal-ui`
fits the 30-character limit. No write path was found in the App's resource set.

## Cleanup (measured)

No `review-ui-r4-*` or `review_ui_r4_*` schema, app or bundle exists (`schemas list`, `apps list`, `.bundle`
listing). Only SELECT and DESCRIBE statements ran on dev, nine single statements, none over 8 s. The warehouse had
been `STOPPED` and auto-stops at 10 minutes. Nothing under `~/.claude`. No commits, nothing outbound.
