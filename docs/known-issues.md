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
- On dev the champion gate fails, so no `@champion` alias exists and every target holds
  `no_champion` until a train run passes the gate (`presentation/claims.md` rows 6i and 50c).
  `recommendations_eval` does not exist either, so `python -m weather_signal.agent.evaluate` refuses.

## UI, data and Genie

- Databricks can stop the App's compute on its own ("stopped due to workspace or account status",
  seen 2026-11-19, 2026-11-22 twice, the last down about 17 h), and a restart can come up with no
  deployment. The jobs and the agent keep running. The hourly agent (step 8 in `docs/agent.md`)
  only restarts STOPPED compute, as `weather-signal-agent`, which dev's bundle grants `CAN_MANAGE`
  on the App. Until 2026-11-24 it had no read on the bundle's `files/app`, so the redeploy its start
  causes failed ("no files found ... check if app Service Principal has access to the source code
  folder", 2026-11-23). Bootstrap's `appread` phase now grants it `CAN_READ` on that folder alone,
  so the auto-start can redeploy. When a deployment still fails, it logs a WARNING naming the
  failed deployment and deploys nothing. A failed or missing deployment then needs bootstrap rerun
  by hand: move `~/.local/state/weather-signal/app-dev-dev_.digest` aside first, or the app phase
  sees an unchanged digest and skips the redeploy.
- A deployment that carries no command leaves the App's `config` blank on the remote, and `bundle
  deploy` can't set it: only a `bundle run ui_app` deployment does. The bundle plan then shows
  `ui_app` and the three grants naming its principal after every deploy (2026-11-23), so the
  `bundle` phase runs `ui_app` itself when the App is still in the plan after its deploy.
- The newest outlook reads "awaiting guard check" by design until the next hour's guard check; the
  App's snapshot runs at :15, so it shows the previous hour's calls.
- A fill of 3 or 4 metros in a file fetched more than 7 days ago reads as weather, by design; at 5
  or more metros per lead it stays red. Check `daily.forecast_fill_summary` for older files.

## Repository

- CI installs without the `agent` extra, because `crewkit` was a private git dependency and the job
  holds no secret. It is public now (tags v0.16.2 to v0.17.1), so the skip is a choice that adding
  `--extra agent` would lift; not tried. The agent's layers skip there and run locally; see Tests and CI in `docs/operations.md`.
