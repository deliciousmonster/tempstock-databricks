# UI design review, round 2

Target: weather-signal/ui. Plan: `plan.md` (round 2). Foundation 8265e9e. Profile `weather-signal`, dev read-only.
Every must-fix below is pending reproduction by a separate skeptic; none binds until then. Measured and expected are marked.

## Must-fix

### M1. The Claude Code beat cannot answer the guard question (walkthrough step 4)

The MCP tool set is four `fn_ui_*` functions. None returns integrity. The U2 rule (`verified`, `awaiting`, `stale`, `held`, `flagged`) is computed in Python and JS from `guard_state` and `read_at`, so the beat has no source for it. Step 4 asks "is the book guarded?" and the tools can only return call rows.

Reproduce: list the plan's `fn_ui_*` functions (MCP section) and grep each for `guard_state`, `post_verified_as_of`, `open_incident`. Expected: none. Fix: add `fn_ui_status()` that returns the same fields the render rule consumes, and run the fixture below against it too (a third implementation, so keep it a single rule in SQL and render only labels).

### M2. Walkthrough step 2 and the S9 / framing-7 row do not close

Step 2 shows "the previous hour's call for the same date". The snapshot and export keep the last `as_of` per (target_date, horizon). The previous hour's call is not in them.

Reproduce (measured on a model of the plan's cut, `evidence_cut.py`): 4 days of hourly `as_of`, latest outlook card date D at horizon 3. Evidence rows for D: `(11-15 23:30, h6), (11-16 23:30, h5), (11-17 23:30, h4), (11-18 14:30, h3)`. The 13:30 call for D at h3 is absent: `False`. Fix: either cut to last `as_of` per (target_date, horizon, day) or rewrite step 2 to "the previous day's call at the next horizon" and mark the row accordingly.

### M3. The 75-minute rule admits a negative age as `verified`; unparsable timestamps are inconsistent between Python and JS

Literal transcription of the U2 table, run from one fixture (`fixture.json`, `rule.py`, `rule.js`, measured):

| case | Python | JS | want |
|---|---|---|---|
| `read_at` 3 h in the future (viewer clock behind) | verified | verified | stale |
| `read_at` unparsable | ValueError | verified | stale |
| `post_verified_as_of` unparsable | ValueError | verified | awaiting |

The rule tests `now - read_at > 75 min`; a future `read_at` is negative, so it passes. A wrong-clock laptop shows `verified` on an old snapshot, which is the state the rule exists to prevent. JS `Date('garbage')` is NaN and every NaN comparison is false, so it falls through to `verified`; Python raises. The other seven cases (boundary 75:00 verified, 75:01 stale, `post == as_of` awaiting, null post, missing `open_incident`, held) agree in both.

Fix: treat `age < -skew` (say 5 min) or non-finite age or unparsable input as `unknown`, in one shared fixture both test suites read, with these three rows added.

## Should-fix

- `v_ui_sources` overcounts passed expectations (5 expectations x 100 rows gives 500), ignores pipeline update state (a partial, running or failed update looks clean), shows no gold expectations though the walkthrough says "bronze, silver and gold", uses qualified names, and a null `sha_ok` is counted as not bad (expected from reading; the view was built on dev and the counts above were measured).
- Outlook cards sit in `awaiting` under the :15 snapshot cadence for the first half of each hour (expected; arithmetic from :30 score and :15 snapshot). Say so in the card copy or the walkthrough.
- Prefer `written_at` on the call row over the Y+41/Y+60 timing argument. The argument holds on the hourly path (checked against the agent's late-start 20 min and 1260 s deadline), but it depends on a rule in another plan.
- The export goes grey after 75 minutes by construction. State it in the export's header.
- The browser test needs a controllable clock, or the 75-minute and future-clock cases cannot run.
- A size refusal at 4 MB should degrade (drop evidence rows to the cut) rather than fail the job. Modelled payload is 766 KB with evidence at 539 KB (modelled, not a real payload); the refusal is far from reached and the 0.5 MB estimate is about right.
- `app_prefix` is used in the app name but not declared as a variable. Declared in my validate scratch; the plan's resource file should declare it.
- The wheel's mlflow and mcp dependency placement is unstated (environment spec vs wheel extras).
- `pushState` with an absolute path throws `SecurityError` on `file://` (measured in headless Chrome); hash routing and `location.hash` work. The plan says only "classic script"; say hash routing for the export. Classic `snapshot.js` through `window.WS_SNAPSHOT` loads from `file://` (measured); `fetch` of a sibling file fails (measured, `Failed to fetch`).
- A naive `YYYY-MM-DD HH:MM:SS` timestamp parses in local time in JS (measured: 22:30 read as 05:30Z in America/Mazatlan). Emit ISO with `Z` only.
- A project `.mcp.json` triggers Claude Code's approval prompt; the beat should say so.

## Held under attack

- Y+41/Y+60 timing bound, `post_verified_as_of > as_of` (strict): `post == as_of` gives awaiting, null gives awaiting (measured, both languages).
- 75-minute boundary exactly: 75:00 verified, 75:01 stale (measured).
- Evidence cut arithmetic: about 259 rows holds.
- M3 from round 1 (`shown_action` null for signal_only): measured on dev, holds.
- The :15 snapshot has about 4 minutes of margin after :05 ingest and :30 score run times (expected).
- `bundle validate` with the plan's five resources (app, volume, dashboard, job, grants) passes on `dev` and, with the app removed, on `prod` (measured, CLI 1.26.0). With the app, `prod` fails: "apps do not support a setting a run_as user that is different from the owner", because the foundation's `prod` target has a `run_as` service principal. Expected consequence: the app is `dev`-only or the app resource goes under a target override. This is a must-resolve before any prod deploy but not a design break for dev, so it is listed here for the Lead to rule on.
- Local stdio MCP over UC functions: `calls_for_date`-style call SUCCEEDED in 1.3 s on a probe server I built with `mcp<2` (measured). A malicious `target_date` string (`x'; DROP`) is bound as a parameter and rejected as `CAST_INVALID_INPUT`, no injection (measured). `INT` parameters likewise.
- Function parameter binding with and without an explicit `type` both work (measured).

## Smaller change, abstractions

- The `fn_ui_*` set could be three functions (outlook, calls, runs) plus `fn_ui_status`; I found no case needing a fourth.
- Three renderers of integrity (SQL via MCP, Python, JS) is one more than needed. Compute the state once in SQL (`v_ui_status`) and let render code map to labels.

## Cleanup (measured)

Dropped `workspace.review_ui_r2b_s` CASCADE; `SHOW SCHEMAS LIKE 'review*'` empty. Deleted workspace folder `.bundle/review-ui-r2b-keys` (created by `bundle validate`); listing empty. No apps created. No warehouse statement left running. Local scratch in the session scratchpad `r2b/` only; nothing under `~/.claude`.

## Reproduction files

Scratchpad `r2b/`: `fixture.json`, `rule.py`, `rule.js` (M3), `evidence_cut.py` (M2), `size.py` (payload model), `exp/` (file:// test), `bun/` (validate), `srv.py` and `cli.py` (MCP probe).
