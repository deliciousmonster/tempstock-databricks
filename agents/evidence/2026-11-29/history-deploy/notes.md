# History fix to dev, 2026-11-29 (MST)

Worktree at 398665b (main's HEAD), profile `weather-signal`, warehouse 5614ef5d495acf76
(the only one). Started 13:41 MST.

## Measured

1. Sign-in: `current-user me` answered, active (01-current-user.txt).
2. Warehouse: one, Serverless Starter Warehouse, STOPPED (02-warehouses.txt).
3. Preflight exited 2: it refuses a linked worktree on `dev`, since bootstrap's agent phase
   would pin the LaunchAgent to it (03-preflight.txt). It never reached the workspace checks.
   The bundle deploy below does not touch the LaunchAgent, so it went ahead on the owner's yes.
4. Validate OK (04-validate.txt).
5. Deploy OK: 6 changed (5 jobs and the pipeline, the wheel at tag `manual`), 0 created,
   0 deleted, 30 unchanged; the App was not among the changes (05-deploy.txt).
6. `bundle run ui_app` redeployed the App (06-run-ui_app.txt). Its build log updated
   `ws_ui/history.py`, `main.py`, `source.py` and the vendored uPlot (08-app-log-tail.txt).
7. `apps get`: compute ACTIVE, app RUNNING, active deployment 01f1ec3580531c59958105efe2af0b21
   SUCCEEDED, created 13:43:15 MST, after the start; before it was 01f1ec27485419eeb90814a1da6ffc5c
   from 12:01 MST (00-app-before.json, 07-app-after.json). The log shows the old process shut
   down at 13:43:19 and `Application startup complete` at 13:43:22 with no shutdown after.
   The build also logged `Security scan failed: scanner run failed`, after which the
   deployment still reported successful.

## Not done

The live check of #history, the range drill-in and reload, and `/api/history` size and time:
this session had no browser tools (no ToolSearch or Claude in Chrome tool was offered), and
the App sits behind Databricks Apps SSO, so no screenshot or network log was taken.

## Open

- A hand deploy uses wheel tag `manual`; bootstrap's next run moves it back to the digest tag.
- Whether this deploy reset the `files/app` folder ACL that bootstrap's `appread` phase sets for
  `weather-signal-agent` was not checked; no grant was read, made or revoked here.
- The commit carries no `Claude-Session:` trailer: a PreToolUse hook refused it as attribution.

## Live check by the Lead, 1:55 pm MST, owner's Chrome

- Loaded `#history` directly and waited 20 s: still on History, with the sampled chart (1,695 of 13,105 days drawn, as the page states).
- Clicked "90 days": the hash became `#/history?from=2026-08-29&to=2026-11-27`.
- Reloaded on that hash: the range held and the page says "Every day from 2026-08-29 to 2026-11-27, 90 days" (live-90-days-after-reload.jpg).
- Not measured: /api/history size and time live (the network log started after the load).
