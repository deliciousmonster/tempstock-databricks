---
slug: ui
target: weather-signal
task: framing_review
round: 3
reviewed: 2026-11-17
plan: products/ui/plan.md, round 3 (50,877 bytes)
previous: products/ui/framing-r2.md (round 2, verdict revise, changes 2 to 7 and the managed-server section)
read_as: the panel for Lovelytics/CDW "Head of Anthropic Forward Deployed Engineering": sources connected, normalized into Databricks, and an AI application delivering one outcome, with Claude visible and the data governed
context: plan.md r3; framing.md r1; framing-r2.md; state/decisions.md ("On-demand Claude", "Managed MCP: owner enabled it"); evidence/2026-11-17/ui-design-r3/managed-mcp.log, managed-dbsql-write.log; scratch/plan-r2.md (test_app_grants.py row); products/agent/plan.md ("Identity, per surface"); the Lead's measurement, given in the brief and not kept as a log in the folder, that `account users` holds EXECUTE on the whole `system.ai` schema
reviewer: maintainer proxy, Claude Opus 5.5. The plan's author is also Claude, so this is a same-family review. No second opinion ran: no key file under ~/.config/developercrew/.
---

# Framing review, round 3: weather-signal ui

Every change from round 2 lands, and two of them with a measurement behind them that round 2 didn't
ask for. What's left is one thing, met twice. The plan says U1 holds for "every surface the product
deploys" and puts the one surface that can write, the `dbsql` beat, under a human control: the
presenter reads each statement and approves only `SELECT`s. And the App's grant row says "nothing
else" while every principal in the workspace, the App's and the agent's included, inherits EXECUTE
on all of `system.ai` from `account users`. For this panel, governed data under Claude is the
question the role is hired to answer, so how the plan bounds `dbsql` is the part of the demo they'll
push on. Both fixes are small and neither needs a new design. No `check.json` exists in the folder,
so `designVerdict` was not set.

## Round 2's changes against round 3

**2. A clock for the browser test: met.** `wsNow()` reads `window.WS_NOW`, unset in production, and
the test sets it before `app.js` loads. Measured on a model of the page: 0 mismatches with the seam,
10 on the real clock, and the "stale renders verified" mutation turns 4 red (`browser-seam.log`).
Hash routing replaces `pushState`, which throws on `file://`, and has its own mutation.

**3. `CADENCE` keys and the measured view: met.** `CADENCE` is keyed by the four `source` strings
the foundation writes, `test_sources.py` pins them, and `test_ui_views_dev.py` asserts every `dev`
source is a key. The view in the plan is the SQL that ran (`v_ui_sources.sql`, 3.8 s, 15 rows), and
it fixes things round 2 didn't see: the 500-for-100 overcount, the update state, gold shown by
freshness only. `unlabelled source` is never hidden.

**4. `fn_ui_status` and the state at call time: met.** Five functions, the list pinned at five, and
the local server's tools return `integrity` per row, computed by `integrity.state` at call time.
Measured: the `dev` row comes back `awaiting` and a `DROP` in a `DATE` parameter comes back `FAILED`
(`mcp-local-r3.log`). The `CLAUDE.md` line tells Claude to take the state from those tools and never
derive it, and "What this does not do" says Claude repeating it faithfully is shown, not proven,
which is the honest limit. The missing "Identity" section is replaced by U1's rows. The managed and
local tool sets no longer need to match, since the managed path is now `dbsql`, which has no tool
set of ours.

**5. The trace search bound: met.** Summaries are carried forward from the previous snapshot and
only new trace ids are searched; the first build after a deploy may hit the 60 s bound and retries
next hour. The per-hour cost is marked expected, not measured.

**7. The export never shows verified: met.** The badge is the state now; beside it, "at snapshot,
08:15 UTC: verified", which never colours the badge. The header and walkthrough step 6 say so.

**The managed server and the story: settled by the owner.** The owner enabled managed MCP, the UC
functions endpoint still refuses, and the plan measured `dbsql` answering in 0.75 s and reading the
throwaway `fn_ui_*` in 1.4 to 2.0 s. `dbsql` primary for the governed read and the local server for
the state is the order round 2 asked for. Genie's MCP service is optional and puts Databricks' model
between Claude and the data only in the step labelled as Genie's, which is the right place for it.

## Changes

1. **Bound the beat by identity, not by the presenter's eye.** Measured: `dbsql` runs whatever SQL
   it's handed as the caller, and a `CREATE TABLE` through it succeeded in 4.7 s
   (`managed-dbsql-write.log`). The beat's caller is the owner, who owns the catalog and can write
   anywhere. The plan's control is Claude Code's per-call prompt, with U-q's rule that the presenter
   approves only a `SELECT` he has read and denies what he can't judge. That rule has no test, rests
   on reading SQL on camera under time, and is the only thing standing between a model and a write
   in the one beat where the panel watches Claude act on governed data. The pending gateway policy
   would bound it, but it's expected from the service's own text, not measured, and it's the owner's.

   The bound that this plan can set itself is the caller. Have `.mcp.json`'s `databricks-sql` (and
   `databricks-genie`, and the local server's profile) authenticate as a read-only principal,
   `weather-signal-reader`: `USE CATALOG`, `USE SCHEMA`, `EXECUTE` on `fn_ui_*`, `SELECT` on the six
   views, `CAN_USE` on the warehouse, `CAN_RUN` on the Genie space, and EXECUTE on `system.ai` by
   inheritance. The foundation already created a second principal on Free Edition, and the agent plan
   holds one for the agent, so a third is a small step (expected; its M2M token being accepted by
   `/ai-gateway/mcp-services/` with the `ai-gateway` scope is not measured and is the first probe to
   run). Then U1's last row reads "`dbsql` runs as the reader, whose grants are the App's plus
   `EXECUTE` on `fn_ui_*`", and a test in `test_mcp_managed.py` sends `CREATE TABLE` and `INSERT`
   through `dbsql` as the reader and expects both refused, beside the read that succeeds. A mutation
   that points the profile back at the owner turns it red. The per-call prompt stays as a second
   control, no longer the only one.

   If the gateway refuses an M2M token, say so with the log, keep the owner as caller, and make the
   control mechanical: a `PreToolUse` hook in the repository's `.claude/settings.json` that denies
   `execute_sql` unless the statement parses as one `SELECT` or `WITH ... SELECT` (sqlglot), with a
   unit test over a `CREATE`, an `INSERT`, two statements in one string and a comment-hidden write.
   That's weaker than identity, since it parses the model's text, and the plan should say so.

   Either way it gives the panel something to watch. Step 5 already shows the App's grants; showing
   one write refused through Databricks' own MCP service, as the principal Claude used, is the
   governance claim made on screen, and it costs one tool call.

2. **State what `account users` gives every principal, and test effective grants.** U1 says the
   App's principal holds the listed grants "and nothing else", and the "Grants" table repeats it. As
   measured by the Lead, `account users` holds EXECUTE on the whole `system.ai` schema, so the App's
   principal, the agent's and the reader above all inherit `dbsql`, `genie_one_mcp`, the other nine
   services and the `system.ai` model endpoints. The App and agent have no code path that calls
   them, and `dbsql` acts with the caller's own grants, so for these principals it's another road to
   the SQL they can already run through the Statement Execution API, not more reach. That last part
   is expected from the service's text and should be measured, because it's what makes the
   inheritance harmless here.

   Present it as a platform default, in U1 and in the Grants table: a row per principal for
   "inherited from `account users`: EXECUTE on `system.ai`", with what each service could reach as
   that principal. Extend `test_app_grants.py`, whose probe App already acts as its own principal and
   tries `CREATE TABLE` and `INSERT` through the warehouse (`scratch/plan-r2.md`), to read effective
   grants rather than direct ones, and to send the same `CREATE TABLE` through `dbsql` with the probe
   App's token, expecting refusal. Include `workspace.default` among the schemas it tries, since
   `account users` may hold `CREATE` there on Free Edition (expected, not read). Ask the agent slug to
   carry the same row for `weather-signal-agent`; it's not this plan's to change. Revoking the
   schema-wide grant, if Databricks allows it on `system.ai` at all, is the owner's and belongs in
   "Open for the owner", not in this design.

## Checked and left as they are

- The evidence cut keeping the latest two outlooks: 167 of 168 cards (P 24) and 162 of 163 (P 30),
  the miss explained as a date that first appears at horizon 6 (`cut-model.log`).
- U2's `written_at` comparison, the minus 5 minute bound and ISO-with-`Z` timestamps: 23 of 23 cases
  agree in Python and JS under two time zones, and each mutation turns cases red
  (`integrity-r3.log`).
- The App in its own bundle with no `run_as`, both bundles validating on `dev` and `prod`, and
  `test_bundle_validate.py` checking the shared variables agree.
- Snapshot degradation over 4 MB instead of refusal, and `mlflow-skinny` and `mcp<2` out of the
  wheel's core.
- The unmeasured cold `dbsql` call, the Claude Code turn and the trace URL form, each named with who
  measures it and how.

Verdict: revise
