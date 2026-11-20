# weather-signal

Buy/sell/hold calls on WMT (Walmart) from US temperature, against SPY and XLP, on Databricks. Personal, non-commercial demo.

Raw responses land once, validated, as received. Each value carries the moment it became knowable,
one function decides what a decision may see, and the signal is deterministic, versioned per row and
append-only. The design, and what it does not cover, is in [docs/design.md](docs/design.md); the
known, non-blocking issues and their workarounds are in [docs/known-issues.md](docs/known-issues.md).

CI (`.github/workflows/ci.yml`, on push and pull requests to `main`) runs `ruff check src app tests`,
`mypy src` and the offline suite (`tests/unit tests/contract tests/spark tests/app tests/process`)
with no secret and no workspace. It installs without the `agent` extra, since `crewkit` is a private
git dependency, so the agent's layers skip there; `tests/ui` needs the Mac's Chrome and runs locally.

## Layout

- `src/weather_signal/`: the wheel. `ingest/` lands envelopes; `transform` is the pipeline's PySpark;
  `asof`, `features`, `model` and `score` make the signal; `guard/` checks the job-owned tables;
  `setup` creates them; `analysis/` holds every number the notebook shows.
- `pipelines/weather_signal.py`: the declarative pipeline, wiring only.
- `resources/`, `databricks.yml`: the bundle. `dev` prefixes every schema and job with `dev_` and
  runs the pipeline in development (`presets.pipelines_development`), so a failed update stops
  after one attempt; `prod` keeps production mode and its retries. Every schedule takes
  `var.schedule_pause`: `UNPAUSED` on `dev`, so a hand deploy keeps it live, and `PAUSED` on
  `scratch` and `prod`. Bootstrap passes the variable itself (below). Every cron runs in UTC:
  ingest at :05, `ui_snapshot` at :15 and `score` at :30 each hour.
- `tests/`: `unit`, `contract` (recorded payloads), `spark` (local Spark 4) and `integration`
  (the `dev` target over Databricks Connect serverless).

## Commands

    uv sync --extra agent                        # without it the agent's layers skip
    uv run ruff check . && uv run ruff format --check . && uv run mypy
    uv run --extra agent pytest -q tests/unit tests/contract tests/spark tests/app tests/ui tests/process
    databricks bundle validate -t dev --profile weather-signal --var warehouse_id=<id>
    uv run weather-signal bootstrap --profile weather-signal --target dev --only preflight
    UV_PROJECT_ENVIRONMENT=.venv-connect uv sync --no-default-groups --group dev --group connect
    UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-sync pytest -q tests/integration
    uv run weather-signal --schema-prefix dev_ setup --runner <app-id> --agent <app-id>
    uv run weather-signal guard status

The raw history (ERA5 from 1961, Previous Runs from 2021-03-24, the Yahoo WMT, SPY and XLP
histories) is fetched outside this repository by `tempstock-fetch` in `~/Developer/tempstock/data/fetch`,
which writes `~/Developer/tempstock/data/raw` and its `manifest.json` with no Databricks; see its
README. Bootstrap seeds the raw volume from that folder. The ingest job here keeps fetching the
daily prices and weather. `agents/tools/archive-bronze.py` and the send scripts are retired: the
fetch writes the archive directly.

On a fresh target, run the pipeline once before `setup`: the SQL functions `setup` creates read the
pipeline's tables.

Going live on `prod` (`bootstrap --target prod --live`) is the owner's act.

## Provisioning from a fresh clone

Prerequisites:

- macOS: the `agent` phase installs a LaunchAgent and stops on any other system.
- The `databricks` CLI 1.26.0 or later (`databricks version`; preflight refuses an older one).
- `uv`; it fetches Python 3.12, which `requires-python` pins, when the machine lacks it.
- A profile signed in as a workspace admin: `databricks auth login` below writes it, and
  `databricks current-user me --profile weather-signal` answers once it works.

From a clone and a new workspace, with the data folder the local fetch writes
(`~/Developer/tempstock/data`, holding `manifest.json` and `raw/`), copy the Alpha Vantage key to
the clipboard and run:

    databricks auth login --host https://<workspace-host> --profile weather-signal
    mkdir -p ~/.config/alphavantage && (umask 077 && pbpaste > ~/.config/alphavantage/API_KEY)
    UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-default-groups --group connect --extra agent \
      weather-signal bootstrap --profile weather-signal --target dev --seed-from ~/Developer/tempstock/data

The inputs:

- `--profile`: the `~/.databrickscfg` profile `auth login` wrote. Bootstrap acts as that user, who
  must be a workspace admin to create the two service principals and the agent's secret.
- `--target`: `dev` (prefix `dev_`), `scratch` with `--schema-prefix tN_` (a throwaway copy that
  `--destroy --yes` removes), or `prod` (no prefix, no App).
- `--seed-from`: the data folder; bootstrap seeds the raw volume from it and fetches only the
  catch-up after it.
- The Alpha Vantage key file: a free key from https://www.alphavantage.co/support/#api-key, read
  from the clipboard so it never reaches shell history (or saved into the file with an editor).
  It goes to the workspace's secret scope over stdin.
- Found, not passed: the SQL warehouse (the only one; `--warehouse-name` picks one of several) and
  the catalog (the metastore's default; `--catalog` overrides it).

The command builds `.venv-connect` on its first run: `setup` and `refresh` need Databricks Connect,
which cannot share a venv with local PySpark, and the agent's LaunchAgent runs that venv's Python.
Run it from the main checkout: on `dev`, and on `prod` with `--live`, preflight stops with exit 2
in a linked worktree (`.worktrees/<name>`), since the LaunchAgent would keep that worktree's Python
after the worktree is removed. Each phase prints one line.

Schedules. When the bundle plan shows any change, the `bundle` phase deploys every schedule
`PAUSED`, so no job runs against a half-built set, and the last phase, `live`, redeploys with
`schedule_pause=UNPAUSED` on `dev` and on `prod` with `--live`. Before such a paused deploy of a
live set, bootstrap writes `~/.local/state/weather-signal/bootstrap-<target>-<prefix>.live`, and
`live` removes it. A run that stops between the two (a failed catch-up, Ctrl-C) leaves the file,
and the rerun treats the set as live and unpauses it at `live`: this holds for `prod` without
`--live` too, which otherwise keeps the state it has deployed, live or paused. `scratch` is never
unpaused.

The agent. On `dev`, and on `prod` with `--live`, the `agent` phase creates an OAuth secret for
`weather-signal-agent` when its profile has none, writes `[weather-signal-agent]` (host, client id,
secret) to `~/.databrickscfg` at mode 0600, and runs `python -m weather_signal.agent install --yes`
with the target's prefix. The secret goes from the create's output into a staged copy of the file
and never into argv or a printed line; a write that fails, or a Ctrl-C before the rename, deletes
the new secret, so a rerun leaves exactly one. A kill by `SIGKILL` in that window is not covered: the
secret stays on the principal, to delete under Settings > Identity and access > Service principals.
When the workspace refuses to make the secret, `agent` stops with exit 2 and the one step to take
by hand. The LaunchAgent fires at minute :40 of every hour on the Mac's clock, ten minutes after
`score`; a new secret that is not yet signing in stops the phase as a probe that did not answer,
and a rerun makes no second secret.

Times. Every table stores UTC; `known_at`, `as_of` and the cron above are UTC. Databricks Connect
collects timestamps as naive local time, which the code converts back, so a Mac in MST reads the
same instants. The agent calls an input stale when the forecast it read is more than 30 hours old:
the forecast steps once a day, so a healthy decision day stays under 29.5 hours.

Reruns. Rerunning the command on a finished workspace writes nothing but the catch-up run and
`setup`'s grants. A transient Open-Meteo or Yahoo throttle fails the catch-up phase (exit 1); rerun.
The catch-up run can also collide with the scheduled ingest at :05 on a live set
(`max_concurrent_runs: 1`); rerun after a few minutes. A Genie space created inside the list's lag
is found again by the id its create returned (kept for 15 minutes in the same state folder), so a
rerun makes no second space.

On `prod`, `train` runs as `var.owner`, which defaults to whoever deploys: a deploy by a service
principal puts an application id there and fails, and the job stops working if that user is
deactivated.

## Bootstrap

`weather-signal bootstrap --profile <p> --target dev --seed-from ~/Developer/tempstock/data` builds
the whole project on a workspace from this checkout and the data folder: principals (by name,
created when missing), the bundle, the Alpha Vantage secret (read from
`~/.config/alphavantage/API_KEY`, sent over stdin), the raw volume from the folder's `raw/`, one
catch-up run of the ingest job from each source's newest landed slot to now, the pipeline, `setup`
and its grants, the App, a `@champion` trained on the first half of the sessions with both a close
and an index, the backtest and the snapshot. A partial folder seeds what it holds; preflight prints
each source's files and date spans, and a rerun seeds what has landed since. Each phase asks the
workspace whether it is done first and prints one line; rerunning it on a finished workspace writes
nothing but the catch-up run and `setup`'s grants. Without `--seed-from` it refuses: the history
comes from the folder, never from bootstrap. `--target scratch --schema-prefix tN_`
builds a throwaway copy, and `--destroy --yes` removes one. Run it as the provisioning section
shows: `setup` and `refresh` open a Spark session, and preflight stops with exit 2 and that one
command when `databricks.connect` is missing. `--write-baseline <file> --cutoff
<date>` and `--compare <file>` record and check row counts and digests. Exit codes: 0 done, 1 a
phase failed or a probe did not answer, 2 an owner step is missing or the scope is refused, 75 a
lock is held or Apps hit the free daily limit. The design is in
`agents/targets/weather-signal/products/bootstrap/spec.md`.

## Teardown and reprovision (dev)

`weather_signal.bootstrap.proof` tears `dev` down and builds it again from empty, then writes a
pass/fail report. It runs from the main checkout under `.venv-connect`, and refuses otherwise:

    UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-default-groups --group connect --extra agent \
      python -m weather_signal.bootstrap.proof plan --profile weather-signal \
      --seed-from ~/Developer/tempstock/data --out agents/evidence/<date>/proof

then the same command with `run --yes` in place of `plan`, and after the next :40 with
`verify-agent`.

- `plan` only reads: the dev bundle's deployed state (`.bundle/weather-signal/dev/state/resources.json`,
  exactly what `bundle destroy` deletes), the `dev_` objects present, the files and tables to
  archive and the bootstrap command. It changes nothing in the workspace or in
  `~/.local/state/weather-signal`, writes `plan.md`, and exits 2 when anything would be refused.
- `run --yes` takes bootstrap's dev lock (`~/.local/state/weather-signal/bootstrap-dev-dev_.lock`)
  for the whole run and hands it to the bootstrap it starts; a held lock exits 75 before anything.
  A `--out` that holds an earlier run (`archive/`, `before.txt`, `bootstrap.json`) is refused unless
  `--resume` is given; a fresh run needs a new folder and a deployed dev. Then (1) pause: every
  `UNPAUSED` dev schedule is paused, the run waits up to 30 minutes for every dev job's active runs
  and any agent run to end, and the agent's LaunchAgent is unloaded with `launchctl bootout` (its
  plist is kept; bootstrap's agent phase loads it again); then it waits up to 2 minutes until
  `pgrep` finds no process running the installed agent's command line, so a run that started
  after the drain has ended before anything is exported. Run it from a Terminal in the Mac's
  logged-in session: one that cannot see `gui/<uid>` (ssh) is refused before anything is paused.
  (2) archive: every raw-volume file the data folder lacks or holds with other bytes (compared by SHA-256), every ledger-volume file, and the
  `signals` tables `signal`, `recommendations`, `agent_runs`, `recommendations_eval` and
  `signal_backtest` as JSON lines, all under `$OUT/archive/`, never overwriting a file. A volume the
  dev state deploys that does not exist stops it. (3) list again: a file that landed or changed, or
  a table whose count moved, since the archive stops it; the counts are taken once more as the last
  read before `bundle destroy`. (4) destroy:
  refused unless every deployed resource is a `dev_` object (schemas, jobs, pipeline and dashboard
  `dev_`, the App `dev-`, volumes and the model in a `dev_` schema, the scope `weather-signal-dev`,
  catalog `workspace`); then `bundle destroy -t dev --var dev_holds=false`, the Genie space `dev_weather-signal` trashed,
  and a wait of up to 15 minutes until no `dev_` schema, job, pipeline, App or space is left. The
  principals, their secrets and `[weather-signal-agent]` stay. dev's raw schema and its `raw` and
  `ledger` volumes carry `prevent_destroy: ${var.dev_holds}` (default `true`), so a plain `bundle
  destroy -t dev` or a deploy that would delete them is refused; only this step passes `false`,
  after the archive and the recount. prod's holds are literal `true` and take no variable. A
  destroy that fails while every resource is still deployed and the recount still matches the
  archive deleted nothing: the run clears its pointer, records `destroy_failed_at` in `run.json`
  (so `--resume` refuses that folder) and prints the bootstrap with `--ledger-from`, which
  unpauses dev and loads the agent; run the proof again with a new `--out` after. (5) `weather-signal bootstrap
  --profile weather-signal --target dev --seed-from <data> --ledger-from $OUT/archive/ledger`: the
  seed phase restores the archived ledger before catch-up, so a slot claimed today is not claimed
  again on the shared Alpha Vantage key; its lines go to `$OUT/bootstrap.log`. (6) verify, below.
  Any stop after the pause, Ctrl-C, SIGTERM, SIGHUP and a probe that does not answer included,
  prints the one command that finishes. Before the archive is complete it is
  `<main>/.venv-connect/bin/weather-signal bootstrap --profile weather-signal --target dev`, whose
  live phase unpauses every schedule and whose agent phase loads the agent. Once the archive is
  complete, and again once the bootstrap has started, it is that bootstrap with `--ledger-from
  $OUT/archive/ledger` (restore is put-if-absent, so a rerun claims nothing twice). While the destroy
  is under way it is `proof run --yes --resume ... --out <the same folder>`. The archive step writes
  `$OUT/run.json` (profile, prefix, data folder, every ledger file archived with its size); before
  `bundle destroy` it records the resource keys the destroy is for, and points at the folder from
  `~/.local/state/weather-signal/proof-dev-dev_.json` until a bootstrap with that folder's
  `--ledger-from` exits 0, the proof's own or one run by hand. While that pointer
  names another folder, a fresh run is refused and given that run's command. `--resume` refuses a
  folder without `run.json`, one for another profile, prefix or data folder, one whose
  `archive/ledger` lacks a listed file, and one whose `verify.json` passed. With bundle state
  present it runs `bundle destroy` again only when this run's destroy began, its bootstrap did not,
  and every resource still deployed is one that destroy was for; otherwise it stops and prints the
  bootstrap line. With no state it finishes the Genie trash and residue wait, or skips them when
  `run.json` records the destroy finished and no `dev_` residue is left, then bootstraps with the
  folder's ledger. A state file with no resources counts as not deployed. `--ledger-from` is
  refused on any target but dev.
  The exported tables are a record, not restored: bootstrap rebuilds `signal_backtest`, and the
  score job and the agent write the live tables again from the next hour.
- `verify` (run again on its own after a stop): every phase printed `done` or `ran` and the exit was
  0; every pipeline and `signals` table answers a count, each with rows except the quarantine tables
  and the live `signal`, `recommendations` and `agent_runs`; every job exists once and the scheduled
  ones are `UNPAUSED`; the App is RUNNING, ACTIVE and SUCCEEDED, and its log (`databricks apps logs
  --tail-lines 200`) shows the active deployment's `Application startup complete` with no shutdown
  after it. An HTTP probe can't stand in: the Apps front door answers `/healthz` itself. The agent
  profile signs in as `weather-signal-agent`; the LaunchAgent's Python is in this checkout's
  `.venv-connect`, with prefix `dev_` and profile `weather-signal-agent`, and is loaded; the first scheduled `score` run after bootstrap
  ended SUCCESS (it waits up to `--wait-min`, 75 by default). Report: `verify.md` and `verify.json`.
- `verify-agent`, after the next :40: the first `agent_runs` row since bootstrap ended whose `as_of`
  hour has `signal` rows has outcome `ok`, and earlier runs (a correct `signal_missing` before the
  first score) are listed as info; with no such run yet it fails. Every `signal` row of its `as_of` has a recommendation; each recommendation's
  `signal_action` is the model's action, and any other action is a `hold` with a `downgrade_reason`.
  Report: `verify-agent.md`.

Exit codes: 0 pass, 1 a check failed or a probe did not answer, 2 refused before any write.

`$OUT/archive/` is a copy of workspace data and stays on disk, out of git (`.gitignore` holds
`agents/evidence/**/archive/` since 2026-11-19); each run's `archive.txt`, `run.json` and
`verify*.md` stay tracked. Keep the folder until the run's bootstrap has exited 0, since
`--ledger-from` and `--resume` read it.

## The UI (`ui` branch)

`setup` also creates the `app.v_ui_*` views and `app.fn_ui_*` functions every UI surface reads
(`src/weather_signal/ui/views.py`). `resources/ui.yml` adds the `ui` volume and the AI/BI dashboard
`ui_dashboard`, whose datasets read only `v_ui_*`, unqualified, with catalog and schema from the
target.

One bundle, one `dev` deployment: whichever checkout deploys `-t dev` last defines it. Until `ui`
is merged into `foundation`, a `dev` deploy from a checkout without `resources/ui.yml` deletes the
`ui` volume and the dashboard (a new deploy gives the dashboard a new URL). Deploy `dev` from the
`ui` checkout, or from `foundation` only once it contains `ui`.

The `ui_snapshot` job writes `/Volumes/<catalog>/<prefix>signals/ui/snapshot.json` at :15 each hour
(paused until bootstrap's `live` phase); the App in `app/` serves it. The App is declared in the main bundle
(`resources/app.yml`) for `dev` and `scratch`, the targets without `run_as`, which an App refuses:

```sh
databricks bundle deploy -t dev --var warehouse_id=<id>
databricks bundle run -t dev --var warehouse_id=<id> ui_app
```

Grants on the main bundle's schemas and volumes replace whatever else is there, so the App
principal's `USE_SCHEMA` on `signals` and `app` and `READ_VOLUME` on `ui` sit in the complex variables
`signals_grants`, `app_grants` and `ui_volume_grants`, which `resources/app.yml` sets per App target by reference to
`${resources.apps.ui_app.service_principal_client_id}`; no principal id is pinned. Their default
lists the runner alone, which is what `prod` gets until it carries an App. The App's `SELECT` on the
`v_ui_*` views is granted by `setup`, since the views do not exist at a fresh land's first deploy.
The Genie space is not a bundle resource: Genie refuses a space over views that do not exist,
and the first deploy comes before them. Bootstrap's `genie` phase creates it from
`genie/space.json` after `setup`, titled `<prefix>weather-signal`, and `--destroy` trashes it.

`weather-signal --schema-prefix dev_ ui-export --out <dir>` downloads that snapshot within 60 s,
refuses it unless its sha256 checks, and writes `index.html`, `static/` and `snapshot.js`; the
folder opens from `file://` with no workspace (`--from <file>` exports a local copy). It reads the
pages from this checkout's `app/static`. It writes only into an empty folder or one it made (it
leaves `.weather-signal-export` there, listing its files), refuses any folder overlapping `app/`,
a marker listing a path outside the folder, a symlink anywhere it would write and a file with a
second hard link; it writes each file to a temporary name and renames it into place, and removes
nothing. `--force` writes into a non-empty folder beside what is there, or over a marker that lists
files a newer checkout no longer has, which are left in place. It refuses a snapshot
built more than 75 min ago (the App's `MAX_AGE`) unless `--stale-ok`, and one whose `built_at`
has no offset or is more than 5 min ahead. A failure prints
`not exported: <why>` and exits 1.

`weather-signal-mcp --profile weather-signal --schema-prefix dev_ --warehouse-id <id>` (the id from
`databricks warehouses list`) is the Claude beat's local stdio MCP server: `outlook`,
`calls`, `runs`, `sources` and `status` over `fn_ui_*`, each call row with `integrity` from the
App's rule at call time. Every tool uses the credentials of `--profile`, which has no default:
the owner's `weather-signal`, or `weather-signal-reader` once the owner creates the reader.

`.claude/hooks/sql_gate.py` is the `PreToolUse` fallback for `execute_sql`: it allows only one plain
`SELECT` over `v_ui_*` and `fn_ui_*` in an app schema, with no other function, and never allows on
its own. The `|| exit 2` blocks the call when the gate cannot run at all. It is not wired in; to
wire it, add to `.claude/settings.json`:

```json
{"hooks": {"PreToolUse": [{"matcher": "mcp__databricks-sql__execute_sql",
  "hooks": [{"type": "command", "command": "uv run --quiet python .claude/hooks/sql_gate.py || { echo 'sql_gate did not run' >&2; exit 2; }"}]}]}}
```
