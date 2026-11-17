---
slug: foundation
target: weather-signal
task: framing_review
reviewed: 2026-11-17
plan: products/foundation/plan.md (43,113 bytes, read 2026-11-17)
reviewer: maintainer proxy, Claude Opus 5.5 (the plan's author is also Claude; same model family, no second opinion run)
upstream: Databricks platform, read as a Databricks field engineer or a partner reviewer would
---

# Framing review: weather-signal foundation

The plan reads as a Databricks build, not a Python service with a Databricks logo on it. Raw responses
land in a managed UC volume, one Lakeflow declarative pipeline refines them with expectations whose
counts come from a published event log, the job and pipeline live in an Asset Bundle, tables use
liquid clustering instead of partitions, and the agent reaches Unity Catalog through Databricks
Connect on serverless. Its invariant (`known_at <= as_of`) is stated, owned by one function and
tested three ways. Two claims would not survive the first `dev` deploy as written, one documented
platform primitive for the plan's central invariant is missing from the alternatives, and the bundle
drops the identity and grants a partner reviewer looks for first. Each is a small change to the plan.

## What this review could not check

No `targets/weather-signal/UPSTREAM-PRACTICE.md` and no `products/foundation/context.md` exist. That
leaves unreviewed:

- **Databricks' own review checks.** No recorded list of what a Databricks reviewer applies (the
  bundle templates' conventions from `databricks bundle init`, the Well-Architected lakehouse
  checklist, UC privilege model guidance), so findings below come from the docs pages read today, not
  from a checklist the folder keeps. Parity item 9 cannot be met until one is written.
- **Parity item 1.** No context brief names the doc page behind each API the plan calls, so whether
  every primitive was found is this reviewer's search, not an inventory.
- **Placement.** No placement-gate JSON says where Databricks-side tests must run, so the
  `linux` / `macos-local` split is judged by hand.
- **API behaviour.** Every Databricks API named in the plan is read from docs or the local bundle
  schema; none has run on this workspace (the plan says the same).

## Read for this review (2026-11-17)

Docs pages, each read today:

- Free Edition limits: `docs.databricks.com/aws/en/getting-started/free-edition-limitations`
- Free Edition overview: `docs.databricks.com/aws/en/getting-started/free-edition`
- Files API upload: `docs.databricks.com/api/workspace/files/upload`
- AUTO CDC Python reference: `docs.databricks.com/aws/en/ldp/developer/ldp-python-ref-apply-changes`
- AUTO CDC guide (SCD types, bitemporal): `docs.databricks.com/aws/en/ldp/cdc`
- Expectations: `docs.databricks.com/aws/en/ldp/expectations`
- Event log: `docs.databricks.com/aws/en/ldp/monitor-event-logs`
- Liquid clustering: `docs.databricks.com/aws/en/delta/clustering`
- VARIANT ingestion: `docs.databricks.com/aws/en/ingestion/variant`
- Delta table properties: `docs.databricks.com/aws/en/delta/table-properties`
- File arrival triggers: `docs.databricks.com/aws/en/jobs/file-arrival-triggers`
- Bundle deployment modes: `docs.databricks.com/aws/en/dev-tools/bundles/deployment-modes`
- Bundle authentication: `docs.databricks.com/aws/en/dev-tools/bundles/authentication`
- PySpark custom data sources: `docs.databricks.com/aws/en/pyspark/datasources`
- UC UDFs: `docs.databricks.com/aws/en/udf/unity-catalog`

Read-only CLI, profile `weather-signal`, measured today: `service-principals list` answered with an
empty list (the API is reachable; creating one was not tried); `groups list` gives `admins`, `users`;
`connections list` is empty; `schemas list workspace` gives `default`, `information_schema`. From the
plan's saved `scratch/bundle-schema.json` (CLI v1.26.0): `schemas`, `volumes` and `registered_models`
each take `grants`; `jobs` take `health`, `timeout_seconds`, `trigger`, `run_as`, `permissions`;
`pipelines` take `event_log`, `development`, `run_as`; there is `experiments` and no `functions`
resource, so the plan's `setup` job for the SQL functions is the right home.

## Premise

The premise holds. No managed Lakeflow Connect source covers Open-Meteo or Yahoo, so landing raw JSON
in a volume and reading it with Auto Loader is the documented medallion path, and the plan says why
Lakeflow Connect was set aside. Schemas under `workspace` instead of a new catalog is the right call
on a metastore with no storage root on an edition that lists "custom workspace storage locations" as
unsupported. The Free Edition limits the plan leans on match the limits page as read today: serverless
only, "Max of 5 concurrent job tasks per account", "One active pipeline per pipeline type", outbound
"restricted to a limited set of trusted domains", one 2X-Small warehouse, "No access to the account
console or account-level APIs", no commercial use, and a quota whose breach shuts compute "for the
rest of the day, or possibly the rest of the month". The plan says only "the rest of the day"; the
month case belongs in F13.

## Does it use the platform's primitives

| Primitive | Plan | Finding |
|---|---|---|
| UC schemas, volumes, registered model in the bundle | yes | sound; `grants` dropped (change 6) |
| Lakeflow declarative pipeline, serverless, triggered, `pyspark.pipelines` | yes | `from pyspark import pipelines as dp` and `create_auto_cdc_flow` match the reference read today |
| Expectations with drop and fail | yes | names match the expectations page. "In triggered pipelines, a failure in one flow doesn't stop parallel flows", so F7's "gold keeps the last good version" holds per flow, not per update; say so |
| Event log published to a table | yes | matches the event-log page; expectation counts are in `details:flow_progress.data_quality.expectations` |
| AUTO CDC | yes, SCD1 | bitemporal AUTO CDC not weighed (change 4) |
| Liquid clustering | yes | matches "liquid clustering for all new tables, including streaming tables and materialized views"; `CLUSTER BY AUTO` needs predictive optimization, whose availability on Free Edition is unknown, so explicit keys are right |
| Asset Bundles with `dev` and `prod` targets | yes | targets hand-roll what `mode: development` / `mode: production` do (change 6) |
| Lakeflow jobs, Quartz cron, `max_concurrent_runs: 1`, queue off | yes | sound; job `health` rules unused (change 8) |
| Files API from the Mac | yes | `overwrite=false` returns "an error" on an existing file; status code and concurrency are undocumented (change 9) |
| Delta CHECK and informational PK | yes | sound; `delta.appendOnly` missing (change 2) |
| VARIANT for semi-structured JSON | no | three body shapes into one Auto Loader stream (change 1) |
| Databricks Connect on serverless | yes, measured | sound |
| UC SQL table functions as the agent's surface | yes | sound; UC UDFs page: "AI agents can use Unity Catalog UDFs as tools", which is the stage 5 and 7 path |

Nothing in the slice is reinvented where the platform has the piece, with two exceptions: the
hand-built `dev_`/paused-schedule targets, and the `known_at` machinery, which may or may not be
better than bitemporal AUTO CDC but must say why.

## Findings

**F-a. The `sha2(body) = body_sha256` expectation drops every row (expected from the design, not
run).** The envelope stores `body_sha256` over the bytes Open-Meteo or Yahoo sent and the *decoded*
`body` as a JSON object. Auto Loader parses that object into a struct; whatever Spark serializes back
for `sha2` will not be the original bytes (key order, whitespace, float formatting). Every envelope
fails the check and is dropped. `test_raw_envelope.py` checks the hash in Python, where it passes, so
no listed test catches it. Source: plan, "Landing" and the `bronze.raw_envelopes` row.

**F-b. "Delta enforces both" overstates the append-once invariant.** The CHECKs enforce never-flip.
Nothing in Delta enforces append-once: the PK is informational, and any `UPDATE`, `DELETE` or
`MERGE ... WHEN MATCHED` from the same admin identity rewrites history. The platform's primitive is
`delta.appendOnly = true` ("Append-only tables don't allow deleting existing records or updating
existing values", table-properties page). Uniqueness stays the `MERGE`'s job. Whether an insert-only
`MERGE` is accepted on an append-only table is expected, not verified, and is what the integration
test must show.

**F-c. `silver.forecast_daily` as streaming + AUTO CDC with a per-day mean.** Averaging 24 hourly
values per UTC day is an aggregation. Done with `groupBy` on the Auto Loader stream it is a stateful
streaming aggregation that needs a watermark and append semantics the plan does not describe. Either
compute the daily mean inside each envelope row with array functions (each envelope already holds a
whole series), or land `silver.forecast_hourly` as the streaming table and make `forecast_daily` a
materialized view. The second is the documented split: streaming tables for append ingestion,
materialized views for aggregates. Expected from Spark's streaming rules, not run.

**F-d. Bitemporal AUTO CDC is the platform's own as-of primitive and is not among the
alternatives.** The CDC guide defines bitemporal storage over "business time, when a change took
effect, and system time, when the system recorded it", with `sequence_by` for business time and
`system_sequence_by` for system time. That is the plan's `target_date` / `known_at` pair. The plan
may still be right to keep `asof.visible` (the CDC page and search results describe bitemporal as
supported by AUTO CDC only, and one search result called it Beta; the backfill lands history out of
system-time order; the backtest needs the filter in pure Python too), but the alternatives must weigh
it clause by clause: what the `__START_AT`/`__END_AT` columns give the gold views for free, what an
as-of query looks like against it, and whether out-of-order backfill breaks it. Parity item 4.

**F-e. `gold.signal` scores a registered model inside a materialized view.** Two unknowns: whether
an MLflow pyfunc loaded by `@champion` alias runs in the serverless pipeline environment (not
documented on any page read today), and how the MV learns that the alias moved, since a model alias
is not a Delta source the refresh tracks. A promotion either leaves the MV stale or forces a full
recompute. Scoring in a job task after `refresh` (it already has `score_check`) keeps the pipeline
pure and makes model version per row explicit. Separately, `asof.visible`'s latest-per-key window in
`features_daily` and `forecast_index` may defeat incremental MV refresh and recompute ~6.7 M rows an
hour against the quota; the event log's `planning_information` events show which, and stage 3's
quota measurement should read them.

**F-f. The bundle carries no identity and no grants.** PLAN.md promised "grants written in the
bundle"; the foundation plan drops them without saying so (its correction 4 mentions the catalog,
not the grants). `schemas`, `volumes` and `registered_models` take `grants` in the bundle schema.
`mode: production` "requires that ... `run_as` and `permissions` are explicitly specified" when no
service principal is used, and Databricks "recommends that you use service principals for
production deployments". The plan says "Free Edition allows no account-level service principals",
which matches "no account-level APIs", but `service-principals list` answers at workspace level
today, so a workspace service principal is untried rather than ruled out. To a hiring panel for a
partner FDE lead, an agent writing through the owner's admin identity with no grants is the first
question asked.

**F-g. CI's `bundle validate` without credentials is unverified.** The plan says validate "needs no
credentials beyond a host". The bundle authentication page says validate uses the profile and does
not say it stays offline; the CLI resolves `workspace.current_user` for default paths, which needs a
call. Expected to fail in a credential-less CI job, not run.

**F-h. Quota observation is manual where the job has a primitive.** Jobs take `health` rules
(`RUN_DURATION_SECONDS`) and `timeout_seconds` per task in the bundle schema, which turn "alert when
a day's total climbs" (PLAN.md, Cost) into configuration and a notification. The control-plane reads
stay as the measurement.

**F-i. Two Files API claims are stronger than the docs.** The upload page documents an error on an
existing path with `overwrite=false`, with no status code and nothing on concurrent writers, so "the
upload is the compare-and-set" and "two writers race safely" are expected until
`test_volume_landing.py` runs; the test is the right one. F13 assumes the Files API keeps working
during a quota shutdown; the limits page says compute is shut down and is silent on file access.

**F-j. Alternatives a Databricks reviewer will ask about.** A file arrival trigger on the
`bronze.raw` volume (supported on volumes, with a minimum interval between runs) would run `refresh`
whenever either writer lands, which removes the Mac-versus-job timing from F1; its support on Free
Edition is not stated. A PySpark custom data source, whose page shows "calling a weather API through
a Unity Catalog HTTP connection", is the governed in-platform ingestion path; the plan's reason to
skip it (the Mac fallback needs the same code outside Databricks) holds, but it should be written.

## Tests

The table fits the change: pure logic in `unit`, recorded payloads in `contract`, transforms in local
Spark, and the Databricks-side mechanisms (Files API race, expectations in a real update, CHECKs on
real Delta, the function contract through Connect) in `integration` on the Mac, named as not run in
CI. Each row names a mutation, which meets parity item 10's shape. Gaps against the findings:

- no test parses a real envelope through the bronze expectation, which is where F-a hides; add a
  spark-local test that reads a recorded envelope file with the same reader options and asserts the
  hash expectation passes;
- `test_recommendations_table.py` should also assert `UPDATE` and `DELETE` fail (F-b);
- `test_bundle_validate.py` should assert `run_as`, `permissions` and `grants` in `prod` (F-f).

## Enterprise read

To a partner panel the slice reads as senior work: a written invariant with three enforcement
tests, a failure-semantics table where unknown authorizes nothing, measured API costs instead of
guesses, and the honest "the thesis may fail" stance. What reads as a personal project is the
identity story (F-f) and the append-only claim (F-b); both are configuration.

## Owner questions this review adds

- May stage 3 try creating one workspace-level service principal (and an OAuth secret) on Free
  Edition? Recommended, since it gives `prod` a `run_as`, CI real credentials and the agent a
  least-privilege identity.

Verdict: revise

1. Store the response as raw text in the envelope (or a sibling body file), hash that text, and parse
   it in bronze with `parse_json` to VARIANT or per-source Auto Loader streams; add the spark-local
   envelope test above (F-a).
2. Set `delta.appendOnly = true` on `gold.recommendations` and `gold.agent_runs`, rewrite "Delta
   enforces both" to say what each mechanism enforces, and add the `UPDATE`/`DELETE` rejections to
   the integration test (F-b).
3. Make `silver.forecast_hourly` the streaming table and `silver.forecast_daily` a materialized view,
   or state the stateless per-envelope computation (F-c).
4. Add bitemporal AUTO CDC to the alternatives, weighed clause by clause against `asof.visible`, and
   adopt it or say why not (F-d).
5. Move model scoring out of the `gold.signal` MV into a job task after `refresh`, or state how an
   alias change refreshes it; read `planning_information` in stage 3 to confirm incremental refresh
   (F-e).
6. Use `mode: development` and `mode: production`, set `run_as` and `permissions` explicitly, restore
   `grants` on schemas, volumes and the registered model, and correct the service-principal sentence
   to what the limits page says (F-f).
7. Either give CI credentials or mark `bundle validate` as `macos-local` until a credential-less run
   is measured (F-g).
8. Add job `health` duration rules and per-task `timeout_seconds` to `resources/jobs.yml` (F-h).
9. Mark the Files API compare-and-set and the quota-time Files API access as expected until measured,
   and add "or the rest of the month" to F13 (F-i, Premise).
10. Add the file arrival trigger and the PySpark custom data source over a UC HTTP connection to the
    alternatives with the reason for each choice (F-j).
