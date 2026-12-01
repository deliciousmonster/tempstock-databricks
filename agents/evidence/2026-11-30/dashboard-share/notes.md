# Dashboard shared with workspace users on dev, with embedded credentials

2026-11-30, dev target, profile `weather-signal`. Times are MST. The owner chose route (b) of
`../dashboard-rename/notes.md`: `users` CAN_READ and republish with `embed_credentials: true`.

## The change (commit 8e73696)

- `resources/weather_signal.dashboard.yml`: `embed_credentials: true` for every target, and a dev
  override giving the dashboard `permissions: [{group_name: users, level: CAN_READ}]`.
- Prod and scratch get no group grant. Embedded credentials alone share nothing: a viewer still
  needs CAN_READ on the dashboard, and prod has never been deployed. Granting prod's readers is
  a separate choice for the owner.
- `tests/unit/test_bundle_schema.py::test_dev_shares_the_dashboard_with_workspace_users_as_its_publisher`
  holds embed_credentials true on all three targets, the dev grant exactly, the target's owner
  and runner grants still present, and no dashboard grant on scratch or prod. Run against main's
  dashboard file (copied in, then restored): it failed. On the branch: passed.
- Verify's dashboard check (`proof_outlook._dashboard`) asserts only that the dashboard is
  published and its datasets run, not embed_credentials or the ACL, so it needed no change. The
  scratch plan fixture's `embed_credentials: false` is a recorded plan; no test reads that field.

## How bundle permissions meet the existing ACL (measured)

Before (read this evening before the deploy, same as at 9:55 am): owner CAN_MANAGE (direct and inherited from the bundle
folders), `weather-signal-runner` (application id `1b895fd1-ff55-476c-80dc-d420fa2f3fd4`)
CAN_READ (direct and inherited), `admins` CAN_MANAGE inherited from `/directories/`. The runner's
direct CAN_READ is the target-level `CAN_VIEW` grant in `databricks.yml`, which the bundle maps to
CAN_READ on a dashboard; the scratch plan fixture shows the same mapping.

`bundle validate -o json` merged the resource-level block with the target's list: the effective
dashboard permissions were `users` CAN_READ, owner CAN_MANAGE, runner CAN_READ. `admins` is
inherited from the workspace root, outside the dashboard's own ACL, so the bundle's set does not
touch it.

## Checks before commit (measured)

- `ruff check src app tests`: pass. `mypy`: no issues in 129 files.
- Offline suite (`-m "not integration and not live"` over unit, contract, spark, app, process):
  1726 passed.
- `developer gates all --profile python --base main`: comments, lengths, duplication on 402 files: pass.

## Deploy (measured)

- Args as bootstrap builds them: warehouse `5614ef5d495acf76`, catalog `workspace`,
  `schedule_pause=UNPAUSED`, `wheel_tag=2676b76d5490` (`wheel.tag(repo)`, unchanged).
- `bundle validate -t dev`: OK. `bundle plan`: 0 add, 2 change, 0 delete, 34 unchanged (the
  dashboard and its permissions).
- `bundle deploy -t dev` at 7:42 pm: 0 created, 2 changed, 0 deleted.
- `lakeview get-published`: `display_name` TempStock, `embed_credentials` true, new revision at
  7:43:43 pm. `lakeview get`: ACTIVE, same path `.../dev/resources/TempStock.lvdash.json`.
- `permissions get dashboards 01f1e840c7aa14e1a8d8c07e663e8abc`: owner CAN_MANAGE (direct and
  inherited), `weather-signal-runner` CAN_READ (direct and inherited), `users` CAN_READ (direct),
  `admins` CAN_MANAGE (inherited).
- App `dev-weather-signal-ui`: RUNNING, compute ACTIVE.
- Verify's dashboard check against dev: `published; 14 of 14 datasets ran`. It ran from a
  separate databricks-connect venv in the scratchpad, since the worktree venv holds pyspark.
- No other grant changed; no catalog grant touched.

## Not measured

- No second user signed in to view it; `users` holds one human today (earlier notes), the owner,
  who already had CAN_MANAGE. That a viewer with no data grants sees the data is from the docs.

Viewers open the published view:
https://dbc-7e43cec9-2c0f.cloud.databricks.com/dashboardsv3/01f1e840c7aa14e1a8d8c07e663e8abc/published
