# Grants for the relay, read with the owner's profile on dev

Agent principal: weather-signal-agent, application id 1d4f74a4-5668-406b-bcbe-9373c9244fb8.
Relay: model provider service `workspace.default.weather_signal_agent` (securable type
MODEL_PROVIDER_SERVICE, config anthropic=relayed, owner the workspace owner).

## Before (2:15 pm MST)

`databricks grants get MODEL_PROVIDER_SERVICE workspace.default.weather_signal_agent`:

    {}

`grants get-effective schema workspace.default --principal <agent>`:

    _workspace_users_workspace_<id>  [USE_SCHEMA]

`grants get catalog workspace --principal <agent>`:

    <agent>                          [USE_CATALOG]   (setup.grants)
    _workspace_users_workspace_<id>  [USE_CATALOG]

Preflight as weather-signal-agent: token ok; `GET model-provider-services/<service>` 403
(`databricks_gateway_auth`); `GET /ai-gateway/anthropic/v1/models` 200. The hour would have
fallen back to direct on this profile.

## Grant (2:22 pm MST)

Applied by `weather_signal.deploy.agent.grant_relay`, the code bootstrap's `agent` phase runs,
driven once against dev with the real CLI runner:

    granted before: False
    agent: weather-signal-agent may EXECUTE workspace.default.weather_signal_agent
    granted after: True

Its one call: `databricks grants update MODEL_PROVIDER_SERVICE workspace.default.weather_signal_agent
--json {"changes":[{"principal":"<agent>","add":["EXECUTE"]}]}`.

## After

    {"privilege_assignments":[{"principal":"1d4f74a4-5668-406b-bcbe-9373c9244fb8","privileges":["EXECUTE"]}]}

Preflight as weather-signal-agent: service GET 200, models GET 200. Nothing was granted on
`workspace.default` or the `workspace` catalog; the users group's CREATE privileges stay revoked.
