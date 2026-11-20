# Known issues

Each item below is known, does not block a deploy or the proof, and is recorded in the break
reviews of 2026-11-19 (`agents/state/decisions.md`) or the open items in `agents/state/state.md`.

## Deploy, teardown and the proof

- If a partial destroy leaves the bundle's `resources.json` stale, the proof can close its run with
  the pointer cleared although something was deleted. The archive in `$OUT` and the printed
  `bootstrap --ledger-from` command restore it; rerun with a new `--out`.
- Two faults together: a partial destroy and a missing pointer file. A fresh run then prints a bare
  `bootstrap` without `--ledger-from`; add `--ledger-from <first out>/archive/ledger` by hand.
- Two faults together: a `tables get` error read as not-found, then a destroy. That table's export
  is skipped and the recount never checks it. Expected from the code, not seen live.
- `BUNDLE_VAR_dev_holds=false` in the environment lifts dev's `prevent_destroy` holds for any bundle
  command, not only the proof's destroy. Never export it in a shell.
- `verify-agent` matches recommendations by hour and `written_at`, not by run id (the table has
  none), so a later run for the same hour can satisfy an earlier run's check.
- The 1961 to 1990 normals use the fallback until the local history fetch finishes (ERA5 1986, 2011
  and 2012 were still missing on 2026-11-20); then rerun `bootstrap` to pick them up. Until then the
  dev set's normals are 1991 to 2006, and anomalies in those years use normals from scored years.
- The staleness limit (an observed input older than 14 days holds as `stale_input`) is merged but not
  yet deployed to dev, so dev's stored backtest still counts the 1,369 buys on a frozen 2007 reading.

## UI, data and Genie

- Databricks can stop the App's compute on its own ("stopped due to workspace or account status",
  seen 2026-11-19 by 8:57 pm MST), and the restart comes up with no deployment. The jobs and the
  agent keep running. Recover with `databricks apps start dev-weather-signal-ui`, then
  `databricks apps deploy` from the bundle's `files/app` path if it reports nothing deployed.
- The newest outlook reads "awaiting guard check" by design until the next hour's guard check; the
  App's snapshot runs at :15, so it shows the previous hour's calls.
- A fill of 3 or 4 metros in a file fetched more than 7 days ago reads as weather, by design; at 5
  or more metros per lead it stays red. Check `daily.forecast_fill_summary` for older files.

## Repository

- CI installs without the `agent` extra, because `crewkit` is a private git dependency and the job
  holds no secret. The agent's layers skip there and run locally; see Tests and CI in `docs/operations.md`.
