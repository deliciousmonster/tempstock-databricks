---
status: approved
requirements_rev: 1
---
# Design

The Databricks build of weather-signal as it stands on `main`, adopted after the work. The detail is
in `docs/design.md` (the design note as built), `docs/agent.md`, `docs/operations.md` and the
per-slug designs under `agents/targets/weather-signal/products/`; this page says how the parts meet
and points there. The shared data contract with Workato is [contracts.md](contracts.md). Review
rounds are summarized in [feedback.md](feedback.md).

The retired plan, `agents/archive/pre-sdlc/targets/weather-signal/PLAN.md` (2026-11-17), is
superseded wherever `state/decisions.md` disagrees with it; the list is at the end of Folder
structure.

## Components

| Component | Doc | Serves |
|---|---|---|
| Ingest: fetch, validate and land each source; catch-up and budgets | `docs/design.md` (Module map: `ingest/`); `targets/weather-signal/products/foundation/plan.md`; `wmt-switch/plan.md` | REQ-001, REQ-002, REQ-017, REQ-024 |
| Pipeline: `raw` to `daily` to `signals`, with expectations | `docs/design.md` (Schemas and medallion tiers; Invariant) | REQ-008, REQ-020, REQ-034 |
| Signal: index, normals, features, model, backtest, gate, champion, estimate | `docs/design.md` (Backtest; Champion and gate); `products/backtest-stale/design.md` | REQ-007, REQ-008, REQ-009, REQ-010, REQ-011, REQ-012 |
| Guard: the append-only check over job-owned tables | `docs/design.md` (Invariant) | REQ-004 |
| Agent: the hourly recommender on the Mac | `docs/agent.md`; `products/agent/plan.md`; `products/agent-hardening/design.md` | REQ-004, REQ-030, REQ-031, REQ-032 |
| Serving: `v_ui_*` views, the App, the dashboard, Genie, the MCP server | `products/ui/plan.md`; `products/ui-data-fixes/design.md`; `docs/design.md` (Intraday) | REQ-005, REQ-006, REQ-013, REQ-033 |
| Deploy: `bootstrap`, its phases, the teardown-and-reprovision proof | `docs/operations.md` (Bootstrap; Teardown and reprovision); `products/bootstrap/spec.md`; `products/deploy-hardening/design.md` | REQ-015, REQ-016, REQ-017, REQ-025, REQ-035 |
| Archive and rows format (shared) | [contracts.md](contracts.md) | REQ-018, REQ-019, REQ-021, REQ-022, REQ-023 |
| Presentation | `presentation/` (`architecture.md`, `demo-script.md`, `deck.md`, `claims.md`); `presentation/claims.md` frames both builds as platform comparisons | REQ-028, REQ-038, REQ-046 |
| Public release | none yet; the ruling is REQ-036 | REQ-026, REQ-027, REQ-036 |
| Workato build | Workato's `agents/design/` | REQ-039, REQ-040, REQ-041, REQ-042, REQ-043, REQ-044, REQ-045 |

## How they interact

1. The local fetcher fills `~/Developer/tempstock/data/raw` (contracts.md). Bootstrap's `seed`
   copies it into the `raw` volume before any ingest.
2. The ingest job (:05) lands live envelopes: Open-Meteo forecast and ERA5, Alpha Vantage daily
   bars, and Yahoo's 60-minute WMT bars in session hours. Its first run after a seed is the
   catch-up, from each source's newest landed slot to now.
3. The declarative pipeline turns envelopes into `daily` (observed weather, forecasts, prices,
   sessions, metros, intraday bars) and `signals` (normals, the temperature index), with
   expectations on the sha, status, bounds and price order.
4. The score job (:30) runs the guard, scores with `signals.stock_signal@champion` when it exists, writes
   `signals.signal` (action, reason code, `est_price` and its basis) and runs the checks. With no
   champion, or a target outside the champion's window, every call holds with `no_champion`.
5. The agent (Mac, launchd, :40) reads three narrow tools, explains each call through the AI Gateway
   on the subscription, and may downgrade it to hold; the database writes the action into
   `signals.recommendations` and the run into `agent_runs`.
6. The snapshot job (:15) builds the App's snapshot from the `app` views; the App, the dashboard and
   Genie read `app.v_ui_*`. Claude Code reads the same views through the MCP server as the reader
   principal.
7. The backtest job writes the walk-forward run and its gate; the train job (each January) registers
   the walk's latest refit and moves `@champion` only when the gate passes.

## Data contracts

- With Workato: [contracts.md](contracts.md), the archive layout and rows format schema 1.
- The as-of invariant: a value reaches a decision only once it was knowable at that decision's
  `as_of`, and a written signal or recommendation is never changed in place (`docs/design.md`,
  Invariant).
- The job-owned tables and their constraints: `src/weather_signal/catalog/ddl.py`.
- The read surface: the `v_ui_*` views and `fn_ui_*` functions in `app`; the App, dashboard, Genie
  and MCP read nothing else (`src/weather_signal/serving/`).
- The champion's tags (`fit`, `fit_as_of`, `period_through`, `gate_pass` and the rest):
  `docs/design.md` (Champion and gate).
- The intraday bars table: `docs/design.md` (Intraday), matching Workato's definition in
  `agents/evidence/2026-11-20/parity/workato-definitions.md`.

## Infrastructure

- Databricks Free Edition, serverless jobs and pipeline, one SQL warehouse, Unity Catalog under
  `workspace` with schemas `<prefix>raw`, `<prefix>daily`, `<prefix>signals`, `<prefix>app` and
  `ops`. CLI profile `weather-signal`.
- One Databricks Asset Bundle (`databricks.yml`, `resources/` one file per resource, `aibi/`).
  `dev` is deployed; `prod` validates only; `scratch` builds a throwaway prefix.
- Principals: a runner for the jobs and pipeline, an agent principal, and a read-only reader for the
  MCP route.
- The Mac: the agent's LaunchAgent, the Alpha Vantage key file, the local archive and its fetcher,
  and Databricks Connect.
- CI: GitHub Actions runs the offline suite, ruff and mypy.
- Limits that shape it: the Free Edition daily limit (SQL and App starts refused until 5 pm MST),
  25 Alpha Vantage calls a day, Open-Meteo's daily quota. Details in `docs/known-issues.md`.

## Order of development

As it ran, then what is left. Task ids are in `../development.md`.

1. Foundation: ingest, as-of, signal, guard (TASK-001); the gateway probe (TASK-004).
2. Agent and UI (TASK-002, TASK-003), with crewkit's auth and usage changes (TASK-019, TASK-020).
3. The WMT switch and the fresh schema names (TASK-005).
4. Bootstrap and the local fetch (TASK-006, TASK-007).
5. Deploy readiness and hardening (TASK-008 to TASK-016).
6. The proof, passed 2026-11-19 (TASK-006).
7. Presentation and the restructure (TASK-021 to TASK-028), the stale-input fix (TASK-017).
8. Parity: champion fix, gate and `est_price`, intraday (TASK-029, TASK-030); the rows format
   (TASK-031).
9. Left: deploy and the proof rerun from `main` (TASK-032); the post-fetch steps (TASK-033 to
   TASK-037); the public release (TASK-038); the deck and walkthrough (TASK-039); the Git folder
   (TASK-040); the soak, the MCP recording and the delivery harness (TASK-042 to TASK-044).

## Success criteria

| REQ | How it is verified | Where the tests live |
|---|---|---|
| REQ-001 | `proof verify-agent` grades the first agent hour after a rebuild | `src/weather_signal/deploy/proof_verify.py`; `tests/unit/` |
| REQ-002 | retired tickers refused; dev prices read from their first dates | `tests/unit/test_retired_tickers.py` |
| REQ-003 | `proof verify` outlook checks | `src/weather_signal/deploy/proof_checks.py` |
| REQ-004 | agent suite; `verify-agent` | `tests/unit/agent/`, `tests/process/agent/` |
| REQ-005 | App pages in Chrome | `tests/ui/`, `tests/app/`; `agents/evidence/2026-11-19/app-check/` |
| REQ-006 | chart axes and series in the browser tests | `tests/ui/` |
| REQ-007 | backtest run with no look-ahead; measured claims | `tests/unit/`, `tests/spark/`; `presentation/claims.md` |
| REQ-008 | `signals.normals` period after the bootstrap rerun | `proof verify`; dev read |
| REQ-009 | backtest-stale tests fail on base | `agents/evidence/2026-11-20/backtest-stale/` |
| REQ-010 | champion and train tests fail on base | `tests/unit/test_champion.py`, `tests/unit/test_train.py` |
| REQ-011 | gate tests fail on base | `tests/unit/test_gate.py` |
| REQ-012 | estimate tests fail on base | `tests/unit/test_estimate.py` |
| REQ-013 | intraday tests; display-only pin | `tests/unit/test_intraday.py`, `tests/unit/test_intraday_display_only.py` |
| REQ-014 | metro study report on WMT | `src/weather_signal/research/` |
| REQ-015 | `proof run`, `finish`, `verify`, `verify-agent` | `src/weather_signal/deploy/`; `tests/unit/deploy/` |
| REQ-016 | bootstrap from a partial archive | `tests/unit/deploy/`; proof bootstrap log |
| REQ-017 | catch-up report; `CatchUpFailed` on a failed range | `tests/unit/test_catchup.py` |
| REQ-018 | manifest check over `raw/` | the fetcher's tests in `data/fetch` |
| REQ-019 | no history fetch command in the repository | `docs/operations.md` |
| REQ-020 | normals and index derived in the pipeline | `src/weather_signal_etl/` |
| REQ-021 | converter tests; manifest over `rows/` | `data/fetch` (outside this repository) |
| REQ-022 | fetcher ledger shows three Yahoo calls | `data/state` |
| REQ-023 | a message to the other Lead before each fetch change | `agents/state/decisions.md` |
| REQ-024 | ledger refuses a 26th call | `tests/unit/test_av_ledger.py` |
| REQ-025 | one branch; proof from `main` | `git branch -r` |
| REQ-026 | Open-Meteo credit; no real price fixture public | README, App; the release scan |
| REQ-027 | secret scan of the tree; no secret in argv or logs | the release scan; `tests/unit/deploy/` |
| REQ-028 | every claim sourced | `presentation/claims.md` |
| REQ-029 | Free Edition; no paid resource | `databricks.yml`, `resources/` |
| REQ-030 | route recorded per run; gateway usage logged | `tests/unit/agent/`; `verify-agent` |
| REQ-031 | Haiku named in `agent_runs` | agent config |
| REQ-032 | grants; reader's writes refused | `tests/unit/test_bundle_schema.py`, `tests/unit/mcp/test_sql_gate.py` |
| REQ-033 | a recorded MCP session | presentation evidence |
| REQ-034 | `bundle validate`; schema comments | `tests/fixtures/` bundle schema; `agents/evidence/2026-11-20/restructure-bundle/validate.txt` |
| REQ-035 | `gitfolder` phase done; head matches remote | `tests/unit/deploy/` |
| REQ-036 | public tree scan and file list | the release lane |
| REQ-037 | crewkit public and pinned | `pyproject.toml` |
| REQ-038 | owner's word on the deck; the recording | presentation evidence |
| REQ-039 to REQ-045 | Workato's `wk verify` and `wk proof` | Workato's repository |
| REQ-046 | a read of `brief.md`, `requirements.md` and `presentation/` finds application framing only inside the quoted request | the requirements and presentation |

## Example functions

    # src/weather_signal/asof.py: what a decision may see
    def visible(df: pd.DataFrame, as_of: datetime, keys: Sequence[str], order: str = "known_at") -> pd.DataFrame
    visible(prices, as_of, keys=["ticker", "date"])

    # src/weather_signal/signal/gate.py: the champion gate
    def judge(days: Sequence[Day], *, shuffles: int = SHUFFLES, seed: int = SEED, cost: float = COST) -> Gate
    judge(days)  # Gate(total, p95, passed, n, trades)

    # src/weather_signal/signal/estimate.py: the price a call implies
    def estimate(action: str, *, fit_as_of: str | None, basis: Basis | None,
                 close: tuple[float, date] | None, target: date, cal: Calendar) -> Estimate
    estimate("buy", fit_as_of=champion.fit_as_of, basis=basis, close=(close, day), target=target, cal=cal)

    # the CLI
    weather-signal bootstrap --profile weather-signal --target dev --seed-from ~/Developer/tempstock/data
    python -m weather_signal.deploy.proof run --yes --out <dir>

## Folder structure

    databricks.yml          the bundle
    resources/              one file per job, pipeline, App and schema
    aibi/                   the AI/BI dashboard and the Genie space
    src/weather_signal/     the wheel: ingest, pipeline, signal, catalog, guard, serving, jobs,
                            agent, deploy, research (docs/design.md, Module map)
    src/weather_signal_etl/ the declarative pipeline's transformations
    app/                    the Databricks App (Python 3.11)
    tests/                  unit, contract, spark, app, process, ui, integration
    docs/                   design.md, agent.md, operations.md, known-issues.md
    scripts/                helper scripts
    presentation/           architecture, demo script, deck, claims
    agents/                 the crew's record (private): this SDLC set, state/, journal/,
                            evidence/, knowledge/, targets/, archive/

Where `state/decisions.md` overrides the retired PLAN.md:

- The stock is WMT with SPY and XLP (2026-11-18), not CDW with an IT services ETF.
- The schemas are `raw`, `daily`, `signals`, `app` under `workspace` (2026-11-18, 2026-11-20), not a
  `weather_signal` catalog with bronze, silver and gold; the docs map the tiers.
- Normals are 1961 to 1990 (2026-11-18), not 1991 to 2020.
- The agent runs on the Mac on the Claude Agent SDK, gateway first (2026-11-17), not Databricks-native
  on an MLflow agent, LangGraph or an open-weight model.
- crewkit-plan-langchain is shelved; crewkit-agent-sdk-auth replaced it (2026-11-17).
- Prices: Alpha Vantage live daily bars and one Yahoo history (2026-11-17), not the Yahoo chart
  endpoint hourly; Yahoo's 60-minute WMT bars return for display only (2026-11-20).
- The history fetch lives in `data/fetch`, outside the repository (2026-11-19, 2026-11-20).
- One repository, code at the root, `main` only (2026-11-18, 2026-11-19); notebooks are deleted and
  the evals moved into the package (2026-11-20).
- The champion is the walk's latest refit behind a gate (2026-11-20), not one notebook fit.
- The App's stops are the Free Edition daily limit (an inference, 2026-11-20), not a 24 h stop.

## Sign-off

| Rev | Date | Approver | Kind | Words | Hash |
|---|---|---|---|---|---|
| 1 | 2026-11-21 | owner | approved | "Approve (Recommended), survey 2026-11-21 MST" | 3538f1950144 |
