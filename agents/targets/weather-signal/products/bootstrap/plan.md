---
slug: bootstrap
target: weather-signal
task: design
track: products
round: 1
written: 2026-11-18
status: design, no code
repository: ~/Developer/databricks/weather-signal (read at ui 0069e0d plus its uncommitted diff, agent a30b69f, foundation-r2 bfeb2d2)
modules:
  - src/weather_signal/bootstrap/ (new; phases, preflight registry, workspace lookups, wait loops, destroy, compare)
  - src/weather_signal/cli.py (one `bootstrap` subparser registered from the new package)
  - databricks.yml, resources/ui.yml, app/databricks.yml (pinned IDs and the per-target profile removed; a `scratch` target)
  - src/weather_signal/agent/launchd.py (profile and schema prefix into the plist)
  - docs/install.md (new; owner steps and phases rendered from the registry)
python: "3.12 (requires-python >=3.12,<3.13); runs from the Databricks Connect venv"
inputs:
  - brief.md, "Mechanical recreation (owner, 2026-11-18)"
  - 'state/decisions.md: "Gateway first, direct fallback"; "Try a second principal, fall back to one"; "Managed MCP: owner enabled it"; "dbsql bound: Create the read-only principal"; the 2026-11-18 mechanical-recreation entry'
  - 'owner survey 2026-11-18 via the Lead: "Prefixes now, 2nd later (Recommended)"'
  - state/findings.md (Free Edition App daily limit, measured 2026-11-18)
  - products/gateway-probe/findings.md; evidence/2026-11-17/foundation-build/service-principals.md; evidence/2026-11-17/agent-build/identity.md; products/foundation/repro-round3.md (R3-2); products/ui/plan.md ("The reader principal", "Grants")
  - scratchpad hl-backfill2.sh, refresh-dev.sh, app-retry.sh (session 5c423971)
context_brief: none written for this slug; the Databricks APIs and CLI commands it calls are in "Platform calls"
layers:
  - name: unit
    path: "tests/unit/bootstrap/test_*.py"
  - name: integration
    path: "tests/integration/bootstrap/test_*.py"
tests:
  - {name: tests/unit/bootstrap/test_install_doc.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_no_pinned_ids.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_phase_registry.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_unknown_stops.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_backfill_loop.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_history_loop.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_app_phase.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_overrides_file.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_destroy_scope.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_preflight.py, ci: [linux]}
  - {name: tests/unit/bootstrap/test_compare.py, ci: [linux]}
  - {name: tests/unit/agent/test_launchd_plist.py, ci: [linux]}
  - {name: tests/integration/bootstrap/test_lookups_live.py, ci: [macos-local]}
  - {name: tests/integration/bootstrap/test_bundle_vars_live.py, ci: [macos-local]}
---

# weather-signal bootstrap: the project recreated from the folder alone

On 2026-11-18 the answer to the owner's question was no. The code sits on five branches, the order of
work is prose, two loops live in a scratchpad under `/private/tmp`, about a dozen setup acts were
done by hand and recorded only in the crew's notes, and four workspace IDs are pinned in YAML. This
plan closes each gap with one command, `weather-signal bootstrap`, and one document,
`docs/install.md`, which a test keeps equal to what the command checks.

## The invariant

A workspace the owner has signed up for, and a Mac carrying the owner-only prerequisites
`install.md` lists, reach the state dev is in today by running
`weather-signal bootstrap --profile <p> --target <t>` until it exits 0, with no other command and no
judgement. Every phase decides whether it is done by asking the workspace, never a local record, so
a rerun after any failure resumes where the workspace stands. A probe that cannot answer stops the
run; it never creates, deletes or starts anything.

The code breaks this today in these places, each read from the source at the commits above:

| Where | What breaks it |
|---|---|
| branches `foundation`, `foundation-r2`, `ui`, `agent` | no single checkout holds the project; `main` is the empty commit `cec6c55` |
| `README.md` "Commands" and "The UI" | the order of work and the two-pass App grant are prose |
| scratchpad `hl-backfill2.sh`, `refresh-dev.sh`, `app-retry.sh` | the backfill, refresh and App-start loops, with dev's pipeline ID `0e6763d6-...` and job IDs `108295920566839`, `775942202350103` |
| `databricks.yml` `runner` default `1b895fd1-...` | the runner's application ID |
| `resources/ui.yml` `ui_app_dev` `3d1e2e09-...`, `warehouse_id` `5614ef5d495acf76`; `app/databricks.yml` `warehouse_id` | the dev App's principal and this workspace's warehouse |
| `databricks.yml`, `app/databricks.yml` `workspace.profile: weather-signal` per target | the owner's profile name, so a second workspace cannot be reached |
| `cli.py` `setup --runner --agent` | the principals' IDs typed by hand |
| `agent/launchd.py` `PROFILES`, `GATEWAY_PROFILE`, `environment()` | profile names fixed to this Mac's; no `WEATHER_SIGNAL_SCHEMA_PREFIX`, so the installed agent reads the unprefixed (prod) names, read from `config.Names.from_env` |
| `docs/agent.md`, "The agent principal" | tells the owner to use the account console, which Free Edition does not offer ("No access to the account console or account-level APIs", Free Edition limitations page, read 2026-11-18) |

## Branches

Measured on 2026-11-18 with `git merge-base --is-ancestor` and `git merge-tree --write-tree`:
`main` is an ancestor of `foundation`, `foundation` of `foundation-r2` and of `ui`; `ui` lacks two
commits of `foundation-r2` (`c502edf`, `bfeb2d2`) and merges with it cleanly; `agent` forks at
`6ff283f` and conflicts with `ui` only in `uv.lock`. `pyproject.toml` auto-merges, keeping
`mlflow-skinny>=2.16` in the core list and `>=3.14.0` in the `agent` extra.

The merge order, done by the Lead, each step followed by the full suite and the gates on `main`:

1. `ui` commits its uncommitted change first (four files, `v_ui_backtest` in the App bundle and
   views; the UI lane's, not this plan's). Nothing below starts on a dirty `.worktrees/ui`.
2. `main` fast-forwards to `foundation` (`c46d2e0`).
3. `main` fast-forwards to `foundation-r2` (`bfeb2d2`, or its head when its lane closes).
4. `ui` merges into `main` with a merge commit (clean, measured on the trees above).
5. `agent` is rebased onto `main` by its own lane after its review and foundation changes 10 to 12,
   which `state.md` says it still needs; `uv.lock` is regenerated with `uv lock` at the pinned uv,
   never hand-merged. Then `main` fast-forwards to it. Until this step, `bootstrap`'s `agent`
   phase is built against the rebased branch and lands with it.
6. `bootstrap` is cut from `main` in `.worktrees/bootstrap`.

Deleted after, with `git branch -d` only, which refuses an unmerged branch: `foundation`,
`foundation-r2`, `ui`, `agent`, and their worktrees with `git worktree remove` (`.worktrees/ui`,
`.worktrees/agent`, `.worktrees/foundation-r2`, `~/Developer/databricks/weather-signal-foundation`).
The last one holds the live backfill chain 2 (PID 34617, `state.md`) and its `.venv-connect`; it is
removed only after `ps -p 34617` shows the process gone and `git status` is clean. The README's rule
"deploy dev only from the ui checkout" goes in the same commit as step 4; dev then deploys from
`main`.

## `weather-signal bootstrap`

```
weather-signal bootstrap --profile <p> --target dev|scratch [--schema-prefix tN_] [--catalog workspace]
                         [--warehouse-name <name>] [--from <phase>] [--only <phase>]
                         [--skip-app] [--no-wait] [--passes 6] [--history-deadline 72h]
                         [--issue-secret agent|reader] [--compare-with dev_ --cutoff <date>]
weather-signal bootstrap --profile <p> --target scratch --schema-prefix tN_ --destroy --yes
```

- `--profile` is required. Every Databricks call, the bundle commands, Databricks Connect and the
  installed agent take it; nothing reads `DATABRICKS_*` from the environment or assumes a host. The
  bundle targets lose `workspace.profile`, and `bootstrap` passes `--profile` to each `databricks
  bundle` command (expected to work; `test_bundle_vars_live.py` proves it, below).
- `--target dev` uses prefix `dev_`. `--target scratch` requires `--schema-prefix` matching
  `^t[0-9]{1,3}_$`. `prod` is refused with `refused: prod is the owner's go-live; bootstrap builds dev
  and scratch only`, since a prod deploy runs unpaused schedules.
- `--catalog` defaults to `workspace`; preflight checks it exists on the profile's workspace, so a
  second workspace with another default catalog is named, not assumed. Free Edition's default catalog
  is `workspace` here (measured, `knowledge/workspace-weather-signal.md`); on another account it is
  unverified.
- Exit codes: 0 every phase done; 1 a phase failed or a probe could not answer, and a rerun may clear
  it; 2 an owner step is missing (preflight printed its instruction) or a usage error; 65 the
  backfill holds chunks only `--retry-held` can send; 75 another `bootstrap` or sender holds the lock,
  or `--no-wait` met a wait (quota, App limit, the next :20).
- One flock per target and prefix, `bootstrap-<prefix>.lock`, from the existing `ingest.lock`
  pattern; the backfill and history commands keep their own locks inside it.
- Each phase appends one line to `~/.local/state/weather-signal/bootstrap-<prefix>.jsonl` (start,
  end, outcome). The file is history only and is never read to skip a phase.

### Phases

Each phase is a pair of functions taking a context (profile, names, workspace client, clock, sleep,
runner of subprocesses) as an argument: `done(ctx) -> Done | NotDone | Unknown` and `run(ctx)`. The
driver runs `done`; on `NotDone` it runs `run`, then `done` again, and a phase whose second `done`
is not `Done` fails with exit 1. `Unknown` at either point stops the run with exit 1 and names the
probe. Phases run in this order:

1. **preflight.** Runs every owner check in "Hand steps" and every machine check: `databricks
   version`, `uv --version`, the Connect venv, a clean tree on `main` (`git status --porcelain`
   empty, `git rev-parse --abbrev-ref HEAD` is `main`; `--allow-dirty` for a lane), the catalog, the
   App count, and for `scratch` that no other `t*_` prefix's schemas exist. A missing hard step
   prints its instruction and exits 2. It writes nothing.
2. **bundle.** Code-able steps first: look up or create the runner and agent principals by display
   name and their two entitlements; create the target's secret scope through the bundle and put
   `alphavantage-api-key` from the key file over stdin when absent; resolve the warehouse ID; write
   `.databricks/bundle/<target>/variable-overrides.json` (git-ignored already) atomically with the
   grant lists for the principals known so far. Then `databricks bundle deploy`. Done when `databricks
   bundle summary -o json` lists the pipeline and the four jobs with IDs and the deploy exited 0.
   A rerun redeploys; the bundle reconciles.
3. **pipeline.** Done when the tables `setup`'s functions read exist (`gold.forecast_index`,
   `silver.prices_daily`, `gold.signal`). Run: `pipelines start-update` on the ID from the bundle
   summary, poll every 30 s to a terminal state with a 40 min bound (refresh-dev.sh's loop).
4. **setup.** Always runs, since `setup.run` is a reconcile under guard acts and `setup.grants` are
   idempotent `GRANT`s; the runner and agent IDs come from the lookup in phase 2, so `--runner` and
   `--agent` remain only as overrides. An open incident raises `RepairRefused`; the phase prints the
   `guard repair` line and exits 1. Done when every spec table has a guard row and the `v_ui_*`
   views exist.
5. **app** (skipped by `--skip-app`). `app/` bundle deploy with the warehouse ID and the App name
   `<app_prefix>weather-signal-ui`, where `app_prefix` is the schema prefix with `_` as `-` (`dev-`,
   `t1-`; App names take no underscore). Read the App's `service_principal_client_id` with `apps
   get`, rewrite the overrides file with the App's grant entries, redeploy the main bundle (the
   second pass the README describes), then `bundle run ui_app`. A refusal carrying "free daily limit"
   waits 30 min and retries up to 20 times (app-retry.sh), or exits 75 under `--no-wait`. Done when
   `apps get` shows `app_status` RUNNING, the active deployment SUCCEEDED, and `SHOW GRANTS` on the
   gold schema lists the App principal.
6. **backfill.** The loop below, until the backfill exits 0.
7. **history.** The loop below, until `history` exits 0.
8. **refresh** (pipeline, score and snapshot). Runs the jobs from the bundle summary in order:
   `ingest` once (one Alpha Vantage call under the volume ledger, and the current forecast), `score`
   (its `refresh` task updates the pipeline), `backtest`, `ui_snapshot`. Done when `gold.signal`
   has rows for the latest `as_of`, `gold.signal_backtest` is not empty, and `snapshot.json` in the
   `ui` volume was built under 75 min ago. Score is not rerun when a signal row exists for the current
   hour, so a resume never doubles an hour.
9. **agent.** Creates the relayed provider service `workspace.default.weather_signal_agent` when
   absent (the REST call the gateway probe measured), then on `--target dev` runs
   `python -m weather_signal.agent install --profile <p> --schema-prefix <prefix> --yes`. On
   `scratch` it never installs, since the launchd label is one per Mac and would repoint the dev
   agent; it runs `agent run --dry-run --as-of <last HH:30Z>` instead. Done on dev when the plist on
   disk equals the rendered one and `launchctl print gui/$(id -u)/dev.weather-signal.agent` exits 0.
10. **verify.** Reads, writes nothing: no open guard incident (`guard status`), each table in the
    comparison list below non-empty, the dashboard and Genie space present in the bundle summary, the
    App RUNNING unless skipped, the snapshot fresh. With `--compare-with`, runs the comparison. Prints
    the App URL and the one browser step left to the owner (consent).

`--from` and `--only` exist for an operator who knows what a rerun would do anyway; neither is
needed to resume.

### The loops absorbed from the scratchpad

`bootstrap/loops.py` takes the command, the clock and `sleep` as arguments, so the units drive it
with a fake clock.

**Backfill** (from `hl-backfill2.sh`, with the README's exit codes). Before each pass it prints the
outstanding weighted cost (`backfill.plan` minus landed) and the earliest send time from
`Ledger.earliest_send`, so an operator sees a quota wait coming. Then `backfill --send` in-process:

| Exit | Meaning (README) | Loop does |
|---|---|---|
| 0 | nothing outstanding | phase done |
| 1 | a call failed, a body was invalid or a presence unknown | sleep 600 s, next pass; after `--passes` (6, the script's bound) exit 1 |
| 65 | only held chunks remain | exit 65 printing `weather-signal --profile <p> --schema-prefix <prefix> backfill --send --retry-held`, once; never passed automatically |
| 75 | another sender holds the lock | exit 75 |

The ceilings are waited out inside `Driver.run`, which sleeps to the next minute, hour or 00:00 UTC
window. With `--no-wait`, the loop exits 75 when the next send is more than 5 min away, so a
scheduled rerun resumes. Dev's load spent 6,948 weighted on 2026-11-17 and 6,984 on 2026-11-18 with
about 5,650 left (`state.md`, measured), so a full backfill runs about three days of quota. The
ledger stays one file per Mac, since Open-Meteo's limit is per caller, not per prefix.

**History** (the README's ":20 until exit 0"). Run `history`; on 0 the phase is done; on 1 sleep to
the next :20 UTC and rerun; past `--history-deadline` (72 h) exit 1 with the per-ticker summary; 75
exits 75. Backoff state stays per target in `history.json`, as the command keeps it.

**Pipeline poll** (from `refresh-dev.sh`): every 30 s to COMPLETED, FAILED or CANCELED, bounded at
40 min; only COMPLETED passes. **Job runs**: `jobs run-now --timeout 40m`, passing only on result
state SUCCESS.

## Failure semantics

| Probe or act | Yes | No | Unknown (error, timeout, permission) |
|---|---|---|---|
| owner check (each, "Hand steps") | continue | print its instruction, exit 2 (soft checks: warn, continue) | exit 1 naming the check; never treated as no |
| clean tree on `main` | continue | exit 2: deploying another checkout can delete resources it lacks (README, measured with the dashboard) | exit 1 |
| another `t*_` prefix alive (scratch) | exit 2 naming it and the `--destroy` line | continue | exit 1 |
| App count below 3 when the App is absent | continue | exit 2: Free Edition allows "Up to 3 Databricks Apps per account" (limitations page) | exit 1 |
| principal by display name | use its application ID | create it, set `databricks-sql-access` and `workspace-access`, then look up again; a second miss is exit 1 | exit 1; no create, since a second principal of the same name breaks every later lookup |
| two principals of that name | n/a | n/a | exit 1 naming both IDs; the owner deletes one |
| secret key present in scope | skip | put from the key file over stdin | exit 1; no put |
| warehouse | exactly one, or one named `--warehouse-name`: use it | none: exit 2 with the warehouse instruction; never create (Free Edition allows "One SQL warehouse", limitations page) | exit 1 |
| several warehouses, no name given | n/a | n/a | exit 2 asking for `--warehouse-name` |
| overrides file write | written to a temp name, renamed into place | n/a | rename fails: exit 1, old file intact |
| bundle deploy | continue | exit 1 with the CLI's last lines | exit 1 |
| pipeline update | COMPLETED | FAILED or CANCELED: exit 1 with the update ID | 40 min bound or poll error: exit 1; the update is not cancelled |
| `setup` | continue | `RepairRefused`: print the repair line, exit 1 | exit 1 |
| App start | RUNNING | "free daily limit": wait and retry, or 75 | other refusal or bound: exit 1 |
| App principal ID | write the grant entries | App absent after deploy: exit 1 | exit 1; overrides file untouched |
| backfill, history | as the loop tables | | |
| signal row for current hour | skip `score` | run it | exit 1; never run `score` blind |
| provider service by name | skip | create (relayed) | exit 1; no create |
| launchd job | plist equal: skip | write and bootstrap via `install --yes` | exit 1 |
| destroy: prefix | matches `^t[0-9]{1,3}_$` | refuse, exit 2 | n/a |
| destroy: residual schema listing | drop only the four exact names found twice | nothing to drop | exit 1; nothing dropped |

## Hand steps

Every act taken by hand so far, from `decisions.md`, `findings.md`, the gateway probe, the foundation
and UI evidence and the scratchpad, sorted into what becomes code and what only the owner can do.

### Steps that become code

| Step | Taken by hand when | Becomes | Evidence it works on Free Edition |
|---|---|---|---|
| Principals `weather-signal-runner`, `weather-signal-agent` | 2026-11-17, foundation build | phase 2: `service-principals list --filter`, `create`, SCIM `PATCH` for the two entitlements | measured: `foundation-build/service-principals.md`; create and entitlements, `foundation/repro-round3.md` R3-2 |
| Alpha Vantage key into the secret scope | 2026-11-17 | phase 2: `secrets put-secret <scope> alphavantage-api-key` with the key on stdin | stdin accepted, read from `put-secret --help` (`foundation/plan.md` r2 row); the put itself is unverified until the first scratch run |
| Warehouse ID `5614ef5d495acf76` | pinned at UI build | phase 2: `warehouses list`, by count or `--warehouse-name`; passed as `--var warehouse_id` | one warehouse per workspace, limitations page |
| Runner ID `1b895fd1-...` | pinned at foundation build | phase 2 lookup, passed as `--var runner` | as the principals |
| App principal `3d1e2e09-...` and the second main deploy | 2026-11-18, `deploy-main-dev-4-app-grants.log` | phase 5, overrides file | measured on dev, 2026-11-18 |
| `setup --runner --agent` | 2026-11-17 | phase 4 from the lookups | measured, `dev-setup-1.txt` |
| Provider service `workspace.default.weather_signal_agent` | 2026-11-17, agent build | phase 9, `POST /api/2.1/unity-catalog/model-provider-services` with `relayed` | measured, `gateway-probe/findings.md` steps 2 to 4 |
| Pipeline, job and App loops | scratchpad scripts | phases 3, 5 to 8 | measured on dev |
| launchd install | agent build | phase 9, with profile and prefix | measured by the agent build on this Mac |
| OAuth secret for the agent or reader principal | not taken; owner-gated | `--issue-secret agent|reader`: `service-principal-secrets-proxy create` piped to the keychain or to `~/.databrickscfg` without argv (`ui/plan.md` "The reader principal" design) | secret through the workspace proxy, measured R3-2. It runs only when the owner passes the flag, which names the act |

`workspace.default.claude_subscription` was the probe's own service and nothing reads it; bootstrap
does not create it.

### Steps only the owner can do

Each has a preflight check and the exact text printed when it fails. "Hard" stops with exit 2; "soft"
warns and continues.

| # | Step | Kind | Check | Printed instruction | Source |
|---|---|---|---|---|---|
| O1 | Sign up for Databricks Free Edition | hard | `databricks current-user me --profile <p> -o json` exits 0 | `Sign up at https://www.databricks.com/learn/free-edition, then run O2.` | owner's act; Free Edition auth is "email OTP, Sign in with Google, and Sign in with Microsoft" (limitations page) |
| O2 | CLI login for the profile | hard | as O1, plus `databricks auth describe --profile <p>` exits 0 | `Run: databricks auth login --host https://<your-workspace-host> --profile <p>  (a browser opens; sign in as the workspace owner).` | measured on this Mac, `workspace-weather-signal.md` |
| O3 | Alpha Vantage key file | hard | `~/.config/alphavantage/API_KEY` exists, is non-empty and has mode 600 (`stat -f %Lp`); the key is never read into argv | `Get a free key at https://www.alphavantage.co/support/#api-key and save it: umask 077; pbpaste > ~/.config/alphavantage/API_KEY` | decisions 2026-11-17 |
| O4 | Claude Code signed in on the subscription | hard for phase 9, soft otherwise | `claude auth status` exits 0 and names a claude.ai login | `Run: claude auth login  (the hourly agent relays your subscription through the workspace gateway).` | measured in the gateway probe; the status output's format is unverified across Claude Code versions |
| O5 | Managed MCP Servers preview | soft (only the Claude Code beat uses it) | `POST https://<host>/ai-gateway/mcp-services/system.ai.dbsql` `initialize` with the profile's token returns 200 | `Optional: as workspace admin, open Settings > Previews and turn on Managed MCP Servers.` | docs: "a workspace administrator must enable Managed MCP Servers on the workspace Previews page", no API named (managed-mcp page, read 2026-11-18); the 200 path measured, `ui/plan.md`; the status when disabled is unverified |
| O6 | App OAuth consent on first open | none possible from the CLI; printed by verify | n/a | `Open <app url> in the browser signed in as the owner and allow the requested scopes once.` | docs: "When a user first accesses an app, Databricks prompts them to grant the app permission" (Apps auth page); recorded in the record only in `brief.md`, so its occurrence here is unverified |
| O7 | Free Edition App daily limit | no preflight check (seen only on start) | phase 5's refusal text | `Free Edition stopped Apps for today ("free daily limit"). bootstrap retries every 30 min; or rerun tomorrow, it resumes at the app phase. Use --skip-app to go on without it.` | measured 2026-11-18, `findings.md`. How the owner "raised the limit" that day is not recorded; unverified, the Lead asks |
| O8 | Name the OAuth secret act for the agent principal | soft | `databricks auth describe --profile <p>-agent` exits 0 | `The agent runs as you until you run: weather-signal bootstrap --profile <p> --target dev --issue-secret agent` | decision "Try a second principal, fall back to one"; `agent-build/identity.md` |
| O9 | Access to crewkit's git source | hard for phase 9 | `git ls-remote https://github.com/deliciousmonster/crewkit.git refs/tags/v0.16.0` exits 0 | `crewkit is not reachable: make the repository public (decided, the act is yours) or log in with gh auth login.` | `pyproject.toml` `[tool.uv.sources]` on `agent`; decisions "Make crewkit public" |
| O10 | A Mac that does not sleep | none (stated) | n/a | printed once by verify on dev | owner, decisions 2026-11-17 |

Out of the list on purpose: revoking the `users` group's `CREATE` on `workspace.default` and
`account users`' grants on `system.ai`. They are platform defaults the owner may change, dev runs
with them in place, and recreating dev does not require touching them (`ui/plan.md` "Grants").

### One gap the record cannot close

No code in the repository sets the `champion` alias on `gold.cdw_signal` (grep of `src/` and
`notebooks/` at `ui` 0069e0d), and `jobs.champion` scores `AlwaysHold` when it is absent. Whether dev
has a champion is not in the record. The Lead checks with
`databricks registered-models get workspace.dev_gold.cdw_signal --include-aliases --profile weather-signal`.
If it has one, its registration was a hand step and becomes a phase between `setup` and `refresh`
before this plan is built; if not, dev's outlook holds are the AlwaysHold model, which the analysis
note should say.

## Pinned IDs

Removed, each replaced by a lookup `bootstrap` makes and passes as a bundle variable:

- `databricks.yml` `runner`: no default; `bootstrap` passes it. An owner deploying by hand runs
  `weather-signal bootstrap ... --only bundle`.
- `resources/ui.yml` `warehouse_id` and `app/databricks.yml` `warehouse_id`: no default.
- `resources/ui.yml` `ui_app_dev` and the `dev` target's grant lists: removed. `gold_grants` and
  `ui_volume_grants` come from the overrides file, which the bundle docs support for complex
  variables ("You can also define complex variables in the variable-overrides.json file", variables
  page, read 2026-11-18).
- `workspace.profile` in both bundles' targets: removed; `--profile` on each command.
- The `scratch` target: `schema_prefix` from `--var`, `secret_scope` `weather-signal-${var.schema_prefix}`,
  root path `.../${bundle.name}/scratch-${var.schema_prefix}`.

The bundle's own `lookup: warehouse:` and `lookup: service_principal:` exist (variables page) and
were considered. They need a name fixed in YAML, and the starter warehouse's name on a second account
is unverified, so the lookup lives in Python, where the count rule above can run. Whether
`${var.*}` interpolates in `workspace.root_path` is unverified (the page shows no example);
`test_bundle_vars_live.py` checks it, and the fallback is one target per prefix generated into the
overrides directory.

`test_no_pinned_ids.py` scans every tracked file outside `tests/fixtures/` and `uv.lock` for a UUID
or a 16-hex warehouse ID in YAML and Python and fails on any.

## Docs

`docs/install.md` holds, in order: what the owner needs (O1 to O10, each with its check and the
instruction), the two commands that build the Connect venv and run `bootstrap`, what each phase does
and how long the quota makes it take, the exit codes, `--destroy`, and what `bootstrap` does not do.
The owner-step table and the phase list sit between `<!-- generated: bootstrap.steps -->` markers and
are rendered from `bootstrap/steps.py`, the same registry preflight runs:

```
UV_PROJECT_ENVIRONMENT=.venv-connect uv sync --no-default-groups --group dev --group connect --extra agent
.venv-connect/bin/weather-signal bootstrap --profile <p> --target dev
```

`weather-signal bootstrap --print-install` prints the rendered blocks. `test_install_doc.py` renders
the registry and fails when the text between the markers differs, when a step's check command or
instruction is missing from the file, or when a phase in `PHASES` has no heading. Editing a step in
code without the doc, or the doc without the code, turns it red. `docs/agent.md`'s owner step is
replaced by a pointer to O8, which drops the account-console instruction.

## Iterations and acceptance

The owner ruled "Prefixes now, 2nd later (Recommended)" on 2026-11-18.

**Iterations in this workspace.** Each runs as
`weather-signal bootstrap --profile weather-signal --target scratch --schema-prefix tN_`, then verify
with `--compare-with dev_ --cutoff <D>`, then
`weather-signal bootstrap --profile weather-signal --target scratch --schema-prefix tN_ --destroy --yes`.
Only one throwaway prefix is alive at a time (preflight refuses a second), which keeps the local
bundle cache and the App count simple. The operator who runs it reads `install.md` and the command's
output only.

`--destroy` removes exactly what carries the prefix:
- the main bundle's resources for that prefix, by `bundle destroy` on the `scratch` target: schemas
  `tN_bronze`, `tN_silver`, `tN_gold`, `tN_ops` with their tables, views, functions, volumes and the
  registered model; the jobs and pipeline named `tN_weather-signal*`; the dashboard and Genie space
  titled `tN_weather-signal`; the secret scope `weather-signal-tN_`; the bundle's workspace folder;
- the App bundle's resources: the App `tN-weather-signal-ui`, whose principal the platform deletes
  with it ("When you delete the app, Databricks deletes the service principal", Apps auth page);
- what `bundle destroy` leaves: it lists schemas again, and drops with `CASCADE` only those four exact
  names, after a second listing confirms each;
- the overrides file it wrote for that target.

It refuses an empty prefix, `dev_`, and any prefix not matching `^t[0-9]{1,3}_$`, before any call. It
never touches the runner, agent or reader principals, the provider services in `workspace.default`,
the MLflow experiment `/Shared/weather-signal-agent`, the warehouse, or the Mac's Open-Meteo ledger,
which records quota really spent. `history.json`'s entry for the prefix stays; a new iteration takes
a new prefix.

**The App cap.** Free Edition allows three Apps per account and stopped this one's for a day on
2026-11-18. Each iteration's App is its own, named `tN-weather-signal-ui`, so dev's App and one
throwaway App make two. Iterations that change nothing the App reads run with `--skip-app`; the App
phase runs on the first iteration and on the one before the final acceptance. What counts toward the
daily limit (creates, starts or deploys) is unverified.

**What an iteration costs.** About three days of Open-Meteo quota for the full backfill (dev's
measured spend), during which dev's daily resume competes for the same quota; so the first iteration
starts after dev's backfill is done. Serverless compute for a second copy may meet the Free Edition
quota, after which "your workspace's compute resources will be shut down and unavailable for the
rest of the day" (limitations page); that would stop dev too. One Alpha Vantage call per run of
`ingest`.

**The comparison.** `bootstrap --compare-with dev_ --cutoff D` reads both prefixes over Connect and
exits 1 on a mismatch:
- equal counts for rows dated at or before `D`: `silver.metros`, `silver.sessions`,
  `silver.weather_observed_daily`, `gold.temp_index_daily`, `gold.normals`, `silver.prices_daily`,
  and `gold.signal_backtest` (deterministic over history for a given champion state);
- reported, not compared: forecast tables, since dev's ingest-landed forecasts add rows a fresh copy
  lacks and the Previous Runs tail changes daily; `gold.signal`, `recommendations` and `agent_runs`
  (dev keeps 2014 test rows by decision); `ops.*` and the event log.

The build's first step reads each table's date column at the merged head and fixes the SQL; this
plan names the rule, not the columns.

**Final acceptance, later, on a second workspace.** The owner signs up for a second Free Edition
account, runs O1 to O9 from `install.md`, and runs `bootstrap --profile <second> --target dev`. It
exercises what the in-workspace prefixes cannot: every create branch (principals, the provider
service, the secret scope, the App's first principal), the owner steps O1, O2, O5 and O6 on a fresh
workspace, its catalog and its starter warehouse's name, and the absence of anything this workspace
carries by history. It shares this Mac's Open-Meteo quota, since the ledger counts per caller. It is
not torn down by `--destroy`, which refuses `dev_`; deleting the account is the owner's.

## Platform calls

`databricks current-user me`, `auth describe`, `version`; `service-principals list|create` and the
SCIM `PATCH` for entitlements; `service-principal-secrets-proxy create` (only under
`--issue-secret`); `secrets list-secrets|put-secret`; `warehouses list`; `catalogs get`;
`schemas list`; `apps list|get`; `bundle deploy|summary|run|destroy`; `pipelines start-update|get-update`;
`jobs run-now`; `api post /api/2.1/unity-catalog/model-provider-services` and its GET;
`registered-models get`; Databricks Connect `SHOW GRANTS`, `SHOW TABLES`, `count(*)`, `DROP SCHEMA ...
CASCADE` (destroy only); `launchctl print|bootout|bootstrap`. The shape of `bundle summary -o json`
is read from the CLI, not documented here; `test_bundle_vars_live.py` pins it.

## Alternatives

- **Do less: a shell script in `scripts/`** composing today's commands. It is what the scratchpad
  loops were; it cannot tell unknown from no, and no unit test reaches it. Rejected.
- **The bundle's `lookup:` for every ID.** Covers the warehouse and principals by fixed name, not the
  App's principal or the provider service, and puts this workspace's warehouse name in YAML. Kept as
  the fallback if the Python lookup meets a problem the build finds.
- **Terraform's Databricks provider for principals and provider services.** A second toolchain for
  three objects the CLI and one REST call create. Rejected.
- **A local state file to resume from.** It can disagree with the workspace after a hand fix or a
  teardown. Rejected; each phase asks the workspace.
- **Copying dev's landed volume into a prefix** to skip the three-day backfill. It would not test
  recreation from scratch. Rejected for acceptance; an operator may still do it by hand for a quick
  iteration, outside `bootstrap`.

## What this does not do

- It does not take anything live: no prod deploy, no unpaused schedule. Those are the owner's.
- It issues no OAuth secret unless the owner passes `--issue-secret`.
- It does not enable the MCP preview, sign anyone up, consent to the App, or raise a limit.
- It does not revoke the `users` or `account users` grants.
- It does not create the reader principal's Claude Code wiring (`tools/reader-token`, `.mcp.json`);
  they are not built yet.
- It does not decide the champion model; it flags the gap above.
- It does not run the second-workspace acceptance; that waits on the owner's sign-up.
- It does not delete the shared principals, provider services or experiment, and `--destroy` touches
  only a `tN_` prefix.

## Design note (for docs/design.md)

`bootstrap` builds a target from the repository: each phase asks the workspace whether it is done,
does its work if not and asks again, and stops when it cannot tell. The owner's own steps are
listed in `install.md`, which a test renders from the list `bootstrap` checks. Throwaway copies run
under a `tN_` prefix and are removed with `--destroy`, which touches nothing else.

## Tests

| Test | Layer | CI | Mechanism | Fails on base because |
|---|---|---|---|---|
| `test_install_doc.py` | unit | linux | renders `steps.OWNER_STEPS` and `PHASES`, compares with the marked blocks of `docs/install.md` | no doc, no registry |
| `test_no_pinned_ids.py` | unit | linux | tracked YAML and Python scanned for UUIDs and warehouse IDs | `1b895fd1-...`, `3d1e2e09-...`, `5614ef5d495acf76` |
| `test_phase_registry.py` | unit | linux | order equals the ten names; each phase has `done` and `run`; a phase whose second `done` is not `Done` fails the run | no registry |
| `test_unknown_stops.py` | unit | linux | every lookup raising: no create, put, deploy, drop or start is called (spies assert zero calls), exit 1 | no bootstrap |
| `test_backfill_loop.py` | unit | linux | fake sender returning 1,1,0; 65; 75; six 1s; fake clock with a quota wait under `--no-wait` | loops live in a script |
| `test_history_loop.py` | unit | linux | next :20 from several clocks; the 72 h deadline; 75 | as above |
| `test_app_phase.py` | unit | linux | "free daily limit" text retries 20 times at 30 min; `--no-wait` exits 75; `--skip-app` calls nothing | app-retry.sh |
| `test_overrides_file.py` | unit | linux | temp file then rename; a rename failure leaves the old file; runner and App entries | no file |
| `test_destroy_scope.py` | unit | linux | `""`, `dev_`, `prod`, `t1`, `x1_` refused before any call; a listing error drops nothing; only the four exact names are dropped | no destroy |
| `test_preflight.py` | unit | linux | each owner check fed exit 0, nonzero and a raised error gives pass, its exact instruction, or exit 1 | no preflight |
| `test_compare.py` | unit | linux | equal, unequal and missing tables over fixture counts | no compare |
| `test_launchd_plist.py` (changed) | unit | linux | seven names, with `WEATHER_SIGNAL_SCHEMA_PREFIX`; profile any configured name | six names, fixed profiles |
| `test_lookups_live.py` | integration | macos-local | on dev, read-only: the warehouse, both principals, the App principal, the bundle summary IDs equal what dev shows | no lookups |
| `test_bundle_vars_live.py` | integration | macos-local | `bundle validate --profile weather-signal -t scratch --var schema_prefix=t9_` resolves the prefix in the root path and names; `bundle summary -o json` has the fields used | no scratch target |

The acceptance run is not a pytest test; it is the commands below, run by the Lead with the
owner's go-ahead, since it spends quota for days.

## Verification, as commands

```sh
cd ~/Developer/databricks/weather-signal/.worktrees/bootstrap
uv run pytest -q tests/unit/bootstrap tests/unit/agent/test_launchd_plist.py
uv run ruff check . && uv run ruff format --check . && uv run mypy
UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-sync pytest -q tests/integration/bootstrap
uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir . --base main
uv run --project ~/Developer/crews/developercrew developer gates test-layers --repo . --base main \
  --plan ~/Developer/databricks/agents/targets/weather-signal/products/bootstrap/plan.md
# preflight alone, on dev: writes nothing
.venv-connect/bin/weather-signal bootstrap --profile weather-signal --target dev --only preflight
# rerun on dev: every phase reports done, nothing created
.venv-connect/bin/weather-signal bootstrap --profile weather-signal --target dev
# iteration t1, after dev's backfill is done
.venv-connect/bin/weather-signal bootstrap --profile weather-signal --target scratch --schema-prefix t1_
.venv-connect/bin/weather-signal bootstrap --profile weather-signal --target scratch --schema-prefix t1_ --only verify --compare-with dev_ --cutoff <D>
.venv-connect/bin/weather-signal bootstrap --profile weather-signal --target scratch --schema-prefix t1_ --destroy --yes
databricks schemas list workspace --profile weather-signal -o json   # no t1_ schema
databricks apps list --profile weather-signal -o json                 # no t1- App
```

The dev rerun is the control: on dev every phase's `done` must answer `Done` and the run must make no
create, put, start or drop (the phase log lists none).
