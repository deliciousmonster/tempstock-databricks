# App stops (dev-weather-signal-ui), 2026-11-19

Sources: system.access.audit (service apps), system.billing.usage (app_name, 0.5 DBU per running hour).

| Instance | Started (startApp) | Stopped | Ran | Stop in audit? |
|---|---|---|---|---|
| A1 | 11-18 6:18 pm MST | 11-18 10:17 pm, our deleteApp | 3 h 59 m | yes, ours |
| A2 | 11-18 11:00 pm MST | 11-19 ~5:26 am (billing: 26 min in the 12:00Z hour) | ~6 h 25 m | no |
| B  | 11-19 2:21 pm MST | before 8:57 pm (found stopped) | under 6 h 36 m | no |
| C  | 11-19 8:58 pm MST | 11-20 3:04-3:06 am (poll.log) | ~6 h 07 m | no |
| D  | 11-20 3:09 am MST | watching (poll.log) | | |

Both platform stops have no audit event from anyone. Status message: "App compute was stopped due to
workspace or account status".

Hypotheses for C, which give different stop times:
- fixed runtime of ~6 h 25 m from start: ~3:23 am MST 11-20;
- idle timeout (~3.5 h after the last visit; A2's last visit was the 1:50 am app-check): ~12:40 am MST;
- the documented 24 h cap: ~8:58 pm MST 11-20.
B's exact stop lands in billing's 03:00Z hour (billing lags ~2 h).

## Result after C (11-20 3:10 am MST)

- B stopped ~8:48 pm MST: billing's 03:00Z hour holds 0.412 DBU, ~1.8 min of it C's start.
- Measured runs to a platform stop: 6 h 25 m (A2), ~6 h 26 m (B), ~6 h 07 m (C).
- Idle timeout ruled out: nobody visited C after ~9:05 pm, and it ran 6 h.
- Daily compute quota unlikely: ingest/snapshot/score kept running across every stop (ingest started 3:05 am, RUNNING).
- Inferred, not documented: a ~6 h app runtime limit on Free Edition, enforced with up to ~25 min lag.
  D (restarted 3:09 am) predicts a stop between ~9:09 and ~9:35 am MST.
- The app's logs at C's stop: websocket 503 (compute already gone).

## Run D and the revised cause (2026-11-20)

Run D was started at 3:09 am MST (10:09:11Z). It stopped between 8:46:42 and 8:48:43 am MST, 5 h 38 min after its start and earlier than the 6 h pattern predicted (9:09 to 9:35 am). Logs are in logs-at-stop-D.txt and the poll in poll.log.

At 8:44 am MST the SQL warehouse had refused a statement, and `warehouses start` answered "Sorry, cannot run the resource because you have hit your free daily limit. Please come back again tomorrow." Afterwards `apps start` answered "Sorry, cannot run Databricks App because you have hit your free daily limit." The stop reason was the same "workspace or account status" as in A2, B and C.

Revised hypothesis, inferred and not measured: the App stops when the Free Edition daily compute limit is reached, not on a fixed 6 h cap. The limit resets at 00:00 UTC. The earlier stops then mark when each day's usage ran out. The next check is to compare A2, B and C against system.billing.usage by UTC day, once the warehouse answers again. No restarter is built: an App can't start while the limit holds, and a paid workspace has no such limit.
