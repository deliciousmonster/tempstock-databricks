# Reproduction, build review round 4

Round 4. Skeptic: a fresh Reviewer, own probe, scratch clone of `~/Developer/databricks/weather-signal`. Local Spark only; no network, no Databricks objects, no commits, the live backfill folder untouched.

## M-1: reproduced (measured)

Probe `scratch/repro-r4/probe_m1.py` (written before reading `d4.py`): 48 hourly rows for one metro, 24 on each of 2026-11-20 and 2026-11-21, `valid_time` built with `utc_wall` at 62e481a and `to_timestamp` at f62c67f (the code each commit uses), then `transform.forecast_daily`, with `spark.sql.session.timeZone` set per session. Run as `uv run --offline python probe_m1.py <label>` from each checkout.

```
62e481a  UTC ['2026-11-20','2026-11-21']  Asia/Tokyo ['2026-11-21']  America/Los_Angeles ['2026-11-20']
f62c67f  UTC ['2026-11-20','2026-11-21']  Asia/Tokyo ['2026-11-20','2026-11-21']  America/Los_Angeles ['2026-11-20','2026-11-21']
```

This matches the report's `d4.py` table. `d4.py` reaches the same function through `forecast_points` and `landed_forecast`; both probes agree, so the defect is in `forecast_daily`'s `F.to_date("valid_time")`, not the fixture.

Cause: at 62e481a `valid_time` is a true UTC instant, and `to_date` cuts the day at the session zone's midnight. In Tokyo (+9) the two UTC days regroup into local dates holding 15, 24 and 9 hours; only 2026-11-21 reaches `hours = 24`, so the other two are filtered out. Los Angeles (-8) gives 8, 24 and 16 hours, and only 2026-11-20 survives. At f62c67f the timestamp was built in the session zone, so the round trip cancelled.

Proposed fix tried in the scratch clone: `F.date_from_unix_date(F.floor(F.unix_timestamp("valid_time") / 86400))` in place of `F.to_date("valid_time")`. Measured: UTC, Tokyo and Los Angeles all return `['2026-11-20','2026-11-21']`. I did not run the repo's suite against it.

## Reachability (read, not run on Databricks)

- `resources/pipeline.yml:8` sets `serverless: true`; `resources/jobs.yml` runs on serverless environment 4. `forecast_daily` runs in the pipeline (`pipelines/weather_signal.py:112`).
- No `spark.sql.session.timeZone` is set anywhere in the repo (`grep -rIn -i timezone` finds only the job cron `timezone_id: UTC` and a fixture).
- The session zone default on serverless is UTC per Databricks documentation as I know it; not verified here, since no workspace was touched. Expected, not measured.
- So the defect is latent on the pipeline as shipped. It becomes live if a runner sets another zone, if the workspace or a session config changes it, or on any local or classic-compute run of `transform.forecast_daily` under a non-UTC JVM zone (the local test session inherits the machine zone unless the fixture pins it; the three new zone tests do not exercise `forecast_daily`).

## Classification

Should-fix is the defensible call; must-fix is also defensible. The regression is real and silent (a day dropped, no error, `forecast_index` and every downstream signal shortened), the fix is one line, and f62c67f did not have it. Against must-fix: the shipped runtime is UTC, so nothing wrong is produced in the deployed pipeline today. It breaks the plan's I1 (zone-independence) that this round's change set out to establish, and the new zone tests claim coverage they lack. Recommendation: keep it in this round's fix list because the round's own stated aim is zone independence and the repair is trivial, but record it as a latent defect with no production impact, not as a blocker for the live backfill.
