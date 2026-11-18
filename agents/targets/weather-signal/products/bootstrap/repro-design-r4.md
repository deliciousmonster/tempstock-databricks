---
slug: bootstrap
target: weather-signal
task: reproduce_must_fix
round: 4
reproduced_against: review-design-r4.md candidate M1, plan.md (round 4, 1026 lines)
skeptic: fresh Reviewer; commands run before reading the review's reasoning
---

# bootstrap design review, round 4: reproduction

Measured on darwin on 2026-11-18, profile `weather-signal`, warehouse `5614ef5d495acf76`: read-only SELECTs on `workspace.information_schema.columns` and `workspace.dev_silver`. Plan: read, not run. Nothing written to Databricks, committed or sent.

| Item | Verdict |
|---|---|
| M1 | reproduced (measured, plus plan read); the plan's wording does not handle it |

## M1: reproduced

Command: `SELECT path FROM workspace.dev_silver.weather_observed_daily LIMIT 2` returns `/Volumes/workspace/dev_bronze/raw/open-meteo-era5/1991/01/01/00/5e7a66...e0a.json.gz`.

Scope across line 3's seven tables. Columns from `information_schema.columns`; every STRING column then tested with `RLIKE 'dev_|bronze|silver|gold'`:

| Table | STRING columns tested | Rows hit |
|---|---|---|
| `silver.weather_observed_daily` | `path` | 554,500 of 554,500 |
| `silver.weather_observed_daily` | `cbsa_code` | 0 |
| `silver.metros` | `cbsa_code`, `cbsa_name`, `point_place`, `state` | 0 of 50 each |
| `silver.prices_daily` | `ticker` | 0 of 10,107 |
| `silver.sessions`, `gold.temp_index_daily`, `gold.normals`, `gold.forecast_index` | none (no STRING column) | n/a |

Columns that carry the prefix in line 3's seven tables: exactly one, `silver.weather_observed_daily.path`. Its 554,500 rows hold 31 distinct paths under a single prefix, `/Volumes/workspace/dev_bronze/`. A copy under `tN_` holds `/Volumes/workspace/tN_bronze/`, so the digest cannot match.

Other tables that carry it, not digested by line 3 (each `path LIKE '%/dev_bronze/%'`, all rows):

- `silver.forecast_hourly.path`: 4,718,000 of 4,718,000
- `silver.forecast_fill_check.path`: 14,350 of 14,350
- `silver.forecast_fill_quarantine.path`: 18 of 18
- `silver.forecast_fill_summary.path`: 3 of 3

`forecast_daily`, `forecast_quarantined_days`, `prices_raw` and every `dev_gold` string column were checked by name only; none is called `path`, and none is in line 3. The `dev_gold` tables line 3 digests carry no string column at all. Value contents of the non-line-3 string columns were not scanned.

Plan wording, `plan.md` "Data" (line 728 to 731): "an order-independent digest over every column ... Excluded columns are the fetch-time ones, named per table in a list the build derives from the pipeline source (`ingested_at` and the like)". Line 3 (lines 746 to 748) adds no exclusion. `grep -n -i "normaliz\|exclude" plan.md` finds the term only for the materialization-name rule (lines 717 to 723, 870) and this clause. `path` is a source file path, not a fetch time; "and the like" does not name it, and the mutation text (line 790, "each column of each compared table in turn") would demand that mutating `path` fail the compare. Handled: no. Whether the build-derived list would catch `path` is unspecified, so the rule does not say so.

Related claim not reproduced here: `fetched_at` and `prices_daily.known_at` are timestamp columns (measured types), so they carry fetch time, not the prefix. Whether they differ on a `t1_` fetch run was not measured.
