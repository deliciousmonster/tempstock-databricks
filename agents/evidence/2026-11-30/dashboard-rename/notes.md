# Dashboard rename to TempStock, and what "publicly viewable" can mean here

2026-11-30, dev target, profile `weather-signal`. Times are MST.

## The rename

The bundle titled the dashboard `${var.schema_prefix}weather-signal`. It now takes a per-target
variable `dashboard_name`: `TempStock` on dev, `TempStock (prod)` in prod, `tN_TempStock` in
scratch (`databricks.yml`). `Scope.dashboard_name` (`src/weather_signal/deploy/scope.py`) holds the
same titles; `tests/unit/ui/test_dashboard_name.py` holds the two equal.

Two code paths found the dashboard by its `dev_` name, and both now use `Scope.dashboard_name`:

- the proof's destroy guard (`proof_checks.destroy_refusals`), which refused any dashboard whose
  title did not start with `dev_`; it now wants dev's title exactly and refuses `TempStock (prod)`;
- verify's dashboard check (`proof_outlook._dashboard`), which looks the dashboard up in
  `lakeview list` by title.

Nothing else looks it up by name: the App, the demo script and `presentation/` say "the AI/BI
dashboard" without a title, and the integration test finds it by bundle resource id.

Prod and dev would not collide as files even with one title: a bundle dashboard lives at
`<root_path>/resources/<title>.lvdash.json`, and dev's and prod's roots differ (read from
`databricks.yml`; dev's path measured below). Two dashboards both titled `TempStock` in one
workspace list would be indistinguishable to a reader, and the destroy guard could not tell them
apart by title, so prod is `TempStock (prod)`. Prod has never been deployed; that title is untested.

## Checks before commit (measured)

- `ruff check src app tests`: pass. `mypy`: no issues in 129 files.
- Offline suite (`tests/unit tests/contract tests/spark tests/app tests/process`, not integration or
  live): 1642 passed, 5 skipped.
- `developer gates all --profile python --base main`: comments, lengths, duplication on 402 files: pass.
- The new test fails on `main` by reading: `main` has no `Scope.dashboard_name` and its dashboard
  file still holds the old title. Not run against `main`.

## Deploy (measured)

- Preflight (`bootstrap --only preflight`) refused: it stops in any linked worktree because its
  agent phase would pin the LaunchAgent there. A bundle deploy does not touch the LaunchAgent, so
  validate and deploy ran without it.
- Warehouse `5614ef5d495acf76`. `bundle validate -t dev`: OK. `bundle plan`: 0 add, 7 change,
  0 delete; the dashboard was an update, and the five jobs and pipeline changed only for the new
  wheel tag `2676b76d5490` (passed as bootstrap computes it).
- `bundle deploy -t dev`: 0 created, 7 changed, 0 deleted, at about 9:35 am.
- `lakeview get 01f1e840c7aa14e1a8d8c07e663e8abc`: same id, `display_name` `TempStock`, path
  `.../.bundle/weather-signal/dev/resources/TempStock.lvdash.json`, ACTIVE. The resources folder
  holds only that file, so no dashboard under the old title remains.
- `lakeview get-published`: published, `display_name` `TempStock`, new revision at 9:35:45 am,
  `embed_credentials` false. The deploy republished it; no manual republish was needed.
- `lakeview list` showed the old title once right after the deploy and `TempStock` from the next
  call on.
- verify's dashboard check (`proof_outlook._dashboard`) run against dev: `published; 14 of 14
  datasets ran`. The full `proof verify` was not run; it needs a proof run's bootstrap record.
- App `dev-weather-signal-ui`: compute ACTIVE, app RUNNING, before and after.
- No permission or grant was changed. The dashboard's ACL as read: the owner CAN_MANAGE, one
  service principal CAN_READ, `admins` CAN_MANAGE; no `users` entry.

## Public viewing: which routes exist here

Workspace facts (measured, read only):

- The `users` group has 5 members: 1 user and 4 service principals. `admins` has 1 user.
- `settings aibi-dashboard-embedding-access-policy`: `ALLOW_APPROVED_DOMAINS`.
- `settings aibi-dashboard-embedding-approved-domains`: empty, so no outside site may embed yet.
- `GET /api/2.0/lakeview/dashboards/<id>/published/tokeninfo?external_viewer_id=..&external_value=..`
  answers with `authorization_details` (4 entries), `scope` and `custom_claim`: the API that
  external embedding uses is exposed on this workspace.
- Service principal OAuth secrets work here: the `weather-signal-agent` profile authenticates with
  `client_id` and `client_secret` (key names read, values not).

(a) Anonymous, no-login viewing of a published dashboard: not possible. Docs: sharing is by
identity only, and account-level sharing limits a link "to only designated members of the
account, rather than allowing anyone with the link to view it". No public-link setting appears in
the workspace's settings API (measured: none listed).

(b) Share with all workspace users with embedded credentials: possible, but it reaches only the
one human user in `users` today (measured count), and anyone else must first be added to the
workspace and sign in by email OTP, Google or Microsoft (Free Edition docs). It needs republishing
with `embed_credentials: true` (the bundle has `false`), since viewers then run queries with the
publisher's permissions and need no grants (docs). Not public.

(c) Embedding for external users: possible on paper and the pieces are measured as present (the
policy allows approved domains, the tokeninfo API answers, SP OAuth secrets work). It needs a
workspace admin to add the host domain, a service principal with CAN_RUN or better on the
published dashboard and data access, and a server you run outside Databricks that holds the SP
secret and mints one-hour tokens for the browser (docs). A Databricks App can't be that public
server: Apps admit only signed-in users, with no anonymous access (docs). Not tried end to end;
the docs page states no edition or preview limit, and whether Free Edition serves the embed to an
outside domain is unverified.

(d) Other routes: the repo's `weather-signal ui-export` writes the App's pages and the latest
snapshot as static files for `file://`; posting those on a static host would be public with no
login, but frozen at the export and outside Databricks (read from the CLI help; not tried). Data
terms for republishing Alpha Vantage prices publicly are unchecked. Adding named viewers to the
workspace (b) is the route the Databricks community answer suggests for Free Edition Apps.

Sources: docs.databricks.com/aws/en/dashboards/share/share,
docs.databricks.com/aws/en/dashboards/embedding/, .../embedding/external-embed,
docs.databricks.com/aws/en/getting-started/free-edition-limitations,
docs.databricks.com/aws/en/dev-tools/databricks-apps/permissions.
