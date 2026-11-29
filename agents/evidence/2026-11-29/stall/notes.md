# dev stall, read-only diagnosis, 2026-11-29 ~11:55 am MST

Profile `weather-signal`, host dbc-7e43cec9-2c0f. CLI read-only calls only; nothing started or changed.

## Browser
Not done. This agent session had no ToolSearch tool, so the Claude in Chrome tools could not be
loaded. No banner, schedule page or usage page was seen.

## Measured (CLI)
- Auth works: `current-user me` returns the owner's user, active=True.
- Schedules (all UTC, all UNPAUSED): ingest `0 5 * * * ?`, ui-snapshot `0 15 * * * ?`,
  score `0 30 * * * ?`, train `0 45 23 2-9 1 ?` (January only). max_concurrent_runs 1, queue off.
- Last runs, all PERIODIC SUCCESS, times MST 11-28: ingest 11:05 am, ui-snapshot 11:15 am,
  score 10:30 am. Score due 11:30 am never ran.
- `list-runs --active-only`: empty. No skipped, blocked or failed runs exist; the scheduler
  stopped creating runs at all.
- App: compute_status STOPPED, "App compute was stopped due to workspace or account status.";
  app_status UNAVAILABLE "App status is unavailable."; active_deployment None;
  update_time 2026-11-28 12:23 am MST.
- Warehouse 5614ef5d495acf76 STOPPED, no health message.

## Read (docs, Free Edition limitations page)
- Over quota: "your workspace's compute resources will be shut down and unavailable for the rest
  of the day" and, "in extreme cases, the rest of the month." Reset time not stated.
- Apps auto-stop 24 h after start/update; 5 concurrent job tasks per account.

## Inference (not measured)
Runs stopped mid-day (11:15 am MST = 18:15 UTC), not at a day boundary, and did not resume at
the 00:00 UTC reset (5:00 pm MST 11-28). The App message names workspace or account status. This
fits Free Edition's quota shutdown in its "rest of the month" form, or an account-level hold;
a daily cap would have cleared by now. Usage (system.billing.usage) could confirm it but needs
the warehouse, which was not started.

## Browser check (Lead, about 12:10 pm MST 11-29)

Read in Chrome, signed in: workspace home, Compute > SQL warehouses, the App's overview, Jobs & Pipelines. None shows a quota, usage-limit, suspension or billing banner. The App overview reads "Compute status: Stopped · app not deployed", last deploy 1 day ago, and offers Start (not clicked). The warehouse lists 0/1 active with no message. The UI does not name the cause; the API's "stopped due to workspace or account status" is the only reason given anywhere.
