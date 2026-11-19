# break_change, round 4: bootstrap-r5 at 04e10f6 vs ui d8bf496

Question: does the next live run get through `train` and `refresh`? Read-only on Databricks (profile `weather-signal`), scratch detached worktree, since removed. No deploys, no job runs.

## Must-fix

None found. Nothing reproduced that stops `train` or `refresh` on dev.

## What ran

- `pytest tests/unit/bootstrap` at 04e10f6 with the connect venv's python: 119 passed (measured).
- Read-only SELECT through the connect venv (measured, dev, 2026-11-19):
  - `workspace.dev_daily.prices_daily`: SPY 8510 rows 1993-01-29..2026-11-18, WMT 9036 rows 1991-01-02..2026-11-18, XLP 7020 rows 1998-12-22..2026-11-18; no null `known_at` since 2012. The archive line "no price history for WMT, XLP" in the reprovision log is about the seed archive only; the half/half split has its closes.
  - `temp_index_daily` 14743 rows 1961-01-01..2026-11-11; every row joins `era5_first_seen` and `normals`. `forecast_index` 3933 rows, 7 leads.
  - `backtest_inputs` (`jobs.py:157-174`) and `split_as_of` (`train.py:79-84`) therefore have their inputs; the session list is the primary's closes intersected with index dates, which end 2026-11-11.
- `registry-probe.txt` read: `get_registered_model` answers, aliases `{}`, `champion_tags` returns None through `uc_client` (`command.py` at 04e10f6). Not rerun by this round.

## Train job path (read from source, not run in a job)

- In-job registry: `train.py:130-132` sets `databricks` / `databricks-uc` globally before the bare client, so the 3.18 default-URI failure does not apply there. `jobs.py:95-99` is the same. The local failure was only the Mac-side probe, which `uc_client` replaces.
- Model name: `n.table("signals", "stock_signal")` = `workspace.dev_signals.stock_signal`, the bundle's `registered_models.stock_signal` (`resources/catalog.yml:55-63`), which exists (probe).
- Principal: dev sets `run_as` for `backtest` only (`databricks.yml:68`), so `train` runs as the deploying user, who owns the model. Register, tag and `set_registered_model_alias` are owner acts. The runner's EXECUTE grant matters only to `score` (reads the alias); it would matter for `train` in prod, where `run_as` is the runner and the model grants give EXECUTE only (no CREATE_MODEL_VERSION on the schema). Prod is outside this run's bar; recorded below.
- `phases.py:23` `TRAIN_FIT` equals `train.FIT` ("threshold_wf v1"), so `train_done` can turn true after the run.
- Wheel dependency is `mlflow-skinny` (`pyproject.toml:15`); `pyfunc.log_model`, `register_model` and `load_model` exist in skinny. Whether serverless env 4 resolves them cleanly is expected, not measured; this is the first in-job registration on this workspace (aliases empty, no version).

## Refresh

`backtest` runs as the runner (`databricks.yml:68`), reads tables only and does not touch the registry (`jobs.py:246-247`); it needs MODIFY on `signal_backtest`, which `setup` grants and which ran. `ui_snapshot` as the deployer. Nothing found that needs the champion.

## Review checks

- Preflight connect check: `ctx.needs_connect` is false for `--destroy` and `--only preflight` (`command.py` `_run`, first line), where only a note prints. Every other path opens Spark through `ctx.sql` (`refresh_done`, `baseline.write`), so a block there is not a false block. It is broader than the brief's "when setup/refresh are ahead": a run with both done still needs Connect for `refresh_done`'s count. Fine.
- Genie poll: the loop only runs after `create-space` returned rc 0 (`genie.py` create tail), and the phase's own probe `found` gates the create, so one run cannot create twice.

## Should-fix (POC: optional)

1. A rerun can create a second space. After the 60 s timeout, or an `Unknown` from a page mid-poll, the run exits 1 with the space created; a rerun inside the listing lag sees `found` empty and calls `create-space` again. Reproduce on paper: `genie.py` timeout branch then `phases.py:215`. Read from source, not run. Cheap fix: none needed unless the lag exceeds 60 s.
2. `Ctx.importable` default (`context.py`) uses `importlib.util.find_spec("databricks.connect")`, which raises `ModuleNotFoundError` when no `databricks` package exists at all; the sdk is a core dependency so it is unreachable in the project venv.

## Not checked

Prod `train` as the runner (needs CREATE_MODEL_VERSION on the signals schema, absent from `signals_grants` in `resources/ui.yml:5-9`). Out of this run's scope; flag before a prod bootstrap.
