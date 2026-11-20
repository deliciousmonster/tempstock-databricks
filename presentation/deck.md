# weather-signal deck content

Eleven slides. Each has a headline written as a claim, up to five bullets and speaker notes. The visual deck is built from this file; claims.md sources every number. If the deck and the demo share one slot, use slides 1, 5, 6 and 10 and go straight to the demo.

## 1. Title

**Headline: Hourly calls on WMT from the weather, built to show whether they're worth anything**

- weather-signal: buy, sell or hold on WMT from US temperature, on Databricks Free Edition
- Personal, non-commercial demo; not investment advice
- Jaxon, for the Lovelytics forward-deployed engineer role

Speaker notes: Open with the result, as measured: calls made from real forecasts did no better than always buying, and the small lift over the whole run comes from week-old weather and includes years the normals were drawn from. Hit rate is all that was measured; no returns or costs were. Everything after is how that was found and why the method can be trusted.

## 2. The problem

**Headline: The useful question is whether the signal exists, so the build had to be able to say no**

- A weather thesis for a retail stock is easy to believe and easy to overfit
- A client's risk team will ask who decides, who explains, and what happens when inputs go stale
- The design splits those: a model decides, Claude explains, a guard checks, the database writes
- The plan committed in advance to shipping a model whose test says "no edge", with an agent that holds

Speaker notes: The framing comes from PLAN.md. For a client conversation, a consultant who says "nothing here" before the P&L does saves the client the loss.

## 3. Architecture

**Headline: Everything the signal reads lives in Unity Catalog; one piece runs on a Mac, by design**

- Sources land once, as received, in `raw`; a Lakeflow pipeline builds `daily`; a score job writes `signals`
- The agent runs hourly on my Mac through Databricks Connect and the AI Gateway
- The dashboard and the Genie space read the same six `v_ui_*` views; the App reads those and the backtest view
- One Asset Bundle plus a bootstrap deploys all of it
- Weather data by Open-Meteo.com (CC BY 4.0)

Speaker notes: Show the diagram from architecture.md. The Mac is a trade: it uses my Claude subscription, and the hour runs only while the Mac is on. The hosted alternative is a workspace job on the agent's own principal, which costs per token and gains scheduler, retries and audit.

## 4. Data and governance

**Headline: Every value carries when it became knowable, and one function decides what a decision may see**

- `known_at` on every value; `asof.visible` is the single rule, used by the live frame and the backtest alike
- Signals and recommendations are append-only with CHECK constraints; a guard reads each table's id, state and history before and after each score
- Separate principals for the jobs' runner and the agent; the agent can read and execute in `signals` and write only `recommendations` and `agent_runs`
- Bad forecast columns are quarantined one metro at a time, and the signal holds with a named reason

Speaker notes: A backtest that peeks at a value before it existed produces a flattering lie, so the next slide says where this one peeks. A backfilled ERA5 day is treated as known eight days after its date. The tamper tests ran as the owner, not as the runner or the agent principal; the design note says so. In Q&A: the observed value is ERA5's latest revision, not as first seen, and the fit pools observed and forecast inputs as one feature.

## 5. The signal and the result

**Headline: From 2007, calls hit 51.75% against 52.4% for always buying; on real forecasts, 51.7% against 52.7%**

- 2007 to 2026, no overlap with the normals: 4,367 calls hit 51.75%; always-buy 52.4%; 95% random band 50.2% to 52.6%
- Real forecasts, 331 calls: 51.7% against 52.7% always-buy; the whole-run half-point lift (50.7% vs 50.2%, 6,977 calls) is on week-old weather
- The dev set used 1991 to 2006 normals, years the whole run also scores; a rerun on 1961 to 1990 normals is pending
- Hit rate only: no returns and no costs measured

Speaker notes: Say the normals peek plainly. The design calls for 1961 to 1990 normals, which end before the first scored session. The dev set measured here fell back to 1991 to 2006 because 1978 to 1990 had not landed, so anomalies in 1991 to 2006 use a mean from scored years. That is why the slide leads with 2007 on, which has no overlap. The whole run (1991 on) shows 50.7% against 50.2% always-buy, just outside its 95% band (the same number of buys and sells placed on random days reaches it about 0.8% of the time, a normal approximation); 95% of those calls trade on the weather of about a week earlier, because no archived forecast was visible for them. "Too small to survive costs" is expected, not measured. WMT is the second stock tried, after a null on CDW (51.1% vs 53.3%), and an earlier metro study on CDW found no metro that survived a 2021 to 2026 holdout (smallest Holm p 0.58); it has not been rerun on WMT. The calls on the Outlook come from `@champion`, one fit on 1991 to 2006. History measures `threshold_wf`, the same threshold model refit each January. They are not one model, and this slide's numbers are the second.

## 6. The agent

**Headline: Claude explains the call and may soften it to hold; it cannot name an action**

- Three narrow tools over UC functions; the rationale is Claude's, the action is the model's
- The database writes the action from the signal table with a `MERGE`; the agent binds a downgrade and a reason, never an action
- Each model call goes through the AI Gateway and is logged in the workspace; only a failed gateway pre-check goes direct, recorded as `direct_fallback`
- launchd runs the hour at :40 on my Mac, isolated from my Claude Code setup
- Evaluation of the rationale isn't built; MLflow traces are kept per call

Speaker notes: In the proof run the agent wrote 7 recommendations for 7 signal rows, 0 downgrades. A downgrade hasn't been exercised in the evidence shown here; say so if asked. The model is `stock_signal@champion`, registered in Unity Catalog by the train job. `run_eval.py` refuses without the evaluation table, which doesn't exist yet. Databricks documents the subscription provider service for a developer running `ug claude`; this unattended use works as measured and isn't documented.

## 7. The guard and the failure modes

**Headline: The system holds, and records why, whenever it can't trust an hour**

- The agent waits until the guard has verified the hour, and holds as `guard_hold` at :55 if it hasn't
- A deadline dump and a watchdog end a stuck run with every process it started
- Stale prices hold the signal; a forecast older than 30 hours counts as stale
- On 2026-11-19, a fresh dev set held h0 to h5 on `stale_prices` and h6 on `horizon_unavailable`

Speaker notes: A visible, named hold beats a quiet wrong number. The agent waits on the guard because timing measured on 2026-11-19 showed the score job's check ending 12 to 16 minutes after its start, and the :40 runs on two hours read the guard first and held.

## 8. Operating it

**Headline: Dev was destroyed and rebuilt by one command, and verified**

- `weather-signal bootstrap` builds principals, bundle, secret, seed, catch-up, model, App, Genie space and the LaunchAgent
- The proof run destroyed every `dev_` schema, job, App and Genie space, rebuilt them from the repository and the local data folder, and passed `verify` and `verify-agent` on 2026-11-19
- The first proof run stopped at destroy on the bundle's `prevent_destroy`; the second run's verify mis-graded two checks; both were fixed and the checks rerun
- CI on GitHub runs lint, types and the offline suite with no secret; the latest main run is green

Speaker notes: The proof is what a client cares about: the system can be handed over. The principals were reused, not recreated. Name the limits: CI skips the agent's layers because their dependency is private, and `tests/ui` needs the Mac's Chrome.

## 9. What is not finished

**Headline: The known gaps are written down, with their workarounds**

- Databricks stopped the App's compute once, on 2026-11-19 ("workspace or account status"); `databricks apps start` brings it back
- The agent is one host on a Mac; a lost disk stops it until it's reinstalled
- The metro study hasn't been rerun on WMT, the normals rerun is pending, and the 2008 to 2013 ERA5 span was still being fetched
- Known issues, each with a workaround, are in `docs/known-issues.md`

Speaker notes: Everything here is also in the repository.

## 10. What I would do for a client next

**Headline: Keep the controls, swap the subject, and host the agent in the workspace**

- Replace the weather and the stock with the client's data and decision; keep `known_at`, the guard and the append-only tables
- Move the agent to a workspace job on its own service principal, with scheduler, retries and audit
- Fix the question before the build: what result would count as no, and where it will be shown
- Run the destroy-and-rebuild proof in the client's workspace before handover

Speaker notes: These are proposals, expected rather than measured. The hosted agent costs per token against the Mac's subscription. Bootstrap already creates the agent principal's OAuth secret.

## 11. Close

**Headline: The method is the part to trust, and the repository shows it**

- Result first: calls from forecasts did no better than always buying; the half-point whole-run lift is week-old weather with no costs measured
- A decision split a risk team can audit
- A deployment that rebuilds from the repository and a data folder

Speaker notes: Stop here and take questions. Offer the demo: App, dashboard, Genie, then the proof report.
