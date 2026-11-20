# Ten-minute demo script

The demo shows a system that makes calls, explains them, and says plainly when its calls are worth nothing. Open four browser tabs before starting: the App, the AI/BI dashboard, the Genie space and `agents/evidence/2026-11-19/proof-2/verify.md` rendered in the repo. Check the App first; see the fallback at the end.

Times are the budget for each section; the cumulative mark is in the heading.

## 0:00 to 1:00. Frame

Say what it is: hourly buy, sell or hold calls on WMT from US temperature, built to find out whether there is anything there. State the result before showing anything: the backtest finds no edge worth trading. Everything after is how that conclusion was reached and why it can be trusted.

Talking point: a client would rather hear "no edge" from a consultant than find it in their P&L. The demo's job is rigour, so the result comes first.

## 1:00 to 3:00. App, Outlook

Click: the App, then **Outlook**.

- Point at the seven rows: today and the next six days, each with the agent's call and the model's signal beside it.
- Open one call's page: it shows the model signal, the hold reason, the forecast anomaly and when the forecast was known, the agent's rationale and a trace summary. The model's `signal_action` appears as the signal, never as a call.
- If a row reads "awaiting guard check", say it is by design: the call is shown only after the guard has checked the hour (`docs/known-issues.md`). The snapshot runs at :15, so the page can lag by one hour.
- If most rows are hold, that is the finding at work, not a fault. Name the hold reason shown.

Talking point: the model decides and Claude explains. Claude has no way to name an action; the database writes the action from the signal table.

## 3:00 to 4:30. App, History

Click: **History**.

- The WMT close from 1991 with the temperature anomaly, and the backtest's buy and sell dots over it.
- Read the measured result printed for the backtest run. Run `h0:threshold_wf:1` measured on the rebuilt dev workspace on 2026-11-20: 6,977 buy and sell calls hit 50.7% against the next close, always buying 50.2%, and random calls on the same days 49.3% (band 48.3% to 50.4%). The gap to always-buy is half a point.
- Say what is inside that: 95% of the trades use the observed ERA5 anomaly as a stand-in, not a forecast. The 331 forecast-input trades hit 51.7% against 52.7% for always-buy.
- Name the blank stretch in the anomaly line, if it shows: the 2008 to 2013 ERA5 gap while the local fetch finishes.

Talking point: a walk-forward refit, a grid fixed before looking, no tuning. The hit rate sits just above the random band (random calls match it 0.8% of the time), but it is half a point over always-buy, before any cost. That is too small to trade, and it is a measured result for one model; it does not prove no model works.

## 4:30 to 5:30. App, Agent runs

Click: **Agent runs**.

- One row per hour: outcome, route, duration. Route reads `databricks-gateway`.
- Show an `ok` row and, if present, a `guard_hold` or `signal_missing` row.

Talking point: a hold row is the system working. The agent never runs on an hour the guard has not verified; if the guard is late the hour is held and recorded, and nothing is guessed. Each Claude call is also logged in the workspace by the AI Gateway.

## 5:30 to 7:00. AI/BI dashboard

Click through the pages in order: **Sources**, **Outlook**, **History**, **How calls firmed**, **Agent and integrity**.

- Sources: freshness and the pipeline expectations. A quarantined forecast shows as a run quarantined, not a red failure, only when one metro at one lead was affected.
- How calls firmed: dates whose call changed between horizon 6 and horizon 0.
- Agent and integrity: runs per day by outcome, route, p50 and max duration, audit problems.

Talking point: the dashboard reads only `v_ui_*` views and says "guard inputs as read" rather than "verified", because a dashboard cannot see when it is viewed. It claims what it can see.

## 7:00 to 8:30. Genie

Open the Genie space and ask, in this order:

1. "What did the agent call for each of the next seven days?" Answered in the 2026-11-19 UI check and matched the outlook (`agents/state/state.md`).
2. "What is the outlook?" Backed by an example query in the space; not recorded as run. Rehearse it.
3. "Which agent runs failed in the last 48 hours, and why?" A sample question in the space; not recorded as run. Rehearse it.

Cut any question that has not answered in rehearsal on the day. Talking point for all three: Genie reads the same six governed views as everything else, and its instructions say what a column is not, for example never to present the signal as a call and never to say a call is verified.

## 8:30 to 9:30. The proof

Show `verify.md` and `verify-agent.md` from the proof run of 2026-11-19: dev was torn down and rebuilt from empty by one bootstrap, then 20 tables, 5 jobs, the App, the agent profile, the LaunchAgent and the first scheduled score run all checked, and the first agent run after the rebuild wrote 7 recommendations for 7 signal rows with 0 downgrades.

Talking point: the repeatable part is the deliverable. A client engagement ends with someone else running this, so it has to come back from nothing, and this one has.

## 9:30 to 10:00. Close

State what would be done for a client next (the deck's last slide before the close): their data in place of WMT, the agent hosted as a workspace job, and the same guard. Stop.

## Fallback if the App is stopped

Databricks stopped the dev App's compute on its own on 2026-11-19, with the message "stopped due to workspace or account status"; the restart came up with no deployment. The jobs and the agent kept running (`docs/known-issues.md`).

1. `databricks apps start dev-weather-signal-ui --profile weather-signal`.
2. If it reports nothing deployed, `databricks apps deploy` from the bundle's `files/app` path.
3. The first sign-in after a restart can show a one-off "Login error" 403; navigate again (seen once, 2026-11-19, `agents/evidence/2026-11-19/app-check/report.md`).
4. If it will not start, show the same three pages from the screenshots in `agents/evidence/2026-11-19/app-check/`, then go on to the dashboard, which does not depend on the App.

Check the App an hour before the demo, not at the start of it.
