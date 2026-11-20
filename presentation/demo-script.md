# Nine-minute demo script

The demo shows a system that makes calls, explains them, and says what its backtest measured. It's planned for nine minutes in a ten-minute slot, with a minute of slack for the fallback or a slow answer. The deck is a separate slot; if the two share one, use deck slides 1, 5, 6 and 10 and start here.

Open five browser tabs before starting: the App, the AI/BI dashboard, the Genie space, and `agents/evidence/2026-11-19/proof-2/verify.md` and `verify-agent.md` rendered from the repo. Check the App an hour before, not at the start; see the fallback at the end.

Cumulative marks are in the headings.

## 0:00 to 0:45. Frame

Say what it is: hourly buy, sell or hold calls on WMT from US temperature, built to find out whether anything is there. State the result before showing anything: calls made from real forecasts did no better than always buying, and once calls on stale observed weather are dropped, nothing from 2007 on did either; the whole run's only lift, 0.4 points, comes from 1991 to 2006, the years the normals were drawn from. Hit rate was measured; returns and costs were not.

Talking point: a client would rather hear that from a consultant than find it in their P&L. The demo's job is rigor, so the result comes first.

## 0:45 to 2:15. App, Outlook

Click: the App, then **Outlook**.

- The seven rows: today and the next six days, each with the agent's call and the model's signal beside it.
- Open one call's page: the model signal, the hold reason, the forecast anomaly and when the forecast was known, the agent's rationale and a trace summary. The model's `signal_action` appears as the signal, never as a call.
- If a row reads "awaiting guard check", say it's by design: the call is shown only after the guard has checked the hour (`docs/known-issues.md`). The snapshot runs at :15, so the page can lag by one hour.
- If most rows are hold, name the reason shown: a stale input, the guard, or an anomaly under the model's threshold.

Talking point: the model decides and Claude explains. Claude has no way to name an action; the database writes the action from the signal table. These calls come from `@champion`, one fit on 1991 to 2006.

## 2:15 to 3:45. App, History

Click: **History**. Say first that this page measures a different model from the one on Outlook: `threshold_wf`, the same threshold model refit each January, with the grid fixed before looking. Don't present it as the live calls' track record.

- The WMT close from 1991 with the temperature anomaly, and the backtest's buy and sell dots.
- From 2007, where the normals don't overlap, with observed inputs older than 14 days dropped (measured 2026-11-20): 2,988 calls hit 51.3% against 52.2% always buying, inside a 95% random band of 49.3% to 52.5%. The 331 calls from real forecasts hit 51.7% against 52.7%.
- The caption is the App's measure of the whole run as stored: 50.7% against 50.2%, above the random band. It includes the 1,369 buys from 2008 to 2013 you can see as one solid run of dots, all made on a single 2007 reading while the ERA5 gap is fetched. With those dropped, and always-buy taken over the days the model traded, the whole run is 50.2% against 49.8%, 0.4 points and just outside its band, and all of it falls before 2007, in the years the normals overlap.
- The backtest has no staleness limit on observed inputs, which is how that frozen reading got in. The normals are 1991 to 2006, so that span is scored against a mean drawn from it; a rerun on 1961 to 1990 is pending.
- Name the blank stretch in the anomaly line, if it shows: the 2008 to 2013 ERA5 gap while the local fetch finishes.

Talking point: this is hit rate only, and no return or cost was measured; WMT is the second stock tried, after a null on CDW. It doesn't show that no model works.

## 3:45 to 4:30. App, Agent runs

Click: **Agent runs**.

- One row per hour: outcome, route, duration. Route reads `databricks-gateway`.
- Show an `ok` row and, if present, a `guard_hold` or `signal_missing` row.

Talking point: a hold row is the system working. The agent never runs on an hour the guard hasn't verified; if the guard is late, the hour is held and recorded. Each Claude call is also logged in the workspace by the AI Gateway.

## 4:30 to 5:30. AI/BI dashboard

Click: **Sources**, **How calls firmed**, then **Agent and integrity**.

- Sources: freshness and pipeline expectations. A forecast column that repeats lead 0 is quarantined for that metro alone, and the signal holds as `forecast_quarantined`.
- How calls firmed: dates whose call changed between horizon 6 and horizon 0.
- Agent and integrity: runs per day by outcome, route, p50 and max duration, audit problems.

Talking point: the dashboard says "guard inputs as read" rather than "verified", because a dashboard can't see when it's viewed. It claims what it can see.

## 5:30 to 6:45. Genie

Ask, in this order:

1. "What did the agent call for each of the next seven days?" Answered in the 2026-11-19 UI check and matched the outlook (`agents/journal/2026-11-20.md`, the 2026-11-19 9:10 pm line).
2. "What is the outlook?" To rehearse: backed by an example query in the space, not recorded as run.
3. "Which agent runs failed in the last 48 hours, and why?" To rehearse: a sample question in the space, not recorded as run.

Drop any question that hasn't answered in rehearsal on the day; two will do. Talking point: the dashboard and Genie read the same six governed views, and Genie's instructions say what a column isn't, for example never to present the signal as a call and never to say a call is verified.

## 6:45 to 8:00. The proof

Show `verify.md` and `verify-agent.md` from the proof run of 2026-11-19. Every `dev_` schema, job, App and Genie space was destroyed and rebuilt by one bootstrap from the repository and the local data folder (the principals were reused). Then 20 tables, 5 jobs, the App, the agent profile, the LaunchAgent and the first scheduled score run were checked, and the first agent run after the rebuild wrote 7 recommendations for 7 signal rows with 0 downgrades.

Talking point: the repeatable part is the deliverable. A client engagement ends with someone else running this, so it has to come back from nothing but a repository and a data folder.

## 8:00 to 8:45. Close

State what I'd do for a client next: their data in place of WMT, the agent hosted as a workspace job, the same guard. Stop. About a minute of slack follows.

## Fallback if the App is stopped

Databricks stopped the dev App's compute on its own on 2026-11-19, with the message "stopped due to workspace or account status"; the restart came up with no deployment. The jobs and the agent kept running (`docs/known-issues.md`).

1. `databricks apps start dev-weather-signal-ui --profile weather-signal`.
2. If it reports nothing deployed, run `databricks apps deploy` for that app from the bundle's `files/app` workspace path. Look the path up and rehearse the exact command once beforehand; it isn't recorded in the repository.
3. The first sign-in after a restart can show a one-off "Login error" 403; navigate again (seen once, 2026-11-19, `agents/evidence/2026-11-19/app-check/report.md`).
4. If it won't start, show the three pages from `agents/evidence/2026-11-19/app-check/*.jpg`, then go on to the dashboard, which doesn't depend on the App. These screenshots predate the backtest result: `history.jpg` reads "No measured result is recorded", and `outlook.jpg` shows every row on hold. Retake all three on the current dev before the demo.
