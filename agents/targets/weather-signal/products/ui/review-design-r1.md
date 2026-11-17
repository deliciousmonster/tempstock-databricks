# weather-signal ui: design review, round 1

Reviewed: `plan.md` round 1 (2026-11-17) against the foundation worktree head `8b5e2cd`, the agent plan, and `PLAN.md`.
Probes: profile `weather-signal`, throwaway objects `review_ui_r1_*` / `review-ui-r1-*`, all deleted (see "Cleanup").
Scripts and raw output: `~/Developer/databricks/agents/evidence/2026-11-17/ui-review-r1/`.
Each must-fix binds only once a separate skeptic reproduces it from the command given.

## Must-fix

### M1. Resource key collision: the bundle does not validate

The plan keys `dashboards.weather_signal` and `genie_spaces.weather_signal`. The foundation already has
`pipelines.weather_signal` (`resources/pipeline.yml:4`). The plan itself records that keys share one namespace across types.
Measured: three resources keyed `weather_signal` fail `bundle validate`; renaming two of them passes.

```sh
mkdir -p /tmp/ui-r1/res /tmp/ui-r1/d && cd /tmp/ui-r1
echo '{"datasets":[{"name":"d","displayName":"d","queryLines":["SELECT 1 AS x"]}],"pages":[{"name":"p","displayName":"p","layout":[]}]}' > d/w.lvdash.json
printf 'bundle: {name: ui-r1-keys}\ninclude: [res/*.yml]\ntargets:\n  dev: {default: true, workspace: {profile: weather-signal}}\n' > databricks.yml
cat > res/a.yml <<'E'
resources:
  pipelines: {weather_signal: {name: p, serverless: true, catalog: workspace, schema: s, libraries: [{notebook: {path: /Workspace/x}}]}}
  dashboards: {weather_signal: {display_name: d, file_path: ../d/w.lvdash.json, warehouse_id: 5614ef5d495acf76}}
  genie_spaces: {weather_signal: {title: g, warehouse_id: 5614ef5d495acf76, serialized_space: '{}'}}
E
databricks bundle validate -t dev    # Error: multiple resources or scripts have been defined with the same key: weather_signal
```

Fix: key them `ui_dashboard` and `ui_genie`. `test_bundle_validate.py` is already planned and would catch it; the plan's resource table must say it.
Side note from the same run: App resource names must be 2 to 30 characters (`Name of app resources must be between 2 and 30 characters`); the names in the plan fit.

### M2. `verified` is rendered before the guard has read the write it vouches for

U2 and U-d: `verified` = no open incident and `post_verified_as_of >= call.as_of`. Read from source, not run:

- the only writer of `post_verified_as_of` is the score job's `check` task (`resources/jobs.yml`, cron `0 30 * * * ?`, task `check` after `score`), with `as_of` = that run's trigger time, H:30;
- the agent writes `gold.recommendations` for H:30 afterwards, from :40 (agent plan, run bounds); the agent plan has no write of `post_verified_as_of`;
- so at the snapshot (`:02` of H+1) `post_verified_as_of = H:30` and the call's `as_of = H:30`: `>=` holds and every outlook card renders `verified`, while the guard has not yet examined the commit that wrote it. That commit is read at H+1:30.

```sh
cd ~/Developer/databricks/weather-signal-foundation
grep -n 'quartz_cron_expression\|task_key: check' resources/jobs.yml
grep -rn 'post_verified_as_of' src | grep -v 'setup.py\|catalog.py'      # check.py only; set by the post phase
grep -n 'post_verified_as_of' ~/Developer/databricks/agents/targets/weather-signal/products/agent/plan.md   # no match
```

Consequence if corrected to a strictly later check (`>`): the newest outlook is never `verified` at snapshot time either, because the latest agent'd call is always the one the next check has not yet read. Either (a) state that rows are `unknown: awaiting guard check` for up to about 90 minutes and drop "verified" from the walkthrough's step 1, or (b) the agent run ends with a guard post-check over `recommendations` (a foundation and agent change), or (c) the snapshot moves to after the next check and the outlook is the previous `as_of`. The plan has to choose; it cannot keep the current rule and the claim in U2 that integrity travels with the call.

### M3. A missing agent row shows the model's raw action as the call

`v_ui_calls.shown_action = coalesce(r.action, s.action)`; `v_ui_outlook` is the latest `gold.signal` `as_of`. Between the score job writing the signal (:30) and the agent's write (from :40, bound :01), and in any hour the agent dies or is late, the live dashboard, Genie and the App's live routes show the seven signals as buy/sell/hold, coloured as calls. The snapshot at :02 has one minute of margin after the agent's :01 bound. U-f says the missing row is "n/a: the outer join answers yes or no"; a missing row is unknown (the agent may not have run), and the agent plan says "A call nobody explained isn't published as a trade" (agent plan, `submit_recommendation` section, lines 418 to 421: a downgrade to hold is the rule when nothing is explained).

Measured on a warehouse with the plan's join and expression over a one-row fixture (`m3-signal-only-buy.sql`):

```sh
databricks api post /api/2.0/sql/statements --json "$(python3 -c "import json;print(json.dumps({'warehouse_id':'5614ef5d495acf76','wait_timeout':'30s','on_wait_timeout':'CANCEL','statement':open('$HOME/Developer/databricks/agents/evidence/2026-11-17/ui-review-r1/m3-signal-only-buy.sql').read()}))")"
# data_array: [['2026-11-18T14:30:00.000Z', 'signal_only', 'buy']]
```

Fix: `shown_action` is the agent's action only; a `signal_only` row has `shown_action = NULL` (rendered "no agent call"), and the signal's action is shown separately and labelled as the model's. History keeps showing the model's action in its own colour, not the call's.

### M4. The trace link takes a span id as a trace id, and its URL form is unverified

Plan "Trace links": "`trace_id` is the agent's span id", linked as `/ml/experiments/<id>/traces?selectedEvaluationId=<trace_id>`. Measured with MLflow 3.18.0 against the workspace (`trace-ids.py`): inside `mlflow.start_span`, `span.span_id` is `044260a116ddffe7` and `span.trace_id` is `tr-4c551c60563d5d79bccdd503c6c0a995`. `mlflow.get_trace(span_id)` fails (`Invalid request id: 044260a116ddffe7 ... Request id must map to a trace`); `mlflow.get_trace(trace_id)` returns the trace. The agent plan ("MLflow tracing", `trace_id` comes "from that span") does not say which, so a literal reading stores the span id and every link would be dead while `links.trace_url` returns a URL (the plan's "never a broken link" fails).

```sh
cd /tmp && ~/Developer/databricks/weather-signal-foundation/.venv/bin/python ~/Developer/databricks/agents/evidence/2026-11-17/ui-review-r1/trace-ids.py
# span.span_id 16 hex | span.trace_id tr-<32 hex> | get_trace by trace_id: True | get_trace by span_id: False
```

The URL form: no Databricks document gives `selectedEvaluationId`; it appears in MLflow OSS UI pull requests (mlflow/mlflow #26771, an OpenShift lab that also needs a `workspace` parameter). The MLflow skills repository's Databricks fix (mlflow/skills #45) uses `/ml/experiments/<experiment-id>/traces/<trace-id>`. Read, not rendered in a browser; no browser was available to this review.
Fix: the agent stores `span.trace_id`; `links.trace_url` returns a URL only for `^tr-[0-9a-f]{32}$` and the direct route, else "trace unavailable"; `test_trace_link.py` adds a 16-hex span-id value. Whoever builds it opens one link by hand once a trace exists. Also measured: in a deployed App, `DATABRICKS_HOST` is `dbc-7e43cec9-2c0f.cloud.databricks.com`, no scheme, so the builder needs `https://` added or `WorkspaceClient().config.host`.

### M5. A cached or stale snapshot still says `verified`

Integrity is computed when the snapshot is built and carried in the payload. U-b marks `stale` only after 2 hours with a banner; U-a serves "the last good copy in memory" with no age limit; U-j and U-k leave the previous file when the job fails. The cadence is 1 hour. After one failed run (or the guard opening an incident at :05), the App shows `verified` for up to 2 hours beyond the snapshot, and the static export shows it for ever. Unknown (the guard state is older than its refresh) authorizes the claim.
Reproduction (unit test the plan should hold, written against the plan's own tables): build a payload with `open_incident=false`, `post_verified_as_of >= as_of`, `built_at` 100 minutes ago; `integrity.state` must be `unknown` and the plan's U-b/U-d give `verified`.
Fix: `verified` requires snapshot age under about 75 minutes (one cadence plus the job's runtime); older is `unknown` with "last verified as of <read_at>". The static export renders integrity as "as of <read_at>" without a state colour, or is allowed `verified` only inside the same bound.

## Should-fix

- S1. U-d says "no guard row: unknown", but `v_guard_hold` is `coalesce(max(open_incident),1) = 1`: an empty `ops.guard_state` gives `open_incident = true` and the App would render `held`. State which, and compare `guarded_tables` to the expected 2 (the view carries it; integrity ignores it).
- S2. Grants measured on a deployed App (not only validated): a `uc_securable` of type `TABLE` accepts a view (the result shows `securable_kind: TABLE_VIEW`), and the platform grants the App principal `SELECT` on the view, `READ_VOLUME` on the volume, and also `USE_SCHEMA` on the schema and `USE_CATALOG` on the catalog. `test_app_grants.py`'s "exactly the U1 set" must list those two; the `setup --app` fallback is dead code, so cut it (smaller change). Reproduce: `databricks grants get schema workspace.<schema> --principal <app client id>` after an App with a view resource is created.
- S3. "No OAuth secret for the App principal, so refusal cannot be proven by acting as it" is wrong: the App process has `DATABRICKS_CLIENT_SECRET` in its environment (name only read). Measured from a deployed probe App as its own principal, with `SELECT` on one view only: the view read succeeds; `workspace.dev_gold.v_guard_hold` and `workspace.dev_ops.guard_state` fail with `INSUFFICIENT_PERMISSIONS ... does not have USE SCHEMA`; `CREATE TABLE` in the view's schema fails (`does not have CREATE TABLE`); `INSERT` into the view fails (`EXPECT_TABLE_NOT_VIEW`). Output: `app-as-principal.json`. This also confirms that reading through an owner's view needs no grant on the base tables (the plan's grants paragraph). Add a scripted scratch-App probe to `test_app_grants.py`, or say plainly that grants are read, not exercised.
- S4. Snapshot size: 30 days of hourly `as_of` across 7 horizons is 5,040 evidence rows, `rationale` up to 600 characters (agent plan line 362), so roughly 6 MB (expected, not measured), not "under 2 MB". Measured Files API timings: from the Mac, upload 0.5 MB 1.8 s, 2 MB 7 s, 8 MB 17 s; download 2 MB 2.6 to 6.1 s, 8 MB 12 to 20 s; from a deployed App, metadata plus an 8 MB download 0.9 to 3.0 s (3 requests), so the 5 s read bound holds in the App. `ui-export` on the Mac has no stated bound and the `ui-snapshot` upload time from jobs compute is unmeasured. Cut evidence to the last `as_of` per (target_date, horizon), or restate the size and bound the export.
- S5. Atomic replacement, measured: 12 overwrites of one 2 to 3 MB file via `files.upload(overwrite=True)` with three concurrent readers gave 39 reads, every one the whole old or whole new file by sha256, none torn; a `PUT` killed mid-body (20 MB at 1 MB/s, `timeout 6`) left the old file's length and `last-modified` unchanged; `get_metadata` returns `last-modified` to the second (`atomic-reads.py`). Update U-k from "expected" to measured, with the two-reader caveat that two writes inside one second share a `last-modified`; cache on `sha256`, not `last-modified` alone.
- S6. `v_ui_outlook.hours_old` and any "age" in the payload are frozen at build time; the static export opened tomorrow would show a fresh age. Compute age from `as_of` at serve or render time.
- S7. `GET /api/calls/{target_date}/evolution` says "every `as_of` for that date, horizon 6 down to 0"; with an hourly `as_of` that is up to 24 rows per horizon. Say it is the last `as_of` per horizon, as the dashboard's heatmap query does.
- S8. `test_dashboard_datasets.py` substitutes `dev_gold` into each query itself, so it does not prove the deployed dashboard's `dataset_schema` resolves unqualified `v_ui_*`. Run the deployed `dev` dashboard's datasets (or one query through the dashboard API) once; unmeasured here.
- S9. The 5-minute walkthrough step 1 says the card shows buy, sell or hold "as of the last :30": until M2 and M3 are settled it shows unverified, unexplained signals for the first 10 to 30 minutes of each hour.

## Held under attack

- All five `v_ui_*` views, built over `dev_gold`/`dev_silver` in a scratch schema, compile and run; every dashboard dataset query (`QUALIFY`, `max_by ... FILTER`, `GROUP BY ALL`, `count_if`) runs. Measured on `dev` data: the orphan recommendation (`2001-01-01`, no signal) surfaces as `no_signal` in `v_ui_calls` and the audit page; the outlook is the 2014-03-19 `as_of` with seven rows, one `agent`, six `signal_only`.
- A Databricks App accepts a view as a `uc_securable` resource and as a volume resource with `READ_VOLUME` (S2). The `config.env` block of a bundle App and an App with two `uc_securable` resources pass `bundle validate`.
- The App's Python is 3.11.18 (measured), so `app/` at `>=3.11` is right; `app/` cannot use 3.12-only syntax.
- Genie over a view works: a space on `v_ui_calls` answered a source-count question `COMPLETED`; its SQL used `ILIKE` and a misplaced `AND`/`OR`, which fits the plan's "Genie answers are not checked".
- Waits: every wait in the plan has a bound; the warehouse was `RUNNING` throughout, statements used a 30 s wait with `CANCEL`, and none was left queued.

## Smaller change and abstractions

No smaller design keeps U1 to U3 and the offline fallback. `v_ui_agent_runs` is a pass-through of `agent_runs` with one column; it earns its place only as the pinned column list and the single grant, and can go if the agent widens `agent_runs` anyway. The `ui-export` command and the `window.WS_SNAPSHOT` file are the cheapest honest fallback.

## Cleanup (this review)

Created and deleted 2026-11-17: App `review-ui-r1-app` and its service principal (`apps list` is `[]`); Genie space `review_ui_r1_genie` (trashed); experiment `/Shared/review_ui_r1_exp` (`lifecycle_stage` deleted); schema `workspace.review_ui_r1_s` with view `review_ui_r1_v`, the five scratch `v_ui_*` views and volume `review_ui_r1_vol` (`schemas delete --force`); workspace folder `review_ui_r1_src`; `.bundle/review-ui-r1-keys`. Nothing written under `dev_*`. No commit, nothing outbound.
