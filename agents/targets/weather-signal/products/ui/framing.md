---
slug: ui
target: weather-signal
task: framing_review
round: 1
reviewed: 2026-11-17
plan: products/ui/plan.md, round 1 (44,678 bytes)
read_as: the panel for Lovelytics/CDW "Head of Anthropic Forward Deployed Engineering": does the demo show sources connected, normalized into Databricks, and an AI application delivering one outcome, at enterprise grade
context: brief.md; ../../PLAN.md; state/decisions.md; foundation/framing-r3.md; agent/framing-r3.md; gateway-probe/findings.md; foundation and agent plan.md by grep; weather-signal-foundation at 8b5e2cd, setup.py
reviewer: maintainer proxy, Claude Opus 5.5. The plan's author is also Claude, so this is a same-family review. No second opinion ran: no key file under ~/.config/developercrew/.
---

# Framing review, round 1: weather-signal ui

Its premise holds. Five owner-owned views carry the guard and audit joins once, and every surface
reads only them; the App runs as a principal that can read five views and write nothing; an hourly
snapshot takes the warehouse out of the App's path. Any panel that's watched a Databricks demo die
on a cold warehouse will notice that last one. Its grants, failure table and measured probes
are at the foundation's standard.

What it misses is the panel itself. It says nobody outside the workspace gets in, so the panel
sees the static export or a screen share, and the export is the one surface they can open without
the owner in the room. As designed, it won't run from a file (change 1). On screen, the demo shows
the outcome and the integrity of each call, but not the sources it was connected to (change 3), and
not Claude doing anything a viewer can watch (changes 4 and 5).

No `context.md` or `UPSTREAM-PRACTICE.md` exists for this target, which is the account's own; the
plan's "Platform APIs called" stands in, and its only upstream primitive, the embedded published
dashboard, is weighed in Alternatives. No `check.json` exists in the folder, so `designVerdict` was
not set.

## The designer's two open choices

**FastAPI and static pages instead of React: accept.** The posting names Python and asks for
working AI applications on Databricks; it doesn't name a front-end framework, and nobody on that
panel scores a demo on whether its three views were built with React. What they'd score is a page
that loads and a call whose evidence holds up. Adding a Node build would put a second toolchain in CI for
three views and would break the export's file-for-file reuse. React was the Lead's proposal in
PLAN.md, not an owner decision (`state/decisions.md` has no line for it), so an edit to PLAN.md "API
and UI" with the reason is enough; a survey isn't needed. It's conditional on change 1,
since "no build step" as written means ES modules, and ES modules are what break the export.

**"Sonnet on demand" left to a separate slug: accept the split, but the plan gives the wrong reason
and leaves the owner's decision with no home.** The plan says an explaining App needs "its own route,
budget and identity". It's the credential that blocks it. The agent's gateway provider is relayed:
it stores no credential and forwards each caller's Anthropic OAuth token (`gateway-probe/findings.md`,
step 1). An App on Databricks holds no Claude token. Its options are an Anthropic API key (none has
been entered, and the probe recorded "no key may be entered"), the owner's OAuth token copied into
the App's secrets, an open-weight model (not Claude), or a request row the Mac's worker answers,
which makes the App write and ends U1. Each is the owner's call, and none of them belongs in this slug; they're outside what a UI plan can settle. The
deferral is right; the reason is wrong.

Decision 6 ("Haiku 5.5 hourly, Sonnet on demand") does need a home before the presentation, though.
As planned, the walkthrough's one live AI moment is Genie, which is Databricks' model, in a demo for
the head of Anthropic forward deployment. Claude shows up as stored text and a trace link.

## Changes

1. **The export can't run from `file://` as specified.** The plan routes data around the `file://`
   block with `snapshot.js` and misses that module scripts hit the same block. Measured on this Mac,
   Chrome 157 headless, a page from `file://` with `snapshot.js`, a `<script type="module">` that
   imports a second module, and a classic script: the classic script ran, the module didn't, and the
   console logged "Access to script at 'file:///.../app.js' from origin 'null' has been blocked by
   CORS policy". With `--allow-file-access-from-files` the module ran, so CORS is the cause. Fix it by writing
   `app.js` as one classic script with no `import`, vendor uPlot's IIFE build, and keep `load(route)`
   as the seam. Say in the plan that the export is the panel's surface, not only the fallback, since
   "What this does not do" already makes it so.

2. **No test reaches the browser, where U2 is enforced.** U2 says the App renders three states and
   unknown never renders as verified. Every test in the table stops at the JSON. Change `app.js`
   so it maps `unknown` to the verified badge, or drop the banner, and all seventeen still pass. Add
   one front-end layer: `tests/ui/test_export_renders.py` builds the export from a fixture snapshot
   holding a verified, a held, a flagged and an unknown call, loads `index.html` from `file://` in
   headless Chrome (`--dump-dom` needs nothing but Chrome; Playwright for Python if interaction is
   wanted), and asserts each card's badge text, the notice and the static banner. It should fail on two mutations, the
   `unknown` to verified mapping and `type="module"` on the script tag (change 1 then fails here). It runs on
   macos-local now, linux once stage 8's workflow installs Chrome.

3. **The sources aren't on screen.** The first half of what the owner said the role does is "connect
   multiple data sources, normalize it via ingestion to databricks". As planned, the walkthrough opens on the
   outlook and closes on the bundle; no beat shows Open-Meteo, Alpha Vantage and Yahoo landing,
   when each last landed, or what the pipeline's expectations passed. Add `gold.v_ui_sources`: per
   source, the latest `fetched_at` and `known_at` from the silver envelopes (foundation plan,
   "Lineage": `source`, `request` and `fetched_at` stand in where the Mac's and jobs' writes carry no
   platform lineage), rows landed in the last 24 h, and expectation pass and fail counts aggregated
   from `ops.pipeline_events` (counts only, so the App sees nothing of `ops` itself). It goes into the
   snapshot, `/api/status`, a "Sources" strip on the outlook, and a first dashboard page. A beat at
   0:00 of the walkthrough would show three sources landed this hour, normalized through bronze, silver and
   gold, expectations green, then the outlook. `test_ui_views.py` and `test_ui_views_dev.py` pin its
   columns; a source whose last landing is past its cadence renders stale, not absent.

4. **Give decision 6 a home and the walkthrough a Claude beat.** In this plan: restate the
   deferral's reason as the credential (above); name the follow-on slug and make `v_ui_*` its read
   surface; and hold one walkthrough beat for it, taken from Genie's time. Of the paths, the one that needs no new
   credential and keeps U1 is the MCP slug stage 7 already names: Claude Code on Sonnet, on the Mac,
   on the owner's subscription, reading the same views through Unity Catalog functions or the managed
   MCP server, asked "why did the agent hold Thursday?" on screen. That'd be Sonnet on demand in the
   setting the posting names (Claude Code, MCP, governed data). An in-App "Explain" button is the
   other path and waits on the owner's credential answer. It's the Lead's to put that choice to the
   owner as a survey now, since it decides whether stage 7's exit's reachable.

5. **The evidence view loses the agent's tool use outside the workspace.** "Open trace" needs the
   viewer's `CAN_READ` on the experiment. In the export and to anyone but the owner it goes nowhere,
   and the trace is where Claude's tool calls are: the inputs it read, the order, the submit. For
   this panel that's the most Anthropic-specific evidence in the system. Carry a trace summary in
   the snapshot for the 30-day evidence window: tool names in order, each tool's input keys,
   durations, tokens and route. Read it from the `v_ui_trace` view the plan already names if the
   agent's stage 5 probe lands traces in UC tables, else with MLflow `search_traces` as the runner in
   the snapshot job. Add a U row for "summary unavailable" (renders "trace not in snapshot", never an
   empty list read as "no tools called") and extend `test_snapshot_builder.py` with it.

6. **A duplicate hides a flip.** `v_ui_calls` sets `audit_problem` to `'duplicate'` whenever
   `copies > 1`, so a duplicated key where one copy is a `flip` shows only "duplicate". The
   foundation's audit view emits a problem per copy (`weather-signal-foundation` 8b5e2cd,
   `src/weather_signal/setup.py`, the `v_recommendation_audit` statement: `copies`, then `no_signal`,
   then `flip`). U2 says flagged calls are named. Don't pick one; keep both: `concat_ws(',', collect_set(problem))`
   with `duplicate` added when `copies > 1`. Fixture: two copies, one `flip`; the row carries both.

7. **Every card may be grey on the day.** On `dev` every call renders `unknown` because
   `post_verified_as_of` is null (measured). It's the rule working, as the plan says, but a
   demo whose seven cards all read "unknown" has to explain it instead of showing it. Add to the T-10
   check: `v_ui_status` reports `verified` for the latest `as_of`. If it doesn't, the 1:00 beat
   names the reason from the banner. It's runbook text, not code.

## Checked and left as they are

- U1's three parts and the mutations against them; the App principal reading through owner's views
  with no base-table grant matches Unity Catalog's view ownership model and the probe's refusal on
  an ungranted table.
- The snapshot at minute 2 sits after the agent's 1260 s bound and before the :05 ingest.
- The dashboard's `embed_credentials: false`, and Genie claimed as no more than a demo of governed
  query.
- Starting the App on demand over a daily launchd restart.
- Test layers otherwise fit: unit for pure logic, local Spark for views, `TestClient` for routes, and
  `dev` integration for grants, datasets and the job.

Verdict: revise
