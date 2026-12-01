# TempStock rename on dev, 2026-12-01 10:15 am to noon MST

Owner's survey answer (2026-12-01): "Rename all to TempStock" ("Jobs, pipeline, Genie space,
experiments and tags become TempStock; the App's rename changes its URL, so the deck and docs links
update too"). Branch `worktree-agent-a486ba2b933893986` from main at 3d310ec; commit e084846 and
this evidence. Not merged, not pushed; prod untouched. "Measured" means a CLI, SDK or HTTP answer
in this lane; "read" means taken from code or docs.

## The scheme

| Object | Was (dev) | Is (dev) | prod | scratch |
|---|---|---|---|---|
| jobs | `dev_weather-signal-score` | `dev_TempStock score` | `TempStock score` | `t9_TempStock score` |
| ui_snapshot job | `dev_weather-signal-ui-snapshot` | `dev_TempStock UI snapshot` | | |
| pipeline | `dev_weather-signal` | `dev_TempStock pipeline` | `TempStock pipeline` | `t9_TempStock pipeline` |
| App | `dev-weather-signal-ui` | `dev-tempstock` | `tempstock` | `t9-tempstock` |
| Genie space | `dev_weather-signal` | `TempStock` | `TempStock (prod)` | `t9_TempStock` |
| experiments | `.../dev/agent-experiment`, `train-experiment` | `.../dev/TempStock agent`, `TempStock train` | under prod's root | under scratch's root |
| `project` tag | `weather-signal` | `TempStock` | same | same |

Why this reads best in the Jobs list: the product name as the dashboard spells it, then the task in
a plain word, so the five jobs and the pipeline sort together and read as one product. Jobs and the
pipeline keep the `dev_`/`tN_` schema prefix because the proof's destroy guard
(`proof_checks.destroy_refusals`) admits a job, pipeline or App only by that prefix, and the
schedules code finds jobs by it; dev is told apart from prod by the prefix, as its schemas are. The
dashboard and the Genie space are what a viewer opens, so both take the target's `dashboard_name`
(bare `TempStock` on dev, `TempStock (prod)`, `tN_TempStock`), the pattern the dashboard already
had. An App name takes only lowercase, digits and `-` and is the URL's first label, so the App is
`tempstock` under the `dev-`/`tN-` App prefix.

Code that finds objects by name now goes through `Scope`: `PRODUCT`, `APP`, `app_name`,
`dashboard_name` and a new `job_name`. `app_check.DEV_APP` is `Scope(...).app_name`, the Genie title
is `dashboard_name`, verify's score lookup is `job_name("score")`, and `schedules.JOB_NAME` reads a
name with spaces. The App's page title and h1, the FastAPI title, the App description, the Genie
description and its first instruction line say TempStock.

Kept as `weather-signal` (each is a lookup key or a path): the bundle `name` (bundle root
`.bundle/weather-signal/dev`), the Python package and console scripts, schemas, secret scopes, the
launchd label and log folders, the CLI profile names, and the three service principals.

### Service principals: not renamed

`databricks.yml` finds the runner, agent and reader by display name (`lookup: {service_principal:
weather-signal-runner}`), and bootstrap creates a principal by that name when the lookup misses
(read). The Mac's CLI profiles (`weather-signal`, `weather-signal-agent`) and the reader's keychain
entry hold application ids and secrets, not display names (read from `~/.databrickscfg` key names
and `deploy/reader.py`), so they would survive. Main's bundle and bootstrap would not: a rename
before main's lookups change makes main's next deploy fail its lookup, and main's next bootstrap
create a second `weather-signal-runner`. A display name shows in the UI only as a job's "Run as"
and in grants. A safe sequence, if the owner wants it: one commit changing the three `lookup`
names, bootstrap's creation names and verify's, merged to main; then
`databricks service-principals patch <id>` on each display name; then a deploy from main, whose
plan should show only the backtest job's `run_as` unchanged by id. Not done here.

## Deploy (measured)

- Before, 10:25 am: jobs `dev_weather-signal-{score,backtest,ui-snapshot,ingest,train}` (four
  UNPAUSED, backtest unscheduled, tag `project=weather-signal`), pipeline `dev_weather-signal`, App
  `dev-weather-signal-ui` RUNNING/ACTIVE at
  https://dev-weather-signal-ui-7474649871717555.aws.databricksapps.com with principal
  `4288ae66-...`, Genie `dev_weather-signal` 01f1e85e.... SELECT on the eight views: the reader
  (`3a05c6c9-...`) and the old App principal.
- `bundle validate -t dev`: OK. `bundle plan` with wheel tag 17e349573bba (`wheel.tag`, after the
  commit), warehouse 5614ef5d495acf76, `schedule_pause=UNPAUSED`: 1 add, 12 change, 1 delete. The
  only recreate was `apps.ui_app`; the five jobs, the pipeline and both experiments were updates.
- Waited for the 10:40 agent hour to finish (its app check at 10:48:00: `dev-weather-signal-ui
  compute ACTIVE, deployed`), then `bundle deploy -t dev`, 10:48:29 to 10:49:57: exit 0,
  "1 created, 12 changed, 1 deleted". The old App answered `does not exist or is deleted` after.
- Grants: `grants update` on each of the eight `v_ui_*` views added SELECT for the new App
  principal `fe6906b5-69d0-4033-97bf-addb980389e7` and removed the old one's. Read back: each view
  holds the reader and the new principal, SELECT only. Setup was not run, so no view was replaced
  and the reader's grants were not touched. The schema and volume grants moved with the deploy
  (`${resources.apps.ui_app.service_principal_client_id}`).
- `bundle run ui_app`, 10:50:23 to 10:52:24: exit 0, "App started successfully".
- Genie: `genie update-space 01f1e85e...` with title `TempStock`, the new description and the
  repo's serialized space (same id; nothing created or trashed).
- UC tags: the 42 `SET TAGS` statements `catalog/docs.py` builds (5 schemas, 37 tables and views),
  run alone on the warehouse as the owner, 10:52 to 10:53: 42 SUCCEEDED. No `setup`, no
  `CREATE OR REPLACE VIEW`.
- Experiments: the deploy renamed both, but kept `project=weather-signal` on them; the direct
  engine's experiment update applied the name only (measured). Set by hand with
  `experiments set-experiment-tag ... project TempStock` on both; a replan then showed 0 changes,
  so the bundle's state already held the new tag and will not reapply it.
- Old App principal: SCIM lists four principals and not `4288ae66-...`. Its home folder held only
  empty `.db_internal` and `.conversations` (Apps had removed `src/`); removed with
  `workspace delete --recursive`, then `get-status` answered "doesn't exist".

## After (measured, 10:53 to 10:56 am)

- Jobs: `dev_TempStock score`, `dev_TempStock ingest`, `dev_TempStock train`,
  `dev_TempStock UI snapshot` UNPAUSED; `dev_TempStock backtest` unscheduled; each tagged
  `project=TempStock` with its `owner_role`. Same job ids as before.
- Pipeline 4d4a5a78...: `dev_TempStock pipeline`, IDLE, tags `project=TempStock`, `owner_role`.
- App: `apps list` holds only `dev-tempstock`: RUNNING, compute ACTIVE, deployment
  01f1edafeeac1ca8b98041bf93143375 SUCCEEDED, description "TempStock, read-only. ...". New URL
  **https://dev-tempstock-7474649871717555.aws.databricksapps.com**. As the owner's profile:
  `/healthz` 200, `/` 200 (the page), `/api/outlook` 200, `/api/status` 200, and the live reads
  through the warehouse as the new principal: `/api/backtest` 200 (3.4 MB), `/api/calls?horizon=3`
  200, `/api/intraday` 200. The app log shows "Application startup complete". The old URL's
  `/healthz` answers 503.
- Genie: one space, 01f1e85e..., `TempStock`.
- Experiments 1254185069330042 `.../dev/TempStock agent` and 1254185069330041
  `.../dev/TempStock train`: active, `project=TempStock`, `weather_signal_experiment` dev_agent and
  dev_train unchanged (the agent finds its experiment by that tag).
- Dashboard 01f1e840...: `TempStock`, ACTIVE, published (revision 2026-12-01 2:43 am MST, so not
  republished by this deploy), embed_credentials true; ACL `users` CAN_READ, the owner and `admins`
  CAN_MANAGE, the runner CAN_READ.
- UC tags from `information_schema`: `project=TempStock` on 5 of 5 dev schemas and 37 tables and
  views; no other `project` value remains on dev.
- Reader (as readercheck and the `.mcp.json` server do it, `deploy.reader sql` with the keychain
  secret): `SELECT count(*)` on `v_ui_outlook` and `v_ui_calls` SUCCEEDED; `CREATE TABLE` in
  `dev_app` refused with PERMISSION_DENIED, so it still writes nothing.
- `bundle plan` afterwards: 0 add, 0 change, 0 delete, 40 unchanged.

## Checks (measured)

- `ruff check src app tests`: pass. `mypy`: no issues in 132 files.
- Offline suite (`tests/unit tests/contract tests/spark tests/app tests/process`): 1773 passed.
- `developer gates all --profile python --base main`: comments, lengths, duplication on 409 files: pass.
- `tests/unit/deploy/test_workspace_names.py` against main's tree (`git archive main`, run with
  main's `src` first on the path): 8 of its 9 tests fail; the ninth, the destroy guard admitting
  `dev_`/`dev-` names, passes on both, since the guard did not change.

## The Mac's hourly agent

It runs main's checkout (`.venv-connect`), where `app_check.DEV_APP` is still
`dev-weather-signal-ui`. Until this branch is merged, each hour's app check finds no such App and
logs one WARNING line, `app check failed for dev-weather-signal-ui: ...`; `run` catches it, and
the hour's row is written before the check (read from `app_check.run` and `worker.py`). The App is
not restarted by the agent if Databricks stops it in that window. The merge ends it with no other
step.

The 11:40 am hour (measured): `agent_runs` holds as_of 18:30 UTC, 11:40:06 to 11:45:45 am, outcome
`ok`, route `databricks-gateway`; then at 11:45:54 the log's WARNING `app check failed for
dev-weather-signal-ui: NotFound: App with name dev-weather-signal-ui does not exist or is deleted.`
The scheduled runs under the new names succeeded: `dev_TempStock ingest` at 11:05,
`dev_TempStock UI snapshot` at 11:15, `dev_TempStock score` at 11:30.

## Left for others

Places outside this branch that still name the old App or its URL (measured by grep where a path
is given):

- The deck artifact https://claude.ai/artifact/7gf16gsfT9FYdPM7843Hwy (the Lead's).
- `agents/state/state.md:43` (the App URL) and `agents/targets/weather-signal/products/ui/plan.md`:
  the Lead's record, left as written.
- The main checkout's `src/weather_signal/agent/app_check.py` and docs, until the merge.
- `~/Developer/tempstock/archive/databricks-agents/...` (9 planning files): an archive, left.
- Earlier `agents/evidence/` and `agents/journal/` files: history, left.
- Any browser bookmark or shared link to the old URL: not searchable from here.

Other loose ends:

- The machine's App stamp (`~/.local/state/weather-signal/app-dev-dev_.digest`) holds the digest of
  `app/` before this commit, so the next bootstrap redeploys the App once (read from
  `phases.app_done`).
- README, `presentation/deck.md` and `architecture.md` still title the product weather-signal in
  prose; the owner's answer named the workspace objects and links, so they were left.
- The bundle `name` stays `weather-signal`; changing it moves the bundle root and recreates every
  resource, including dev's held raw volumes, so it is not part of this rename.

## The private repo deleted (owner's go-ahead, 2026-12-01 about 2:20 pm MST)

Owner: "examine everything and ensure nothing points at it. when you are sure, you have the
go-ahead to delete the private repo and resume all work on the public repo". Measured first:

- The private repo (archived by the Lead at 2:00 pm) held `main` 58c2b43 and the tag
  `old-dev-destroy-base` e3cbd47. Public `deliciousmonster/tempstock-databricks` holds the same tag
  and `main` 152bba1, three commits past 58c2b43 (`merge-base --is-ancestor`), so the public repo
  holds all of the private repo's git history. No other branch, no issue, PR, release, hook, deploy key, Actions
  secret, variable, environment or fork. Its 154 Actions run logs went with it.
- `origin` is the public repo; no `.git/config` under `~/Developer` names the private one; main's
  tree names it only in the journal, evidence and decisions history. The workspace Git folder
  tracks `config.GIT_FOLDER_URL`, the public repo (read; not re-measured, since the `weather-signal`
  profile's login has expired and the agent principal can't view the folder).
  `~/.claude.json` keeps a path-cache entry for it, which Claude Code maintains.
- `gh repo delete deliciousmonster/tempstock-databricks-private --yes`; GET then answered 404 and
  `gh repo list` shows `tempstock-databricks` (public) alone for this product.
