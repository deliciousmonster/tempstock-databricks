# weather-signal

Buy/sell/hold calls on WMT (Walmart) from US temperature, against SPY and XLP, on Databricks. Personal, non-commercial demo.

Raw responses land once, validated, as received. Each value carries the moment it became knowable,
one function decides what a decision may see, and the signal is deterministic, versioned per row and
append-only. The design, and what it does not cover, is in [docs/design.md](docs/design.md).

## Layout

- `src/weather_signal/`: the wheel. `ingest/` lands envelopes; `transform` is the pipeline's PySpark;
  `asof`, `features`, `model` and `score` make the signal; `guard/` checks the job-owned tables;
  `setup` creates them; `analysis/` holds every number the notebook shows.
- `pipelines/weather_signal.py`: the declarative pipeline, wiring only.
- `resources/`, `databricks.yml`: the bundle. `dev` prefixes every schema and job with `dev_`,
  pauses every schedule and runs the pipeline with `development: true`, so a failed update stops
  after one attempt; `prod` keeps production mode and its retries.
- `tests/`: `unit`, `contract` (recorded payloads), `spark` (local Spark 4) and `integration`
  (the `dev` target over Databricks Connect serverless).

## Commands

    uv sync --extra agent                        # without it the agent's layers skip
    uv run ruff check . && uv run ruff format --check . && uv run mypy
    uv run --extra agent pytest -q tests/unit tests/contract tests/spark tests/app tests/ui tests/process
    databricks bundle validate -t dev            # profile weather-signal
    databricks bundle deploy -t dev
    UV_PROJECT_ENVIRONMENT=.venv-connect uv sync --no-default-groups --group dev --group connect
    UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-sync pytest -q tests/integration
    uv run weather-signal backfill --plan        # prints chunks and weighted cost, sends nothing
    uv run weather-signal --schema-prefix dev_ backfill --send [--source S] [--limit N]
    uv run weather-signal --schema-prefix dev_ history   # one pass of the Yahoo histories
    uv run weather-signal --schema-prefix dev_ setup --runner <app-id> --agent <app-id>
    uv run weather-signal guard status

`backfill --send` is resumable: rerun it and it skips every chunk already in the volume, holds each
send under the minute, hour and day ceilings read from `~/.local/state/weather-signal/om-ledger.jsonl`,
and writes each call there before sending it. Each call is one attempt; a chunk that failed or came
back invalid is recorded there and tried again after the fresh ones; after three invalid bodies in a
row a chunk is held until `--retry-held` sends it again, once per run. Exit codes: 0 when nothing is
outstanding; 1 when a call failed, a body was invalid or a presence was unknown, which a later run
may clear; 65 when only held chunks remain, which no rerun clears, so a loop should stop there and
not pass `--retry-held` each time; 75 while another run holds the lock. A held chunk found on the
volume is no longer held. ERA5's last chunk
ends on a whole week, so its key changes weekly; Previous Runs' last chunk ends two days back and
changes daily (50 weighted). `history` keeps its backoff per target in
`~/.local/state/weather-signal/history.json` and checks each landed ticker's file is still in the
volume; a file from before targets lends its backoffs to every target with no state of its own yet,
and its landings, which carry no path, are fetched again. Run it at :20 until it exits 0, which it does once every ticker has landed. Both commands
take a lock beside their file and exit 75 with one line while another run holds it.

On a fresh target, run the pipeline once before `setup`: the SQL functions `setup` creates read the
pipeline's tables.

Going live (`prod` deploy, unpausing schedules) is the owner's act.

## The UI (`ui` branch)

`setup` also creates the `gold.v_ui_*` views and `gold.fn_ui_*` functions every UI surface reads
(`src/weather_signal/ui/views.py`). `resources/ui.yml` adds the `ui` volume and the AI/BI dashboard
`ui_dashboard`, whose datasets read only `v_ui_*`, unqualified, with catalog and schema from the
target.

One bundle, one `dev` deployment: whichever checkout deploys `-t dev` last defines it. Until `ui`
is merged into `foundation`, a `dev` deploy from a checkout without `resources/ui.yml` deletes the
`ui` volume and the dashboard (a new deploy gives the dashboard a new URL). Deploy `dev` from the
`ui` checkout, or from `foundation` only once it contains `ui`.

The `ui_snapshot` job writes `/Volumes/<catalog>/<prefix>gold/ui/snapshot.json` at :15 each hour
(paused in `dev`); the App in `app/` serves it. The App is a bundle of its own with no `run_as`:

```sh
databricks bundle deploy -t dev                                  # main bundle first
(cd app && databricks bundle deploy -t dev && databricks bundle run -t dev ui_app)
```

Grants on the main bundle's schemas and volumes replace whatever else is there, so the App
principal's `USE_SCHEMA` on `gold` and `READ_VOLUME` on `ui` are in the main bundle, in the complex
variables `gold_grants` and `ui_volume_grants`. Their default lists the runner alone; `dev` adds
its App (`ui_app_dev`). A new target's first App deploy creates the principal and grants it itself;
add its entry to that target's two variables, then deploy the main bundle again, or the next main
deploy removes them. `prod` lists the runner alone, and `app/databricks.yml` has no `prod`
target, until the owner creates the prod App. Creating the prod App: uncomment the `prod` target
kept at the end of `app/databricks.yml` and deploy it; declare a `ui_app_prod` variable in
`resources/ui.yml` set to the new App's principal, and add `{principal: "${var.ui_app_prod}"}`
entries (`USE_SCHEMA`, `READ_VOLUME`) to `targets.prod.variables` for both grant lists; then deploy
the main bundle to prod. Until then only `-t dev` validates for the App bundle. `test_app_grants_bundle.py` fails while an App target lacks its principal in those lists.
The Genie space `ui_genie` is inline in
`resources/ui.yml` because a `file_path` space is not interpolated; `genie/space.json` is its
readable copy and `test_genie_space.py` keeps the two equal.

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

`weather-signal-mcp --schema-prefix dev_` is the Claude beat's local stdio MCP server: `outlook`,
`calls`, `runs`, `sources` and `status` over `fn_ui_*`, each call row with `integrity` from the
App's rule at call time. Every tool uses the credentials of `--profile`, the owner's
`weather-signal` by default; `--profile weather-signal-reader` once the owner creates the reader.

`.claude/hooks/sql_gate.py` is the `PreToolUse` fallback for `execute_sql`: it allows only one plain
`SELECT` over `v_ui_*` and `fn_ui_*` in a gold schema, with no other function, and never allows on
its own. The `|| exit 2` blocks the call when the gate cannot run at all. It is not wired in; to
wire it, add to `.claude/settings.json`:

```json
{"hooks": {"PreToolUse": [{"matcher": "mcp__databricks-sql__execute_sql",
  "hooks": [{"type": "command", "command": "uv run --quiet python .claude/hooks/sql_gate.py || { echo 'sql_gate did not run' >&2; exit 2; }"}]}]}}
```
