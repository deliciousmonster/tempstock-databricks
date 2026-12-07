# History

The crew built this demo in four days, 2026-11-17 to 2026-11-20. This page says what it did, stage by
stage, and where the rest of the record went. The owner's own asks and rulings, in his words, are
`brief.md`, `interview.md` and `state/decisions.md`; the current truth is `state/state.md`.

## What was kept

- The brief, the decisions, the roles and harness (`AGENTS.md`, `knowledge/`, `tools/`), the journal.
- For each product, one plan, spec or design and its final review, under
  `targets/weather-signal/products/`. The plan for the whole demo was
  `archive/pre-sdlc/targets/weather-signal/PLAN.md`; `design/` and `development.md` replace it.
- The brief as it stood before the SDLC set, with the crew's narrative ("What the crew did with it",
  "What crewkit carried", "Where the owner's knowledge changed the course"):
  `archive/pre-sdlc/brief.md`.
- The proof evidence: `evidence/2026-11-19/proof-2` (a teardown and rebuild of dev, `verify` and
  `verify-agent` PASS), `clean-run` and `clean-run-2` (a build from an empty workspace), `app-check`
  (the three App pages in Chrome), and `evidence/2026-11-20/presentation` (the measurements behind
  `presentation/claims.md`).
- The probes the plan cites from 2026-11-17, and the metro study report.

## Stages

Each product went through the same loop: a plan, a framing read by a maintainer role, a design review,
then a build, then break reviews in rounds until one reproduced no must-fix. Round counts are from the
review files as they stood before curation.

1. **Foundation** (2026-11-17). Ingest, the as-of rule, the signal and the guard, on Databricks.
   Plan: [plan.md](../targets/weather-signal/products/foundation/plan.md) after 6 design rounds; 10 build
   review rounds; last review
   [review-build-r10.md](../targets/weather-signal/products/foundation/review-build-r10.md). The first
   backtest found no edge (hit rate 51.1% against always-buy 53.3%, on the first stock tried).
2. **Agent** (2026-11-17 to 18). The hourly Claude agent that explains and checks, never flips a call.
   [plan.md](../targets/weather-signal/products/agent/plan.md); 6 design and 3 break rounds; last
   [review-break-r3.md](../targets/weather-signal/products/agent/review-break-r3.md).
3. **UI** (2026-11-17 to 18). The App, the dashboard and the Genie space.
   [plan.md](../targets/weather-signal/products/ui/plan.md); 4 design and 4 build rounds; last
   [review-build-r4.md](../targets/weather-signal/products/ui/review-build-r4.md).
4. **WMT switch** (2026-11-18). The owner moved the demo to Walmart, with SPY and XLP, and renamed the
   schemas. [plan.md](../targets/weather-signal/products/wmt-switch/plan.md); 5 design rounds; last
   [review-break-r2.md](../targets/weather-signal/products/wmt-switch/wmt-fetch/review-break-r2.md).
5. **Bootstrap** (2026-11-18 to 19). One command that rebuilds the project from the repository and the
   local data folder. [spec.md](../targets/weather-signal/products/bootstrap/spec.md); 5 design rounds
   (9 must-fix in the first, all reproduced), 4 break rounds; last
   [review-break-r4.md](../targets/weather-signal/products/bootstrap/review-break-r4.md).
6. **Deploy readiness and hardening** (2026-11-19). `deploy-ready`, `deploy-hardening` (5 break rounds),
   `agent-hardening` (4), `ui-data-fixes` (4), `forecast-stale`, `agent-timing`, `agent-guard-tz`,
   `deadline-flake`, `local-fetch`. Each has one design and one final review under
   `targets/weather-signal/products/`.
7. **The proof** (2026-11-19). The first run stopped at `bundle destroy` on dev's `prevent_destroy`
   (nothing deleted); `proof-destroy` and `proof-verify` fixed it and a grading error; the second run
   passed. Evidence: `evidence/2026-11-19/proof-2`.
8. **Presentation** (2026-11-20). Architecture, demo script, deck and a sourced claims file, with five
   Editor rounds. A cold read found stale observed inputs behind part of the backtest's lift;
   `backtest-stale` closed it. See `presentation/claims.md`.

## Where the rest is

About 835 files (10.8 MB) came out of the tracked tree on 2026-11-20: the framing, repro and earlier
review rounds, scratch plans, the build and fill-check logs, the per-run evidence of rounds before the
proof, and `targets/crewkit/`, which is another repository's record. Git history keeps all of it
(`git log -- agents/` from before this commit), and a copy sits outside the repository at
`~/Developer/tempstock/archive/databricks-agents/` with the same relative paths and a
`manifest.json` of sha256 and size per file.

`state/decisions.md` and `journal/2026-11-17.md` still cite evidence folders by path. A path that is
not in this tree resolves under the archive folder, with the same relative path. The full keep and
archive lists are in `evidence/2026-11-20/restructure-docs/curation.md`.

## Acceptance (G3), 2026-11-24

Sourcing rule enforced and proved by proof-5 (38 of 38); REQ-021 closed on Workato's measured push; the owner accepted the delivery. Record: journal/2026-11-24.md.
