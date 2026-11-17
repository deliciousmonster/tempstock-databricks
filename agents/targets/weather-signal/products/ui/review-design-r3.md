# UI design review, round 3

Target: weather-signal/ui. Plan: `plan.md` (round 3). Foundation 8265e9e. Profile `weather-signal`, dev read-only.
A must-fix binds only once a separate skeptic reproduces it. Measured and expected are marked.
Scratch: session scratchpad `r3/` (`imp.py`, `cold.py`, `timeline.py`, `probe.py`, `pol.json`).

## Must-fix

### M1. `integrity.state` raises in Python and rolls over in JS on a well-formed impossible date

The Item map row "future/unparsable/naive timestamps -> unknown in Python and JS" does not close. `ts()` in
`integrity.py` raises `Unreadable` only when the regex misses. A string that passes the regex but is not a
date (`2026-13-45T10:00:00Z`, `2026-02-30T19:15:00Z`) reaches `datetime.fromisoformat`, whose `ValueError`
is not an `Unreadable`, so `state()` raises. JS `Date.parse` gives NaN for month 13 (unreadable, correct)
but reads Feb 30 as Mar 2 (V8 accepts days to 31), so the two languages disagree. The 23-case fixture has
no such row, which is why "agree on every one" holds.

Reproduce (measured):

    cd ~/Developer/databricks/agents/evidence/2026-11-17/ui-design-r3
    python3 /private/tmp/claude-502/-Users-jrepp-Developer-databricks/5c423971-5878-4759-abd9-c73208af1385/scratchpad/r3/imp.py integrity_cases.json /tmp/imp.json

    2026-13-45T10:00:00Z  python3 -> ValueError: month must be in 1..12, not 13
    2026-13-45T10:00:00Z  node    -> unreadable
    2026-02-30T19:15:00Z  python3 -> ValueError: day 30 must be in range 1..28 for month 2 in year 2026
    2026-02-30T19:15:00Z  node    -> stale   (want unreadable)

Reach is low (the platform writes these timestamps; expected, not measured), but the plan states the rule
as total and tests it as total. Fix: catch `ValueError` in Python, and in JS round-trip the parsed date
(`new Date(t).toISOString()` against the input's date part) or validate fields; add both strings to
`integrity_cases.json` so both suites read them. `2026-11-17T24:00:00Z` reads as `stale` in both languages
(valid under some ISO profiles); decide it and add the row.

## Should-fix

- **U1 policy is not settable from here (measured and read).** Documented as `system.ai.dbsql_policy` with
  `disallow_writes`: UI-only, needs the Unity Gateway Service Policies preview and MANAGE on the MCP service.
  This identity has neither; CLI 1.26.0 has no API for it. A UC ABAC DENY policy cannot deny EXECUTE (only
  MANAGE_ACCESS_CONTROL; the create call returned that error and no policy was made), and `account users` hold
  EXECUTE on `system.ai`, which I cannot revoke. So "the owner's policy" is right but unverified, and no
  policy-based way to deny `dbsql` to the two service principals exists from here. The legacy `/api/2.0/mcp/sql`
  endpoint is documented as bypassing policies (read, not measured). The plan's U-q row (presenter approval) is
  the only control that stands; say so in the U1 row and the beat, and keep the local stdio `weather-signal`
  server as the fallback it already is.
- **The App bundle is validated with one `uc_securable` view resource** (`v-ui-calls`, `app-databricks.yml`);
  the plan lists six views. Validate with all six (read from the file; not run with six).
- **Wheel contents.** `app/static` is outside the package path; the plan does not say how the App gets it. Run
  `uv build --wheel` and list it (not done this round).
- **Carried trace summaries** keep an `unavailable` summary indefinitely unless a later search replaces it
  (expected from reading the plan's carry rule); give it an age limit.
- **A rewound viewer clock** shows the export as `verified` for up to 5 minutes by the skew allowance; state it
  next to the 75-minute header.
- **No escaping rule** for rationale text and the hash route; say textContent only and decode the hash once.
- **`ui` volume** has no `prevent_destroy` in prod.
- **`audit_problem` `[]`** is truthy in JS and falsy in Python; the fixture has null only. Add the row.
- **Newest outlook is always `awaiting`** at the card (`timeline.py`, a schedule model of foundation
  `jobs.yml`: the latest outlook's call is never `verified`, because its check label trails its write). The
  plan states this; the beat step 4 copy should too.

## Item map, by row

| Item | Verdict |
|---|---|
| `fn_ui_status`, call-time integrity | holds in the local MCP run (`mcp-local-r3.log`, read); the managed `dbsql` path returns inputs, which the plan says |
| two-outlook evidence cut, 167/168 and 162/163 | holds; reproduced on the model (`cut_model.py`, pandas via uv), a model and not a payload |
| `written_at` comparison | holds; set server-side at `merge.py:25` (`current_timestamp()`) |
| future / unparsable / naive timestamps | future, unparsable-by-regex and naive hold in both languages; **M1** for the rest |
| separate App bundle, both validates | logs read; main passes, App passes with one view (see should-fix) |
| `v_ui_sources` | the SQL in the plan matches `v_ui_sources.sql` apart from placeholders; `sources-r3.log` shows 15 rows, `prices_daily` 100, update COMPLETED (read, not rerun) |
| carried trace summaries | see should-fix |
| hash routing, clock seam | `browser-seam.log` read; not rerun |
| `read_at` badge | holds by the rule's cases (future 6 min and 3 h stale, 4 min verified) |

## Measured this round

- Cold `system.ai.dbsql` call, warehouse STOPPED when I looked: `initialize` 0.6 s, then `execute_sql`
  with `query` (not `statement`) `SELECT 1` returned `SUCCEEDED` in 4.8 s including the start; warehouse
  RUNNING afterwards. One call, no queue. This is a serverless 2X-Small, so the plan's 60 s T-10 bound is
  loose for it. Earlier in the session the warehouse was RUNNING and I took no cold number.
- The policy API: see the U1 should-fix.

## Cleanup (measured)

No `review-ui-r3-*` or `review_ui_r3_*` schema, app or policy exists (`SHOW SCHEMAS`, `apps list`); the policy
was never created. Nothing under `~/.claude` written by this review. No commits, nothing outbound.
