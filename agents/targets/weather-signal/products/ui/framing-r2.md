---
slug: ui
target: weather-signal
task: framing_review
round: 2
reviewed: 2026-11-17
plan: products/ui/plan.md, round 2 (55,361 bytes)
previous: products/ui/framing.md (round 1, verdict revise, changes 1 to 7)
read_as: the panel for Lovelytics/CDW "Head of Anthropic Forward Deployed Engineering": sources connected, normalized into Databricks, and an AI application delivering one outcome, with Claude visible and the data governed
context: plan.md r2; framing.md r1; state/decisions.md 2026-11-17 ("On-demand Claude: Claude Code + MCP on the Mac"); evidence/2026-11-17/ui-design-r2/*.log; weather-signal `foundation` at 8265e9e (src/weather_signal/ingest, by git grep)
reviewer: maintainer proxy, Claude Opus 5.5. The plan's author is also Claude, so this is a same-family review. No second opinion ran: no key file under ~/.config/developercrew/.
---

# Framing review, round 2: weather-signal ui

Round 2 takes all seven changes, and five of them land as asked. The export is one classic script
with uPlot's IIFE build; a browser layer loads it from `file://` and is aimed at the two mutations
that matter; sources have a view, a strip, a dashboard page and the walkthrough's first beat; the
trace summary carries Claude's tool use into the export; the duplicate keeps its flip. The Claude
beat follows the owner's decision of 2026-11-17 and holds U1, since the App still holds no Claude
credential.

The beat as written can't answer its own question, though. And the export, which the plan now
calls the panel's surface, will show every card as `unknown` from the moment the panel opens it.
Both are plan-level fixes. No `check.json` exists in the folder, so `designVerdict` was not set.

## The seven changes against round 2

**1. Export from `file://`: met.** "The static export" drops `type="module"` and `import`, vendors
`uPlot.iife.min.js` and keeps `load(route)` as the seam. `test_export.py` refuses the module tag
and `test_export_renders.py` carries the mutation. The plan says the export is the panel's surface.

**2. A browser test: met, with one gap in how it can pass.** `tests/ui/test_export_renders.py`
builds from `integrity_cases.json` and asserts badge text under headless Chrome `--dump-dom`. The
rule runs against the viewer's clock (S6), and `--dump-dom` gives no way to freeze it. A fixture
whose `read_at` is a fixed time renders every case `unknown: integrity as of` once it's 75 minutes
old, so the `verified`, `held` and `flagged` cases can't be told apart and the
"unknown to verified" mutation passes. Either the test stamps the fixture's `read_at` relative to
its own start, or `app.js` reads its clock through one seam (`window.WS_NOW`, unset in production)
that the test sets. State which in the test table.

**3. Sources on screen: met in shape; two details to pin.** `v_ui_sources`, `/api/sources`, the
Sources strip, a dashboard page and the 0:00 beat are all there, and the query ran on `dev` in
3.6 s. Two things the plan leaves loose:

- `ui.sources.CADENCE` is written in prose ("Alpha Vantage 1 h, Open-Meteo forecast 1 h, ERA5
  archive 24 h, Yahoo history none"). The foundation's `source` values are `alphavantage`,
  `open-meteo-previous-runs`, `open-meteo-era5` and `yahoo` (`foundation` 8265e9e,
  `ingest/sources.py` and `ingest/backfill.py`). Key `CADENCE` by those strings, and have
  `test_ui_views_dev.py` assert that every `source` in `dev`'s `raw_envelopes` is a `CADENCE` key.
  A unit fixture that shares a wrong key with `CADENCE` passes, and the strip then shows a real
  source as `not landed` beside an unlabelled row.
- The measured query isn't the plan's view. `sources-query.log` labels its kinds `known` and
  `expect` where the view says `known_at` and `expectations`, its expectation rows carry a null
  time where the view selects `update_at`, and the SQL that ran wasn't kept. Expectation `dataset`
  values come back catalog-qualified (`workspace.dev_silver.prices_daily`), so the strip needs a
  name rule. Rerun the view's own SQL at build and keep it beside the log.

**4. Decision 6's home and a Claude beat: placed, but the beat's question has no tool for half
of it.** The walkthrough asks "Why did the agent hold Thursday's call, and was the guard
satisfied?" and has Sonnet call `fn_ui_calls` and `fn_ui_status`. There is no `fn_ui_status`.
The functions are `fn_ui_outlook`, `fn_ui_calls`, `fn_ui_runs` and `fn_ui_sources`, and
`test_mcp_tools.py` pins the list at four. `fn_ui_calls` returns the audit problem and run outcome
but no guard input, so "was the guard satisfied" can only be answered by Claude guessing. Add
`fn_ui_status()` over `v_ui_status` and make the list five.

The same paragraph says Claude names the integrity state "by the same words the App uses". Nothing
gives it those words: the state is computed at render, in `integrity.state` and `integrityState`,
and neither function returns it. Claude would derive it from raw inputs, and a model that sees
`open_incident` false and no audit problem will say "verified" for a call U2 calls
`awaiting guard check`. The local server can fix this and the managed one can't: have each
`weather_signal.mcp` tool run `integrity.state` over its rows at call time and return the state
beside the inputs. That's the same Python, the same fixture file, and a call time that is render
time. Add the case to `test_mcp_tools.py` (a row with `post_verified_as_of == as_of` comes back
`awaiting guard check`), and a mutation that drops it.

A smaller inconsistency: U1's last row cites a section "Identity" that the plan doesn't have, and
the managed form exposes the foundation's three read functions as well as `fn_ui_*`, so the two
forms of `weather-signal` don't offer the same tools.

**5. Trace summary: met; its bound needs a measurement.** Tool names in order, input keys,
durations, `unavailable` never read as "no tools". The cost was measured on one trace (8.1 s). A
30-day window holds about 720 hourly runs, and one `search_traces` over all of them inside a 60 s
bound isn't measured; past it, U-g2 marks every row unavailable and the 1:45 beat loses its
summary. Traces don't change once written, so carry each summary forward from the previous
snapshot and search only trace ids not yet in it. Then the 60 s bound covers one hour's new
traces, not 30 days'.

**6. Duplicate hides a flip: met.** The `audit` CTE keeps every problem and adds `duplicate`;
the spark test, the builder test and a mutation cover it.

**7. Grey cards on the day: met for the walkthrough, reopened by the export.** The T-10 check is
there, and M2 now makes the newest hour `awaiting guard check` by design, with step 2 saying why.
But the export is built "that morning" and handed to the panel "to keep". Opened 75 minutes after
its `read_at`, which is every time the panel opens it, every card reads
`unknown: integrity as of <read_at>`. That's U2 working, and it means the one surface the panel
keeps never shows a call the guard verified. Keep the render-time state as the badge, and beside
it render what the rule said at `read_at`, labelled as such ("at snapshot, 08:15: verified").
That's a claim about the past, which U2 permits, and it puts the guard's evidence in the panel's
hands. One more row in `integrity_cases.json` and the browser test cover it.

## The local stdio server and the story the posting asks for

The decision reads "UC functions or the managed MCP server". The plan's default, a stdio server in
the wheel calling `fn_ui_*` through the Statement Execution API, is inside that wording. The
question is what the panel sees.

What the managed server would say that the local one doesn't: Databricks hosts the MCP endpoint,
Unity Catalog defines the tools from its functions and their comments, and the tool surface is
enforced by the platform, not by the presenter's code. For a Databricks partner hiring someone to
put Claude in front of customers' governed data, that is the sentence they'd want to hear, and the
plan measured that it's one toggle away (`mcp-probe.log`, -32602 "not enabled"). On identity the
two forms are equal: both run as the owner, who can write, and both get read-only from the tool
surface. The plan says so.

What the local server says that the managed one can't is change 4's fix above: the tool applies
the App's own integrity rule before Claude sees a row. A forward deployed engineer writing a small
MCP server so the model can't misstate the system's own invariant is also a story this posting
asks for.

So the local server is a sound default and shouldn't be cut; the order of the beat is what to
settle. If the preview is enabled, show `/mcp` with both servers: the managed one listing the UC
functions as Databricks serves them, the local one adding the integrity state. If not, the local
one alone, and the presenter says in one line why the managed server isn't on screen. The toggle
is a workspace setting and the owner's. The plan says the Lead puts it to him, and
`state/decisions.md` has no answer yet. Because it decides what the 2:30 beat shows, it should go
as a survey before build rather than at T-10, and the plan should name whether Free Edition offers
the toggle at all; that's expected, not measured.

The Claude half of the beat is still expected, not measured: no `claude --mcp-config` turn ran.
The stage 7 exit names it, which is the right place.

## Checked and left as they are

- FastAPI and one classic script, accepted in round 1 on condition of change 1; the condition is
  met and "What changes in PLAN.md" carries it.
- The in-App Explain button out, with the credential as the reason.
- The snapshot moved to minute 15 on the agent's A1c and A4 bounds.
- Genie's MCP endpoint left out: it would put Databricks' model between Claude and the data.

Verdict: revise
