# Design feedback

One round per review date. Each entry summarizes one slug's final review and links to it; the review
files stay where they are, under `agents/targets/weather-signal/products/<slug>/` or the lane's
evidence folder. Earlier rounds, the framing reviews and the reproductions were curated out on
2026-11-20 and sit in `~/Developer/tempstock/archive/databricks-agents/` with the same relative
paths (`agents/knowledge/history.md`). No must-fix bound until a second Reviewer reproduced it.

## Round 1 (2026-11-17 to 2026-11-18)

### FB-001 Foundation backtest: no look-ahead path leaks
- From: Reviewer (build round 10 of 10)
- Concerns: `docs/design.md` (Backtest); `products/foundation/plan.md`
- Summary: no must-fix reproduced; four should-fix. Every look-ahead path tried failed to leak or was
  already disclosed in the design.
- Review: [review-build-r10.md](../../targets/weather-signal/products/foundation/review-build-r10.md)
- Disposition: accepted
- Resolved in: TASK-001

### FB-002 Agent: retired tickers and the primary ticker
- From: Reviewer (break round 3)
- Concerns: `products/agent/plan.md`; `docs/agent.md`
- Summary: no must-fix; the mutation control fails the new tests on the reverted source.
- Review: [review-break-r3.md](../../targets/weather-signal/products/agent/review-break-r3.md)
- Disposition: accepted
- Resolved in: TASK-002

### FB-003 UI build: the SQL gate and the views
- From: Reviewer (build round 4)
- Concerns: `products/ui/plan.md`
- Summary: no must-fix reproduced, four should-fix. The round 4 design must-fixes (the index view's
  full outer join, fixture parity) were fixed in the build with tests, by the Lead's ruling.
- Review: [review-build-r4.md](../../targets/weather-signal/products/ui/review-build-r4.md)
- Disposition: accepted
- Resolved in: TASK-003

### FB-004 WMT fetch: round 1 must-fixes closed
- From: Reviewer (break round 2)
- Concerns: `products/wmt-switch/plan.md`
- Summary: none; M1 and M2 from round 1 close, and no real-shaped body that should land was refused.
- Review: [review-break-r2.md](../../targets/weather-signal/products/wmt-switch/wmt-fetch/review-break-r2.md)
- Disposition: accepted
- Resolved in: TASK-005

## Round 2 (2026-11-19)

### FB-005 Bootstrap reaches train and refresh
- From: Reviewer (break round 4)
- Concerns: `products/bootstrap/spec.md`; `docs/operations.md` (Bootstrap)
- Summary: none found; dev's prices and index read complete from their first dates.
- Review: [review-break-r4.md](../../targets/weather-signal/products/bootstrap/review-break-r4.md)
- Disposition: accepted
- Resolved in: TASK-006

### FB-006 Local fetch: a send after a 429 sends again
- From: Reviewer (break round 1)
- Concerns: `products/local-fetch/plan.md`; contracts.md (Who writes what)
- Summary: two must-fix, both in the `data/fetch` copy, not the repository; the repository side
  merged.
- Review: [review-break-r1.md](../../targets/weather-signal/products/local-fetch/review-break-r1.md)
- Disposition: accepted
- Resolved in: TASK-007 (repository side); the fetcher in `data/fetch`

### FB-007 Deploy readiness: secrets, the pause variable, the App volume
- From: Reviewer (break round 1, twice)
- Concerns: `products/deploy-ready/design.md`
- Summary: no must-fix in either lane; eleven should-fix in the first went to `deploy-ready-r2`,
  three in the second.
- Review: [deploy-ready](../../targets/weather-signal/products/deploy-ready/review-break-r1.md),
  [deploy-ready-r2](../../targets/weather-signal/products/deploy-ready-r2/review-break-r1.md)
- Disposition: accepted
- Resolved in: TASK-008, TASK-009

### FB-008 Deploy hardening: files landed after the archive listing
- From: Reviewer (break round 5)
- Concerns: `products/deploy-hardening/design.md`
- Summary: a must-fix in each of rounds 1 to 4, each reproduced and fixed; round 5 none, three
  should-fix. The happy path is safe to run.
- Review: [review-break-r5.md](../../targets/weather-signal/products/deploy-hardening/review-break-r5.md)
- Disposition: accepted
- Resolved in: TASK-010

### FB-009 Agent hardening, timing and time zones
- From: Reviewer (agent-hardening round 4; agent-timing and agent-guard-tz round 1)
- Concerns: `products/agent-hardening/design.md`; `docs/agent.md`
- Summary: no must-fix in any; two, four and three should-fix.
- Review: [agent-hardening](../../targets/weather-signal/products/agent-hardening/review-break-r4.md),
  [agent-timing](../../targets/weather-signal/products/agent-timing/review-break-r1.md),
  [agent-guard-tz](../../targets/weather-signal/products/agent-guard-tz/review-break-r1.md)
- Disposition: accepted
- Resolved in: TASK-011, TASK-012, TASK-013

### FB-010 Forecast staleness bound
- From: Reviewer (break round 1)
- Concerns: `products/forecast-stale/design.md`
- Summary: no must-fix, four should-fix; the 6 h bound held a daily input every hour, now 30 h.
- Review: [review-break-r1.md](../../targets/weather-signal/products/forecast-stale/review-break-r1.md)
- Disposition: accepted
- Resolved in: TASK-014

### FB-011 The deadline test flake
- From: Reviewer (break round 1)
- Concerns: the agent's deadline test
- Summary: no must-fix; the flake was the 6 s deadline racing the fake CLI start.
- Review: [review-break-r1.md](../../targets/weather-signal/products/deadline-flake/review-break-r1.md)
- Disposition: accepted
- Resolved in: TASK-015

### FB-012 UI and data fixes
- From: Reviewer (round 1 of the r4 lane)
- Concerns: `products/ui-data-fixes/design.md`
- Summary: no must-fix, four should-fix.
- Review: [review-break-r4.md](../../targets/weather-signal/products/ui-data-fixes/review-break-r4.md)
- Disposition: accepted
- Resolved in: TASK-016

### FB-013 Known, not blocking, from the 2026-11-19 lanes
- From: Reviewer, recorded by the Lead in `state/decisions.md` (2026-11-19)
- Concerns: `docs/known-issues.md`; the agent, the proof and the UI
- Summary: a hand-run bootstrap leaves a proof pointer that refuses later fresh runs (delete it by
  hand); a stale `resources.json` after a partial destroy; the agent's quarantine line can be lost if
  its write fails after `os.replace`; the Genie instruction reaches only a new space; 3 to 4 metro
  fills older than 7 days read as weather.
- Disposition: deferred; each is recorded as known and none blocked the proof.
- Resolved in: none yet

## Round 3 (2026-11-20)

### FB-014 Stale observed inputs in the backtest
- From: Editor (presentation cold read), then Reviewer (break round 1)
- Concerns: `products/backtest-stale/design.md`; `presentation/claims.md`
- Summary: the cold read found 1,369 buys on one frozen reading; the fix holds an observed input
  older than 14 days. Break round 1 had no must-fix and four should-fix, all addressed.
- Review: [design.md](../../targets/weather-signal/products/backtest-stale/design.md);
  [editor rounds](../../evidence/2026-11-20/presentation/)
- Disposition: accepted
- Resolved in: TASK-017

### FB-015 Champion gate: the baseline digest
- From: Reviewer (break rounds 1 and 2)
- Concerns: `docs/design.md` (Champion and gate)
- Summary: round 1 M1, the baseline digest over both backtest runs, reproduced and fixed with a
  second fault (a BIGINT sum overflowing under ANSI mode); round 2 clean.
- Review: [notes.md](../../evidence/2026-11-20/champion-gate/notes.md)
- Disposition: accepted
- Resolved in: TASK-029

### FB-016 Intraday: unreadable envelopes and the early close
- From: Reviewer (break round 1)
- Concerns: `docs/design.md` (Intraday)
- Summary: no must-fix; three should-fix, each with a test that fails on the base.
- Review: [notes.md](../../evidence/2026-11-20/intraday/notes.md)
- Disposition: accepted
- Resolved in: TASK-030

### FB-017 Parity gaps left open by champion-gate
- From: Engineer (champion-gate notes)
- Concerns: `docs/design.md` (Champion and gate); contracts.md
- Summary: the walk starts at 1991-01-10, not Workato's midpoint, so the gate numbers won't equal
  Workato's; targets stay calendar days; the App's hit rate still scores close t to t+1; a missing
  close joins two sessions' returns.
- Review: [notes.md](../../evidence/2026-11-20/champion-gate/notes.md)
- Disposition: deferred; the owner hasn't ruled on the calendar-day targets or normals keying.
- Resolved in: none yet

### FB-018 Requirements review round 1 (Workato)
- From: Workato Editor, for the Workato Lead (read only, 2026-11-20, 1:15 pm MST)
- Concerns: `requirements.md`; `brief.md`; `design/contracts.md` (no correction)
- Summary: 42 corrections and 6 missing REQs, each checked against its source; 34 applied, 14
  changed, none rejected. The changed items, one line each:
  - 3 (REQ-045 Acceptance): marked in progress, not met; dropped "uncommitted", which can't be
    checked from this repository and goes stale.
  - 9 (REQ-013): the intraday job ran at 11:05 −08:00, so 12:05 pm MST, not 11:05 MST.
  - 10 (REQ-003 Statement): Databricks uses the same D and the same drop at P = 30
    (`asof.decision_day`, `asof.horizons`), so the rule is stated for both.
  - 11 (REQ-003 Success): Databricks also writes six targets from 00:00Z to 05:00Z
    (`tests/unit/test_decision_day.py`, `test_horizons`), so the six-target window is for both.
  - 12 (REQ-003 Acceptance): `proof verify` has no outlook check by name, so the Databricks half now
    cites `test_horizons` and the 7-row count `proof verify` prints.
  - 14 (REQ-011 Success): equal net totals don't hold either; the walks start on different days
    (FB-017), so the REQ promises the same rule and method, not equal numbers.
  - 22 (REQ-009 Success): `freshness` also returns `forecast_quarantined`, and `stale_prices` covers
    any close the features need, not only the session before D.
  - 24 (REQ-024): Databricks' slot ledger refuses any call past 24 a day (`ingest/av_ledger.py`), not
    "the 26th".
  - 28 (REQ-039): the Statement's "nothing deleted" changed too; the ui-tasks README says the emptied
    Trash held the first build's recipes, not the WMT/Bentonville set by name.
  - 35 (REQ-028): the brief's Outputs bind "Both" to sourced claims, so Applies stays `both` with a
    Workato acceptance of none until a release or deck ruling.
  - Missing 2 (MST): an operating ruling, now in Workato's `decisions.md` too; added to the Summary's
    operating rulings, not a REQ.
  - Missing 4 (Databricks scope): folded into REQ-011's Source; no ruling names Workato's versions
    "the reference", so that claim was left out.
  - Missing 5 (provisioning departure): the owner hasn't ruled, so it's an open item, not a REQ.
  - Missing 6 (standing deploy authority): folded into REQ-041's Statement beside REQ-040, not a new
    REQ.
- Review: Workato `agents/evidence/2026-11-20/shared-brief/requirements-review-1.md` (main a1a9bb7)
- Disposition: accepted with changes
- Resolved in: this commit; REQ-046 added (both builds are platform comparisons)
