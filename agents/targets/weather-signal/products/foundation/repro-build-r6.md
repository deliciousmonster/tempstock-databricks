# Reproduction, build review round 6

Skeptic: a fresh Reviewer, run from the command given. Scratch clone of `~/Developer/databricks/weather-signal` checked out at `93a74d7`, profile `weather-signal`, no commits. Reasoning in the review was not read first.

## M1: reproduced (measured)

```
UV_PROJECT_ENVIRONMENT=.venv-connect uv sync --no-default-groups --group dev --group connect
UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-sync pytest tests/integration/test_pipeline_dev.py -k filled_forecast
```

Result at `93a74d7`: `1 failed, 2 deselected in 132.05s`.

```
tests/integration/test_pipeline_dev.py:191: assert state == "FAILED"
E   AssertionError: assert 'COMPLETED' == 'FAILED'
```

`test_pipeline_over_fixtures[filled_forecast]` still asserts the update fails with `lead_not_filled`; the update completes, as the counted expectation in `93a74d7` predicts. The test's expectation is stale; it fails for that reason and no other.

Note: `uv run --no-sync` without `UV_PROJECT_ENVIRONMENT=.venv-connect` creates an empty `.venv` and fails with `Failed to spawn: pytest`. The brief's command is only complete with the variable on the run line too.

## Cleanup (measured)

Before and after the run, `databricks schemas list workspace` shows `default, dev_bronze, dev_gold, dev_ops, dev_silver, information_schema`; `databricks pipelines list-pipelines` shows only `dev_weather-signal`. The test left no `dev_pt*` schema or pipeline, so nothing was deleted. The `dev_*` schemas, jobs, main pipeline and `~/.local/state/weather-signal/` were not touched.

Scratch clone created and removed by this run only.
