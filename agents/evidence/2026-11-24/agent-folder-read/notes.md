# Agent read on dev's files/app (2026-11-24, morning MST)

Owner ruling 2026-11-24: "Grant read on files/app only (Recommended)". Code: the `appread` phase,
src/weather_signal/deploy/app_read.py, after `app` in src/weather_signal/deploy/phases.py.

## Measured on dev (profile `weather-signal`)

1. Waited for the in-flight dev bootstrap to exit (it ended with `live: ran`, `gitfolder: done`).
2. Before the grant: `workspace get-status` of
   `/Workspace/Users/<owner>/.bundle/weather-signal/dev/files/app` gave DIRECTORY 2152372516675787.
   `get-permissions directories 2152372516675787` listed the owner (CAN_MANAGE, inherited), the
   admins group (CAN_MANAGE, inherited) and weather-signal-runner (CAN_READ, inherited from the
   target's CAN_VIEW). No entry for weather-signal-agent.
   Listing the folder as weather-signal-agent (SDK, OAuth M2M from its CLI profile, the client
   `app_check.client` builds) returned 0 entries and no error: the "no files found" of 2026-11-23.
3. Drove the phases `principals` and `appread` alone with the real CLI:
   `principals: done`, `appread: weather-signal-agent can read .../dev/files/app`, `appread: ran`, exit 0.
4. After: `get-permissions directories 2152372516675787` lists the same three entries plus
   weather-signal-agent CAN_READ, not inherited. Nothing else changed.
5. A second drive printed `appread: done` and wrote nothing.
6. The App read RUNNING, compute ACTIVE, active deployment SUCCEEDED (9:18 am MST).
   Listing the folder as the agent again returned 3 entries: requirements.txt, static, ws_ui.

## Not done

- No `apps deploy` as the agent. The App's command is only in the bundle's config
  (resources/weather_signal_ui.app.yml), so a bare `apps deploy` would be a commandless deployment,
  the drift recorded on 2026-11-23. The listing above is the read the deployment needs; a real
  restart by the agent's hourly check is still to be seen at the next Databricks stop.
- The client secret never left `~/.databrickscfg`; the scripts printed no header or token.
