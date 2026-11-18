# Reproduction, build review round 7

Skeptic: a fresh Reviewer. Scratch clone of `~/Developer/databricks/weather-signal` at `1889638` (git status clean, no commit), profile `weather-signal`, Databricks Connect through `.venv-connect`. The review's reasoning was read before the run; the command and result below are the skeptic's own. Only SELECTs ran on dev. No job, deploy or write; `~/.local/state/weather-signal/` untouched. Round number for `reviewRounds`: 7.

## M-1: reproduced (measured)

```
UV_PROJECT_ENVIRONMENT=.venv-connect uv sync --no-default-groups --group dev --group connect
DATABRICKS_CONFIG_PROFILE=weather-signal UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-sync python repro.py
```
`repro.py` collects `workspace.dev_silver.forecast_fill_summary` and calls `jobs.metrics(spark, Names("workspace", "dev_"), today)`, the call the `check` task makes.

```
rows 3 datetime.datetime(2026, 11, 17, 18, 17, 27, 269444) None
  File "src/weather_signal/jobs.py", line 155, in metrics
  File "src/weather_signal/check_report.py", line 112, in forecast_filled
    recent = r["fetched_at"] >= now - FILL_ALERT_WINDOW
TypeError: can't compare offset-naive and offset-aware datetimes
```
`fetched_at` from `collect()` has `tzinfo None`; `now` is `datetime.now(UTC)`.

## Run 810585153249652 (measured, read with `databricks jobs get-run`)

Job run ended `INTERNAL_ERROR` / `FAILED`: "Task check failed with message: Workload failed". guard, refresh and score `SUCCESS`; `check` `FAILED` on both attempts (task runs 62244635515722 and 955604789425248). `get-run-output` for 955604789425248 shows the same error, `weather_signal/check_report.py:112` in `forecast_filled`:

```
TypeError: can't compare offset-naive and offset-aware datetimes
```
So the failure also occurs on serverless in the job, not only through Connect. The commit the job deployed was not read from the run (`git_source` is null); the traceback line matches `1889638` and `cc399f2` alike, since the two share `check_report.py`.

## Cleanup

Scratch directory (created by this run only, under the session scratchpad `repro-r7-skeptic-*`) deleted at the end. Nothing else created or removed.
