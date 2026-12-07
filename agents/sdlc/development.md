---
status: accepted
tracker: none
tracker_project:
tracker_source: file
synced:
applies: both, databricks
---
# Development

The Databricks build's tasks, adopted after the work. This file is the tracker. Each slug's design and
final review stay under `targets/weather-signal/products/<slug>/`; the three crewkit slugs' records
are in the off-tree archive (`~/Developer/tempstock/archive/databricks-agents/agents/targets/crewkit/`).
Status is read from `state/state.md`, `history.md` and `state/decisions.md`, the newest winning.
`state/state.md` names work by TASK id and carries no status.

## Order

1. Foundation and the gateway probe: TASK-001, TASK-004.
2. Agent, UI and the crewkit changes they needed: TASK-002, TASK-003, TASK-018 to TASK-020.
3. The WMT switch: TASK-005.
4. Bootstrap and the local fetch: TASK-006, TASK-007.
5. Deploy readiness and hardening, then the proof: TASK-008 to TASK-016.
6. Presentation, the restructure and the stale-input fix: TASK-017, TASK-021 to TASK-028.
7. Parity with Workato: TASK-029 to TASK-031.
8. Left: TASK-032 (deploy and the proof rerun), then TASK-033 to TASK-037 (after the ERA5 fetch),
   TASK-038 (public release), TASK-039 (deck), TASK-040 (Git folder), TASK-041 to TASK-044.
9. Workato's build is tracked in Workato's `development.md` (TASK-045).

## Tasks

| ID | Task | Serves | Role | Status | Slug or branch | Ticket | Evidence |
|---|---|---|---|---|---|---|---|
| TASK-001 | Foundation: ingest, the as-of rule, the signal, the guard | REQ-001, REQ-003, REQ-007, REQ-020, REQ-024, REQ-029 | Engineer (Python) | done | foundation | - | targets/weather-signal/products/foundation/review-build-r10.md |
| TASK-002 | The hourly agent that explains and checks, never flips | REQ-001, REQ-004, REQ-030, REQ-031 | Engineer (Python) | done | agent | - | targets/weather-signal/products/agent/review-break-r3.md |
| TASK-003 | The App, dashboard and Genie space | REQ-005, REQ-006, REQ-033 | Engineer (Python, frontend) | done | ui | - | targets/weather-signal/products/ui/review-build-r4.md |
| TASK-004 | Unity Gateway probe | REQ-030 | Lead | done | gateway-probe | - | targets/weather-signal/products/gateway-probe/findings.md |
| TASK-005 | Switch to WMT with SPY and XLP; fresh schema names | REQ-002, REQ-008, REQ-034 | Engineer (Python) | done | wmt-switch | - | targets/weather-signal/products/wmt-switch/wmt-fetch/review-break-r2.md |
| TASK-006 | Bootstrap: one command rebuilds the project; the proof | REQ-015, REQ-016, REQ-017, REQ-025 | Engineer (Python) | done | bootstrap | - | evidence/2026-11-19/proof-2 |
| TASK-007 | Move the raw history fetch into the data folder | REQ-018, REQ-019 | Engineer (Python) | done | local-fetch | - | targets/weather-signal/products/local-fetch/review-break-r1.md |
| TASK-008 | Deploy readiness: prod train grant, re-pause, catch-up exit, agent install | REQ-015, REQ-027, REQ-032 | Engineer (Python) | done | deploy-ready | - | targets/weather-signal/products/deploy-ready/review-break-r1.md |
| TASK-009 | Deploy readiness round 2: App volume by reference | REQ-015 | Engineer (Python) | done | deploy-ready-r2 | - | targets/weather-signal/products/deploy-ready-r2/review-break-r1.md |
| TASK-010 | Deploy hardening: archive before destroy | REQ-015 | Engineer (Python) | done | deploy-hardening | - | targets/weather-signal/products/deploy-hardening/review-break-r5.md |
| TASK-011 | Agent hardening, rounds 1 to 4 | REQ-004, REQ-030 | Engineer (Python) | done | agent-hardening | - | targets/weather-signal/products/agent-hardening/review-break-r4.md |
| TASK-012 | Agent waits for the score verify | REQ-001, REQ-004 | Engineer (Python) | done | agent-timing | - | targets/weather-signal/products/agent-timing/review-break-r1.md |
| TASK-013 | Connect sessions read UTC; the guard compares aware UTC | REQ-004 | Engineer (Python) | done | agent-guard-tz | - | targets/weather-signal/products/agent-guard-tz/review-break-r1.md |
| TASK-014 | The agent's forecast staleness bound, 6 h to 30 h | REQ-004, REQ-009 | Engineer (Python) | done | forecast-stale | - | targets/weather-signal/products/forecast-stale/review-break-r1.md |
| TASK-015 | Fix the deadline test flake | REQ-004 | Engineer (Python) | done | deadline-flake | - | targets/weather-signal/products/deadline-flake/review-break-r1.md |
| TASK-016 | UI and data fixes, rounds 1 to 4 | REQ-005, REQ-006, REQ-028 | Engineer (Python) | done | ui-data-fixes | - | targets/weather-signal/products/ui-data-fixes/review-break-r4.md |
| TASK-017 | An observed input older than 14 days holds (merged `34a7969`; deploys with TASK-032) | REQ-007, REQ-009 | Engineer (Python) | done | backtest-stale | - | evidence/2026-11-20/backtest-stale |
| TASK-018 | crewkit: LangChain and LangGraph on the subscription | REQ-030 | Engineer (Python) | dropped | crewkit-plan-langchain | - | /Users/jrepp/Developer/tempstock/archive/databricks-agents/agents/targets/crewkit/products/crewkit-plan-langchain |
| TASK-019 | crewkit: the key or subscription choice for the Agent SDK | REQ-030, REQ-037 | Engineer (Python) | done | crewkit-agent-sdk-auth | - | /Users/jrepp/Developer/tempstock/archive/databricks-agents/agents/targets/crewkit/products/crewkit-agent-sdk-auth |
| TASK-020 | crewkit: a fresh usage line in the harness | REQ-037 | Engineer (Python) | done | crewkit-usage-hook | - | /Users/jrepp/Developer/tempstock/archive/databricks-agents/agents/targets/crewkit/products/crewkit-usage-hook |
| TASK-021 | Presentation content: architecture, demo script, deck, claims | REQ-007, REQ-028 | Editor, Advocate | done | presentation | - | evidence/2026-11-20/presentation |
| TASK-022 | Known issues: seven fixes | REQ-015 | Engineer (Python) | done | known-issues | - | evidence/2026-11-20/known-issues |
| TASK-023 | Known issues 2: no foreign Genie trash, settling marks | REQ-015 | Engineer (Python) | done | known-issues-2 | - | evidence/2026-11-20/known-issues-2 |
| TASK-024 | Restructure the bundle: one file per resource, `run_as` per job | REQ-034 | Engineer (Python) | done | restructure-bundle | - | evidence/2026-11-20/restructure-bundle |
| TASK-025 | Restructure Python, phase 1: dead fetch path, LICENSE | REQ-019 | Engineer (Python) | done | restructure-python | - | evidence/2026-11-20/restructure-python |
| TASK-026 | Restructure docs and curate the crew record | REQ-028 | Editor | done | restructure-docs | - | evidence/2026-11-20/restructure-docs |
| TASK-027 | Restructure Python, phase 2: package layout | REQ-015 | Engineer (Python) | done | restructure-python-2 | - | evidence/2026-11-20/restructure-python-2 |
| TASK-028 | Bootstrap's last phase keeps a workspace Git folder on `main` | REQ-035 | Engineer (Python) | done | gitfolder | - | evidence/2026-11-20/restructure-python-2/notes.md |
| TASK-029 | Champion fix, gate and `est_price` (merged `67a3c0c`) | REQ-010, REQ-011, REQ-012 | Engineer (Python) | done | champion-gate | - | evidence/2026-11-20/champion-gate |
| TASK-030 | Intraday WMT bars, display only (merged `547e72d`) | REQ-013 | Engineer (Python) | done | intraday | - | evidence/2026-11-20/intraday |
| TASK-031 | The rows converter and format, schema 1; merges into `data/fetch` when the ERA5 fetch ends | REQ-021, REQ-023 | Engineer (Python) | done | rows format (`data/fetch`) | - | evidence/2026-11-21/data-complete/notes.md |
| TASK-032 | Deploy `main` to dev (setup, backtest, train), then the proof rerun from `main` after the 5 pm MST limit reset | REQ-001, REQ-009, REQ-010, REQ-011, REQ-012, REQ-013, REQ-015 | Lead, DevOps | done | main | - | evidence/2026-11-20/proof-3 |
| TASK-033 | The ERA5 fetch lands 1986, 2011 and 2012 | REQ-008, REQ-018 | fetcher (`run-daily.sh`) | done | `data/fetch` | - | evidence/2026-11-21/data-complete/notes.md |
| TASK-034 | Yahoo full history once for WMT, SPY and XLP; drop CDW and XLK; regenerate the data README | REQ-022 | Lead | done | `data/fetch` | - | evidence/2026-11-21/data-complete/notes.md |
| TASK-035 | Bootstrap rerun for the 1961 to 1990 normals | REQ-008, REQ-015 | Lead, DevOps | done | main | - | evidence/2026-11-20/proof-3/verify.md |
| TASK-036 | Re-measure the backtest on v2 and update the claims and deck | REQ-007, REQ-028 | Editor | done | main | - | evidence/2026-11-21/deck-remeasure |
| TASK-037 | Rerun the metro study on WMT | REQ-014 | Engineer (Python) | done | main | - | evidence/2026-11-21/metro-study/results.md |
| TASK-038 | Public release: stage the code-only tree, synthetic fixtures, redacted deck, scan, one commit | REQ-026, REQ-027, REQ-036 | Release manager | done | `public-release` (not merged; nothing pushed or published) | - | evidence/2026-11-21/public-release |
| TASK-039 | Visual deck: owner review, App screenshots retaken, two Genie questions rehearsed, recorded walkthrough | REQ-028, REQ-038 | owner, Editor | done | presentation | - | evidence/2026-11-24/intraday/ |
| TASK-040 | Create the workspace Git folder on the next deploy | REQ-035 | Lead | done | main | - | evidence/2026-11-22/gitfolder/notes.md |
| TASK-041 | `weather-signal archive export` in the CLI | REQ-018 | Engineer (Python) | done | main | - | evidence/2026-11-21/data-complete/notes.md |
| TASK-042 | A 48 h soak count from proof-4's verify, 2026-11-21 8:19 pm MST | REQ-001 | Soak operator | done | soak | - | evidence/2026-11-23/soak/soak.md |
| TASK-043 | A recorded Claude Code MCP session | REQ-033 | Lead | done | main | - | evidence/2026-11-21/mcp-session |
| TASK-044 | Delivery harness: the crew rendered into `.claude/` (the retired plan's stage 8) | REQ-037 | Lead | done | main | - | evidence/2026-11-21/delivery-harness/notes.md |
| TASK-046 | Platform-comparison framing read of the brief, requirements, README and presentation | REQ-046 | Lead | done | main | - | evidence/2026-11-21/framing-read/read.md |
| TASK-047 | One-pass teardown and rebuild of dev from main (proof-4) | REQ-015, REQ-016, REQ-017, REQ-001, REQ-005, REQ-006 | Lead, DevOps | done | main | - | evidence/2026-11-21/proof-4/verify.md |
| TASK-045 | Workato's build, tracked in Workato's `development.md` | REQ-039, REQ-040, REQ-041, REQ-042, REQ-043, REQ-044, REQ-045 | Workato Lead | done | tempstock-workato | - | workato b039810: stage done, G3 rev 4 signed by the owner |

## Acceptance

Databricks' checks only. Workato's are in its own `development.md`.

| REQ | Check run | Result | Evidence |
|---|---|---|---|
| REQ-001 | `proof verify-agent` after proof-4's rebuild, rerun read-only 2026-11-23; the 48 h soak | pass: the first hour (as_of 2026-11-22 02:30 UTC) ok, 6 of 6; soak 48 run rows, 44 ok | evidence/2026-11-23/acceptance/proof-4-agent/verify-agent.md; evidence/2026-11-23/soak/soak.md |
| REQ-002 | dev prices read from their first dates; retired-ticker tests | pass | targets/weather-signal/products/bootstrap/review-break-r4.md |
| REQ-003 | `test_decision_day.py`, rerun 2026-11-23; `proof verify` signal count | pass: 13 tests pass; proof-2 counted 7 rows (proof-4's 7:30 pm MST hour has 6 targets by design) | evidence/2026-11-19/proof-2/verify.md; evidence/2026-11-21/proof-4/verify.md |
| REQ-004 | `proof verify-agent`; agent suite | pass: proof-4's first hour, 0 downgrades, each call with its reason | evidence/2026-11-23/acceptance/proof-4-agent/verify-agent.md |
| REQ-005 | App pages in Chrome | pass 2026-11-19; restored 2026-11-23 8:52 pm, its API answers 200 | evidence/2026-11-19/app-check/report.md; evidence/2026-11-23/app-restore/notes.md |
| REQ-007 | claims re-measured on the v2 backtest; deck and demo state the result | pass: measured 2026-11-21, no edge over always-buy, stated in the deck | evidence/2026-11-21/deck-remeasure/results.md |
| REQ-008 | proof-4 rebuild after the ERA5 fetch; `dev_signals.normals` read 2026-11-23 | pass: 1961-1990, 366 of 366 days | evidence/2026-11-21/proof-4/verify.md; evidence/2026-11-23/acceptance/sql-output.jsonl |
| REQ-010 | champion and train tests (fail on base); dev registry read 2026-11-23 | pass: tests pass; v1 tagged `threshold_wf v2`, `period_through` 2026-12-31, no alias | evidence/2026-11-20/champion-gate/control-on-base.txt; evidence/2026-11-23/acceptance/checks.txt |
| REQ-011 | gate tests (fail on base); `v_ui_status` read 2026-11-23 | pass: the gate decides and refuses (net -4.48, p95 -2.03); no lift, so no champion | evidence/2026-11-20/champion-gate/control-on-base.txt; evidence/2026-11-23/acceptance/sql-output.jsonl |
| REQ-012 | estimate tests (fail on base); six reason codes read; `fn_agent_inputs` columns on dev | pass: tests pass, 0 of 14 columns `est_`; no priced estimate live, the gate failed | evidence/2026-11-20/champion-gate/control-on-base.txt; evidence/2026-11-23/acceptance/sql-output.jsonl |
| REQ-013 | intraday tests; `/api/intraday` on dev; App `#/intraday` in Chrome | pass: bars and horizon-0 calls on one chart, 2026-11-24 after the 9:17 am redeploy; no model input reads the bars | evidence/2026-11-24/intraday/intraday.jpg; evidence/2026-11-23/acceptance/checks.txt |
| REQ-015 | `proof run`, `verify`, `verify-agent` from `main` | pass: proof-4 from empty, verify 38 of 38, verify-agent rerun PASS | evidence/2026-11-21/proof-4/verify.md; evidence/2026-11-23/acceptance/proof-4-agent/verify-agent.md |
| REQ-016 | bootstrap seeded 221 of 221 files (proof-4) | pass | evidence/2026-11-21/proof-4/bootstrap.log |
| REQ-017 | catch-up in the bootstrap log; `proof verify` freshness | pass: proof-4 forecast for 5 of 5 targets | evidence/2026-11-21/proof-4/verify.md |
| REQ-018 | manifest check over `raw/`, read-only, 2026-11-23; seed checks size and sha256 | pass: 221 of 221 match, none unlisted; Workato's push-history check is in its record | evidence/2026-11-23/acceptance/manifest-check.txt |
| REQ-020 | normals and index derived in the pipeline (read) | pass | evidence/2026-11-20/parity/workato-definitions.md |
| REQ-021 | `rows build` tests and the build in `data/fetch`, 2026-11-24; manifest check over `rows/` | pass (measured 2026-11-24): Workato's `wk push-history` from rows/ matched raw/ in all four history tables and a scratch proof from rows/ passed (workato 8053d1e, evidence/2026-11-24/task-050/match.json, proof-run.txt). Measured here: 9 rows tests pass (109 in all); 70 files, schema 1, at data `4d10f38`; manifest check passes, 70 of 70 | evidence/2026-11-24/rows-build/notes.md |
| REQ-023 | rows format and `est_price` agreed with Workato before the build | pass | evidence/2026-11-20/parity/workato-definitions.md |
| REQ-024 | ledger tests; dev's Alpha Vantage ledger, 2026-11-21 to 23 | pass: tests pass; 23, 22 and 24 calls sent a UTC day | evidence/2026-11-23/acceptance/av-ledger-counts.txt |
| REQ-025 | one branch; the proof ran from `main` | pass | history.md |
| REQ-026 | credit in README and App; release scan; public fixtures | pass: credit on README line 8 and the App; public WMT fixture shares 0 closes with the recorded one | evidence/2026-11-21/public-release/scan-output.txt; evidence/2026-11-23/acceptance/checks.txt |
| REQ-027 | deploy-ready review; release scan of the staged tree | pass: no secret pattern; the key file's value in 0 files | evidence/2026-11-21/public-release/scan-output.txt |
| REQ-029 | Free Edition; no paid resource | pass | state/decisions.md |
| REQ-030 | `verify-agent`; gateway relayed call | pass: proof-4's first hour; soak calls on `databricks-gateway` | evidence/2026-11-23/acceptance/proof-4-agent/verify-agent.md; targets/weather-signal/products/gateway-probe/findings.md |
| REQ-034 | `bundle validate` on dev, prod and scratch | pass | evidence/2026-11-20/restructure-bundle/validate.txt |
| REQ-036 | staged tree scan; public repository read 2026-11-23 | pass: one commit e0ec39a, 411 files equal to the staged list, 0 under `agents/`; term hits as ruled | evidence/2026-11-21/public-release/README.md; evidence/2026-11-23/acceptance/checks.txt |
| REQ-038 | the owner's word on the deck (recording waived, CR-001) | pass: "Reviewed, approve as is", survey 2026-11-23 | state/decisions.md |
| REQ-046 | framing grep of the brief, requirements, presentation and README, rerun 2026-11-23 | pass: only SDLC `interview.md`, REQ-046 itself and statistical "candidate" | evidence/2026-11-21/framing-read/read.md |
| REQ-039 to REQ-042 | Workato's checks | in Workato's `development.md` | - |

## Blocked and dropped

- TASK-018 dropped: crewkit-plan-langchain was shelved after design review round 2 when the Agent SDK
  won (2026-11-17); TASK-019 replaced it.
- TASK-031, TASK-034 to TASK-037: unblocked by TASK-033 and done (2026-11-21). The converter is
  merged and tested; `rows/` was built in the data folder at 4d10f38 on 2026-11-24 (REQ-021).
- Not tasks, not ruled: normals keyed by calendar day and session targets, the two parity gaps with
  Workato (requirements.md, Out of scope).

## Sign-off

| Rev | Date | Approver | Kind | Words | Hash |
|---|---|---|---|---|---|
| 1 | 2026-11-24 | owner | approved | "Accept the delivery (Recommended), survey 2026-11-24 MST" | fc845257d8bf |
