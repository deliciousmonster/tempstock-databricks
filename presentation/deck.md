# weather-signal deck content

Eleven slides. Each has a headline written as a claim, up to five bullets and speaker notes. The visual deck is built from this file; claims.md sources every number.

## 1. Title

**Headline: An agent that makes calls on WMT from the weather, and tells you when they are worth nothing**

- weather-signal: hourly buy, sell or hold on WMT from US temperature, on Databricks Free Edition
- Personal, non-commercial demo; not investment advice
- Jaxon, for the Lovelytics forward-deployed engineer role

Speaker notes: Open by saying the result: the signal does not beat always-buying. Everything in the talk is how that was found, and why it can be trusted. Weather data is by Open-Meteo.com (CC BY 4.0).

## 2. The problem

**Headline: The useful question is whether the signal exists, so the build had to be able to say no**

- A weather thesis for a retail stock is easy to believe and easy to overfit
- A client's risk team will ask who decides, who explains, and what happens when inputs go stale
- The design splits those: a model decides, Claude explains, a guard checks, the database writes
- The plan committed in advance to shipping a model whose test says "no edge", with an agent that holds

Speaker notes: The framing comes from PLAN.md. The point for a client conversation is that a consultant who says "nothing here" before the P&L does is worth more than one who found it later.

## 3. Architecture

**Headline: Everything the signal reads lives in Unity Catalog; one piece runs on a Mac, by design**

- Sources land once, as received, in `raw`; a Lakeflow pipeline builds `daily`; a score job writes `signals`
- The agent runs hourly on the owner's Mac through Databricks Connect and the AI Gateway
- The App, the AI/BI dashboard and the Genie space read the same six `v_ui_*` views
- One Asset Bundle plus a bootstrap deploys all of it

Speaker notes: Show the diagram from architecture.md. The Mac is a trade: it uses the owner's Claude subscription, and the hour runs only while the Mac is on. The hosted alternative is a workspace job on the agent's own principal, which costs per token and gains scheduler, retries and audit.

## 4. Data and governance

**Headline: Every value carries when it became knowable, and one function decides what a decision may see**

- `known_at` on every value; `asof.visible` is the single rule, used by the live frame and the backtest alike
- Signals and recommendations are append-only; CHECK constraints and a guard read each table's id, state and history before and after each score
- Separate principals for the jobs' runner and the agent; the agent can write `recommendations` and `agent_runs` and read the rest
- Bad forecast columns are quarantined one metro at a time, and the signal holds with a named reason

Speaker notes: A backtest that peeks at a value before it existed produces a flattering lie. Here a backfilled ERA5 day is treated as known eight days after its date, and the 1961 to 1990 normals end before the first scored session. The agent principal is in `setup.grants`; the tamper tests ran as the owner, not as the runner or the agent principal, which is stated in the design note.

## 5. The signal and the result

**Headline: The backtest finds no edge worth trading, and it says so on the History page**

- Walk-forward threshold model, refit each January, grid fixed before looking: 6,977 calls on WMT sessions from 1991
- Hit rate against the next close: 50.7%; always buying: 50.2%; random calls on the same days: 49.3% (band 48.3% to 50.4%)
- 95% of those calls use the observed anomaly as a stand-in; the 331 forecast-input calls hit 51.7% against 52.7% for always-buy
- An earlier metro study, on the stock before the switch to WMT, found no metro or combination that survived a 2021 to 2026 holdout (smallest Holm p 0.58)

Speaker notes: This is measured on the rebuilt dev workspace on 2026-11-20 with the App's own measure code. The whole-run hit rate sits just above the random band, by about a quarter of a point; it is half a point above always-buy and before any cost, so it is not tradeable, and the forecast-only slice is inside its band. Say it exactly that way. The metro study (CDW, not WMT) is the thing to be careful with: it ran before the stock switch and has not been rerun on WMT. The earlier whole-run CDW figures were 51.1% for buy and sell against 53.3% for always-buy.

## 6. The agent

**Headline: Claude explains the call and may soften it to hold; it cannot name an action**

- Three narrow tools over UC functions; the rationale is Claude's, the action is the model's
- The database writes the action from the signal table with a `MERGE`; the agent binds a downgrade and a reason, never an action
- Each model call goes through the AI Gateway and is logged in the workspace, matched to its hour
- The Mac's launchd runs the hour at :40, isolated from the owner's Claude Code setup

Speaker notes: In the proof run the agent wrote 7 recommendations for 7 signal rows, 0 downgrades. A downgrade has not been exercised in the evidence shown here; say that if asked. Databricks documents the subscription provider service for a developer running `ug claude`; this unattended use works as measured and is not documented.

## 7. The guard and the failure modes

**Headline: The system holds, and records why, whenever it cannot trust an hour**

- The agent waits until the guard has verified the hour, and holds as `guard_hold` at :55 if it has not
- A deadline dump and a watchdog end a stuck run with every process it started
- Stale prices hold the signal; a forecast older than 30 hours counts as stale
- On the first look at the rebuilt dev, all seven outlook rows held on `stale_prices`, because the newest WMT close wasn't yet knowable

Speaker notes: The last bullet is the useful one: a visible, named hold instead of a quiet wrong number. The agent waits on the guard because timing measured on 2026-11-19 showed the score job's check ending 12 to 16 minutes after its start, and the :40 runs on two hours read the guard first and held.

## 8. Operating it

**Headline: Dev was torn down and rebuilt from an empty workspace by one command, and verified**

- `weather-signal bootstrap` builds principals, bundle, secret, seed, catch-up, model, App, Genie space and the LaunchAgent
- The proof run archived dev, destroyed it, rebuilt it and passed `verify` and `verify-agent` on 2026-11-19
- The first proof run stopped at destroy on a retention hold, and its verify checks mis-graded two items; both were fixed and the proof rerun
- CI on GitHub runs lint, types and the offline suite with no secret; the latest main run is green

Speaker notes: The proof is the deliverable a client cares about: the system can be handed over. Name the limits: CI skips the agent's layers because its dependency is private, and `tests/ui` needs the Mac's Chrome.

## 9. What is not finished

**Headline: The known gaps are written down, with their workarounds**

- Free Edition can stop the App's compute; `databricks apps start` brings it back, and the jobs and agent keep running
- The agent is one host on a Mac; a lost disk stops it until it is reinstalled
- The metro study has not been rerun on WMT, and the 2008 to 2013 ERA5 span was still being fetched
- Known issues, each with a workaround, are in `docs/known-issues.md`

Speaker notes: Offering the list is the credibility move. Everything here is also in the repository.

## 10. What I would do for a client next

**Headline: Keep the controls, swap the subject, and host the agent in the workspace**

- Replace the weather and the stock with the client's data and decision; keep `known_at`, the guard and the append-only tables
- Move the agent to a workspace job on its own service principal, with scheduler, retries and audit
- Fix the question before the build: what result would count as no, and where it will be shown
- Run the from-empty proof in the client's workspace before handover

Speaker notes: These are proposals, expected rather than measured. The hosted agent costs per token against the Mac's subscription, and needs the principal's OAuth secret, which bootstrap already creates.

## 11. Close

**Headline: The part to trust is the method, and the repository shows it**

- Result first: no edge worth trading on WMT
- A decision split a risk team can audit
- A deployment that rebuilds from empty

Speaker notes: Stop here and take questions. Offer the demo: App, dashboard, Genie, then the proof report.
