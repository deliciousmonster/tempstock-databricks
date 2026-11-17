# Unity Gateway probe, 2026-11-17

Workspace: profile `weather-signal`, dbc-7e43cec9-2c0f (Free Edition). Doc read: ai-gateway/coding-agent-claude, claude-max-anthropic-enterprise-support, create-model-provider-services, usage-tracking (fetched with curl, read as text).

## Step 1: what the docs offer, what Free Edition accepts
- Doc, read: two Anthropic provider modes, "Claude Max / Enterprise" (stores no credential; each caller's Anthropic OAuth token is forwarded) and API key. Requires CREATE SERVICE, USE CATALOG, USE SCHEMA.
- Measured: both are accepted by the REST API on this workspace. The REST field for the subscription mode is `config.anthropic.relayed` (not in the docs I read; found from the API's error messages). The API key mode (`config.anthropic.direct.api_key`) was not tried; no key may be entered.
- Refusals recorded on the way: `Error: config.provider must set the variant matching config.provider_type`; `Anthropic requires either config.anthropic.direct (with an api_key) or config.anthropic.relayed on Create`; `config.targets must contain at least one entry when config.allow_all_targets=false`. None is an edition refusal.

## Step 2: provider service (kept)
Created by `databricks api post /api/2.1/unity-catalog/model-provider-services?parent=schemas/workspace.default&model_provider_service_id=claude_subscription` with
`{"config":{"provider_type":"EXTERNAL_MODEL_PROVIDER_TYPE_ANTHROPIC","allow_all_targets":true,"anthropic":{"relayed":{}}}}`.
Name: `workspace.default.claude_subscription` (id c110e9b4-61cd-4d87-9f4d-ef97a6d6a22e). Catalog is `workspace`, not `main`. No owner sign-in or consent was needed: the Claude Code on this machine was already logged in (`claude auth status`: claude.ai, expires 2026-12-08). Nothing was entered or accepted.

## Step 3: one Haiku call
- Measured: `claude -p ... --model claude-haiku-4-5 --setting-sources project --strict-mcp-config --mcp-config {"mcpServers":{}}` with ANTHROPIC_BASE_URL=https://<host>/ai-gateway/anthropic and ANTHROPIC_CUSTOM_HEADERS carrying `X-Databricks-AI-Gateway-Token: Bearer <databricks auth token>` and `Databricks-Model-Provider-Service: workspace.default.claude_subscription`. Reply "pong", rc 0, wall 8.4 s (API 1.8 s), 10 input + 22,036 cache-creation + 41 output tokens, client-reported cost $0.044 at list (billed to the subscription, not measured).
- `/ai-gateway/anthropic/v1/models` with only the Databricks token still returns 200 with `data: []` (measured). The models list stays empty without a caller's Anthropic token and the provider header; I did not extract the owner's OAuth token to test that.
- Not proven: that this request travelled through the gateway. The call succeeds the same way if the base URL were ignored. The usage row (step 4) is the proof and was not read.

## Step 4: usage table
- Measured: table is `system.ai_gateway.usage` (schema `ai_gateway` exists in `system`; `system.ai` is a different, empty-listing schema). Docs say rows arrive within about one hour, longer on new workspaces.
- Not measured: the Serverless Starter Warehouse (2X-Small, Pro) stayed in STARTING with "Cluster Start-up Delayed" for over 20 minutes, so no SQL ran. Re-run the query in `q.json` style once it starts (statement below).
- Read from the doc schema, not run: caller = `requester`, `requester_type`, `auth_mode`, `user_agent`, `session_metadata` (coding_agent, agent_version); model = `destination_model`, `destination_name`, `service_name` (here `workspace.default.claude_subscription`), `service_type` = MODEL_PROVIDER_SERVICE; tokens = `input_tokens`, `output_tokens`, `total_tokens`, `token_details` (cache read/creation); subscription use = `invocation_metadata.relayed`; also `latency_ms`, `status_code`, `request_tags`.

```sql
SELECT event_time, service_name, destination_model, requester, input_tokens, output_tokens,
       token_details, invocation_metadata, session_metadata, status_code
FROM system.ai_gateway.usage WHERE event_time > current_timestamp() - INTERVAL 1 DAY ORDER BY event_time DESC;
```
Reading it needs account admin and metastore admin by default (doc); not checked for this owner.

## Step 5: open-weight model on the Messages API
Measured: POST `/ai-gateway/anthropic/v1/messages` with the Databricks token and model `system.ai.gpt-oss-120b` returned 200 in 1.0 s, a Messages-shaped body (a `thinking` block, then `text: "pong"`, usage 108 in / 26 out). `databricks-gpt-oss-120b` and `gpt-oss-120b` each returned 403 "is no longer available. Use Unity Catalog model services." (two extra refusals, no spend). The model service names come from `databricks ai-gateway list-model-services --parent schemas/system.ai`.

## Cleanup
Created: `workspace.default.claude_subscription` only (kept). Scratch under the session scratchpad `gp-run`. No keys, no commits, no processes started beyond the CLI calls; the warehouse was already STARTING when first listed.

## Consequence for the hourly agent
Expected, not measured: a headless hourly run needs the owner's Claude OAuth token on whatever machine runs it, and it bills the owner's subscription limits; the gateway adds the Databricks token and the usage row. The Anthropic note the owner already recorded for plan mode applies here too. The open-weight route works today without any Claude credential but is not Claude.

## Step 4 closed by the Lead (measured, 2026-11-17)
The SQL warehouse was still STARTING, so the Lead ran the statement over Databricks Connect serverless (`databricks-connect` 17, profile weather-signal). `system.ai_gateway.usage` returned 2 rows for the day:
- 12:02:58 `workspace.default.claude_subscription`, `claude-haiku-4-5`, USER/OAUTH, 22,046 in / 41 out, `invocation_metadata.relayed = true`, 200.
- 12:03:26 `system.ai.gpt-oss-120b`, USER/OAUTH, 108 in / 26 out, relayed false, 200.
The Haiku call went through the gateway on the subscription. The owner can read the usage table as workspace admin on Free Edition.
