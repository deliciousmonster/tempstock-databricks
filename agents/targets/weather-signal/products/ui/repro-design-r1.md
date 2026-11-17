# weather-signal ui: reproduction of design review round 1 (must-fix M1 to M5)

Reproduced against `plan.md` round 1 beside it, with my own scripts first; the first Reviewer's scripts in
`~/Developer/databricks/agents/evidence/2026-11-17/ui-review-r1/` were read after mine ran.
Foundation `8265e9e` (`~/Developer/databricks/weather-signal-foundation`), agent plan `../agent/plan.md`, profile `weather-signal`.
Round: 1 (reviewRounds 1). My scripts: `/private/tmp/claude-502/-Users-jrepp-Developer-databricks/5c423971-5878-4759-abd9-c73208af1385/scratchpad/rep/`.
Throwaway objects `review-ui-rep-*`, `review_ui_rep_*`: all deleted (see "Cleanup"). Nothing written under `dev_*`; no commit, nothing outbound.

| Item | Verdict |
|---|---|
| M1 key collision | reproduced |
| M2 `verified` before the guard reads the write | reproduced |
| M3 missing agent row shows the model's action | reproduced |
| M4 span id used as trace id | reproduced (id mix-up); URL form not rendered, see below |
| M5 stale snapshot still `verified` | reproduced |
| S4 snapshot size, 2 MB vs about 6 MB | reproduced as arithmetic on `dev` row widths; payload not built |

## M1. reproduced

Own bundle (`m1/`): a pipeline, a dashboard and a Genie space all keyed `weather_signal`, `databricks bundle validate -t dev`:

```
Error: multiple resources or scripts have been defined with the same key: weather_signal
  at resources.dashboards.weather_signal / resources.genie_spaces.weather_signal / resources.pipelines.weather_signal
```

Control, same files with the dashboard and space keyed `ui_dashboard`, `ui_genie`: `Validation OK!`.
The foundation does key `pipelines.weather_signal` (`resources/pipeline.yml:4`), and the plan keys `dashboards.weather_signal` and
`genie_spaces.weather_signal` (`plan.md` lines 305 to 307). Measured with the real CLI; the foundation's own bundle was not merged with the plan's
`resources/ui.yml`, which does not exist yet.

## M2. reproduced

`m2_timeline.py`, run with `PYTHONPATH=. .venv/bin/python` inside the foundation: the foundation's own `guard.check.run` over its `FakeCatalog`
(`tests/unit/fake_catalog.py`, `guard_world.world()`, both guarded tables), with `v_guard_hold`'s logic from `setup.py` and the plan's U-d rule.
Source facts read: the cron `0 30 * * * ?` runs `guard` (pre), `refresh`, `score`, `check` (post) as one job (`resources/jobs.yml`), and
`post_verified_as_of` is set only by `check.py:35` in the post phase; `grep post_verified_as_of agent/plan.md` finds nothing.
Timeline (UTC, executed):

```
12:30 pre   signal pass, recommendations pass
12:31 post  signal pass, recommendations pass        (score wrote the signal at :30)
12:40       agent writes recommendations for as_of 12:30; 12:45 an unrecorded UPDATE on recommendations by another user
13:02 snapshot builds: open_incident False, post_verified_as_of 12:30 -> call as_of 12:30 renders: verified
13:30 pre   recommendations: incident (tamper from version 5: 5 UPDATE by someone)
13:31       v_guard_hold now held
```

The call renders `verified` at the snapshot with an unexamined, tampered commit on the table that carries it; the guard sees it 88 minutes later.
Measured over the foundation's code and a fake catalog, not on `dev`.

## M3. reproduced

Own fixture on the warehouse (`5614ef5d495acf76`, state `RUNNING`, 30 s wait with `CANCEL`, `m3.sql`): one signal row (`buy`, 2026-11-18 14:30, horizon 6),
an empty recommendations source, the plan's `FULL OUTER JOIN` and `coalesce(r.action, s.action)`:

```
[['2026-11-18T14:30:00.000Z', 'signal_only', None, 'buy']]     (as_of, source, agent_action, shown_action)
```

`shown_action = buy` with `source = signal_only` and no agent action. The plan colours the outlook by `shown_action` (`plan.md` line 327)
and marks U-f "n/a". Measured on the plan's expression over a values fixture; no table was read or written.

## M4. reproduced for the id; URL form not rendered

Id (`m4.py`, `m4b.py`, MLflow 3.18.0 against the workspace, experiment `/Shared/review_ui_rep_exp`):

```
span_id fbf55d4eed58021b | trace_id tr-f4ec2943f0cd5fcc965d17187360b411
get_trace(trace_id): True      (after the async queue flushed; the first call, at once, returned no spans)
get_trace(span_id):  False     (INVALID_PARAMETER_VALUE: Invalid request id: fbf55d4eed58021b ... Request id must map to a trace)
```

`plan.md` "Trace links" says `trace_id` is "the agent's span id". The agent plan says only that `trace_id` "comes from the run's own MLflow span"
(lines 623, 739), so a literal reading stores the 16-hex span id, which no trace route can open. The review's note that the plan also needs
a scheme on `DATABRICKS_HOST` was not re-run by me.

URL form: not rendered. Headless Chrome (`Google Chrome.app`, `--headless=new --dump-dom` and `--screenshot`) did not start in this sandbox
(`bootstrap_look_up ... Permission denied (1100)`; even `https://example.com` returned nothing), and I did not disable the sandbox. A headless
profile would also hold no workspace sign-in, so it would have reached the login page rather than the trace view. The two URL forms are
unverified: `.../ml/experiments/<id>/traces?selectedEvaluationId=<trace_id>` (the plan) and `.../traces/<trace_id>` (the review's alternative).
The experiment and trace I created are deleted, so opening either form in a signed-in browser needs a new trace.

## M5. reproduced

`test_m5_integrity.py`, run with the foundation's pytest: the plan's U-d rule and U-b flag transcribed literally (the plan's `integrity` module does not
exist yet). Payload with `open_incident = false`, `post_verified_as_of = call as_of`, `built_at` 100 minutes before the read:

```
age min 100 stale: False state: verified
```

The assertion `state == "unknown"` fails (`- unknown + verified`).
Under the rule as written, the state is computed from the frozen payload and U-b's 2 h `stale` is a separate flag that does not change it, so
a snapshot 100 minutes old (one missed run) still renders `verified`. U-a's "last good copy in memory" has no age bound at all, and the static
export carries the payload unchanged. Measured on the transcribed rules, not on a built App.

## S4 (size claim). reproduced as arithmetic

Read-only on `dev` (one statement, `sz.sql`, succeeded inside the 30 s wait): `gold.signal` 21 rows (3 distinct `as_of`, seven horizons),
`gold.recommendations` 2 rows, average `to_json(struct(*))` length 397 bytes for a signal row and 206 for a recommendation row, average rationale
2 characters (the two recommendation rows are test rows, so `dev` has no real rationale to measure).
30 days of hourly `as_of` at seven horizons is 30 x 24 x 7 = 5,040 evidence rows. At 397 + 206 bytes that is about 3.0 MB before any rationale;
rationale up to 600 characters (agent plan line 362) adds up to 3.0 MB, so 4.5 to 6.1 MB at 300 to 600 characters (expected, not measured).
The "under 2 MB" claim does not hold if evidence is one row per hourly `as_of` and horizon. It does hold only if evidence is cut to the last `as_of`
per (target_date, horizon), as the review suggests. The plan's own "measured at build" leaves that open, and the snapshot builder does not exist.
`dev` holds 3 `as_of` values, so the snapshot cannot be built to size here.

## Cleanup

Deleted before reporting: experiment `/Shared/review_ui_rep_exp` (id 1783123830776381, `lifecycle_stage: deleted`, its one trace goes with it);
workspace folder `.bundle/review-ui-rep-keys` created by `bundle validate` (listing shows none left); the two scratch Chrome profiles. No App,
schema, view, volume, Genie space or dashboard was created. No statement was left queued; the warehouse was `RUNNING` throughout and the two
statements ran inside 30 s. The history load and the break review against `dev` were not touched (two read-only statements, no writes).
