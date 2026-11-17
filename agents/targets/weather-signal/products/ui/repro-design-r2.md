# weather-signal ui: reproduction of design review round 2 (must-fix M1 to M3)

Reproduced against `plan.md` round 2 beside it, with my own scripts. I read the must-fix text of `review-design-r2.md` before writing them, since that is the brief; I did not open the first Reviewer's `r2b/` scratch files and have not.
Foundation `8265e9e` (`~/Developer/databricks/weather-signal-foundation`), profile `weather-signal`, CLI 1.26.0.
Round: 2 (reviewRounds 2). My scripts: `/private/tmp/claude-502/-Users-jrepp-Developer-databricks/5c423971-5878-4759-abd9-c73208af1385/scratchpad/rep2/` (`m1.py`, `m2.py`, `cases.json`, `rule.py`, `rule.js`, `ra/`, `ra2/`).
No Databricks object was created except two bundle workspace folders that `bundle validate` makes; both deleted (see "Cleanup"). No commit, nothing outbound, nothing under `~/.claude`.

| Item | Verdict |
|---|---|
| M1 the Claude beat has no source for the integrity state | reproduced, with a worse form: the plan names a tool it never defines |
| M2 step 2's "previous hour's call" is not in the evidence cut | reproduced (6 of 168 cases hold) |
| M3 negative age and unparsable timestamps | reproduced; the Python and JS divergence reproduced |
| should-fix: prod `bundle validate` on the App's `run_as` | reproduced; blocks a prod deploy of the combined bundle, not dev |

## M1. reproduced

`python3 -I m1.py` reads `plan.md`. Measured:

```
defined in the functions paragraph: ['fn_ui_calls', 'fn_ui_outlook', 'fn_ui_runs', 'fn_ui_sources']
named but not defined: ['fn_ui_status']
v_ui_calls columns carrying guard inputs: []
open_incident / post_verified_as_of / guarded_tables / read_at in the functions paragraph: False
```

The four defined tools read `v_ui_calls`, `v_ui_runs`, `v_ui_sources` and the outlook view; the guard inputs live only in `v_ui_status`. The only integrity input a call row carries is `audit_problem`, so `flagged` is reachable and `held`, `awaiting` and `stale` are not. The foundation's three functions (`fn_agent_inputs`, `fn_forecast_index`, `fn_prices`, `setup.py:88-100`) return no guard column either (read, not run; the managed form lists them).

The plan then names the missing tool twice: the Claude beat ("Sonnet calls `fn_ui_calls` and `fn_ui_status`") and walkthrough step 4. The test row says the tool list is "exactly four", so a fifth `fn_ui_status` also fails `test_mcp_tools.py` as written. Read from the plan; the Claude half was not run, which the plan says too.

The reviewer's fix (a `fn_ui_status()` over `v_ui_status`, state computed once) is a design choice and not part of the reproduction.

## M2. reproduced

`.venv/bin/python -I m2.py`, using the foundation's own `asof.decision_day`, `asof.horizons` and `asof.target_date` to generate `(as_of, target_date, horizon)` rows for four days of hourly `:30` grid points, then the plan's cut: last `as_of` per (`target_date`, `horizon_days`) for dates in the last 30 days and the outlook. Worked case, latest `as_of` 2026-11-17 14:30, card date 2026-11-20 at horizon 3:

```
evidence row 11-14 23:30 h 6
evidence row 11-15 23:30 h 5
evidence row 11-16 23:30 h 4
evidence row 11-17 14:30 h 3
13:30 call for 2026-11-20 at h3 present: False
```

Sweep over every possible latest `as_of` on the last day (24 hours, every outlook card):

```
P=24: previous-hour call for the same date present in evidence: 6 of 168
P=30: previous-hour call for the same date present in evidence: 6 of 163
```

The six hits are the 00:30 grid point, where the previous hour is the prior day's 23:30, which the cut keeps as that day's last. Step 2 ("open the previous hour's call for the same date to show `verified`") has data in the snapshot and the export for about one hour in 24. The plan's other route, `GET /api/calls/{as_of}/{target_date}`, falls back to the live warehouse for rows not in the snapshot; that path exists, but it is the warehouse path the plan says the main pages never wait on. The model uses the foundation's grid and horizon rules, not a real payload; the cut is transcribed from the plan's sentence.

## M3. reproduced

`cases.json` holds one fixture; `rule.py` and `rule.js` are literal transcriptions of the U2 table (order as written, `now - read_at > 75 min`, `post <= as_of`). `now` is 20:00Z. Same fixture, both languages, measured (`python3 -I rule.py`, `TZ=UTC node rule.js`):

| case | Python | JS | want |
|---|---|---|---|
| `read_at` 3 h in the future | verified | verified | stale |
| `read_at` 6 min in the future | verified | verified | stale (my tolerance; the table is silent) |
| `read_at` unparsable | `ValueError` | verified | stale |
| `post_verified_as_of` unparsable | `ValueError` | verified | awaiting |
| `as_of` unparsable | `ValueError` | verified | awaiting |

The rows that agree and match the table, both languages: clean `verified`; 75:00 `verified`; 75:01 `stale`; `post == as_of` `awaiting`; null `post` `awaiting`; null `read_at` `stale`; `guarded_tables` 0 and a missing `open_incident` `not_set_up`; `open_incident` `held`; `audit_problem` `flagged`.

The `want` column is my reading of the rule's purpose (U-b: "unknown authorizes no claim of integrity"); the plan's table does not list a future `read_at`. The 3 h case is wrong under any reading, since it is the state M5 round 1 was fixed to prevent. A server-side `read_at` against a viewer clock set behind produces it. JS compares `NaN` as false and falls to `verified`; Python raises, so the two implementations the plan says share one fixture cannot share these rows.

Side finding (measured, `TZ=Asia/Tokyo node rule.js`): a naive `YYYY-MM-DD HH:MM:SS` `read_at` parses in local time in JS. The same string gives `verified` in `TZ=UTC` and `stale` in Tokyo (it was `verified` in Mazatlan only because local 19:30 lands in the future, which is the M3 hole). Python in my transcription assumed UTC. Not a must-fix; the plan should emit ISO with `Z`.

## Should-fix: prod `bundle validate` and the App's `run_as`

Scratch bundles in `ra/` and `ra2/`: the foundation's `prod` stanza (`mode: production`, `run_as.service_principal_name: ${var.runner}`, `databricks.yml:50-56`) with one `apps` resource shaped like `ui_app`.

```
dev,  app:                       Validation OK!
prod, app, run_as set:           Error: apps do not support a setting a run_as user that is different from the owner.
                                 Current identity: jaxonrepp@gmail.com. Run as identity: 1b895fd1-...
prod, no app, run_as set:        Validation OK!
prod, app, run_as removed:       Validation OK!
```

Does it block the owner taking the product live? On `dev`, no: the App, the dashboard and the walkthrough run there, and the foundation says going live on `prod` is the owner's act. On `prod`, yes for the combined bundle: `bundle validate -t prod` is in the plan's "Verification" list and `test_bundle_validate.py` validates both targets with every key, so the plan's own gate goes red. I did not run `bundle deploy`; that validate is a deploy precondition is expected, not measured. The `run_as` is target-wide in the foundation, so it cannot be dropped for the app alone without dropping it for the jobs. Two options hold on a validate: the App in its own bundle with no `run_as` (`prod, app, run_as removed` above), or an App that exists on `dev` only. Which one is the owner's design call. Classify it as must-resolve before any `prod` deploy, not a design break for `dev`.

## Cleanup

`bundle validate` created `/Workspace/Users/jaxonrepp@gmail.com/.bundle/review-ui-rep2-runas`. Deleted with `databricks workspace delete ... --recursive`; the `.bundle` listing then shows only the foundation's `weather-signal`. No schema, App, function, warehouse statement or job created. Local scratch only, in the folder named above.
