---
name: workspace-weather-signal
description: The Databricks workspace for weather-signal: host, profile, region, what the trial has and lacks, measured 2026-11-17.
metadata:
  type: reference
---

- Host `https://dbc-7e43cec9-2c0f.cloud.databricks.com`, CLI profile `weather-signal` (OAuth, `databricks auth login`), CLI v1.26.0 in `~/.local/bin`. AWS `us-east-2`, serverless, trial.
- Catalogs: `workspace`, `system`, `samples`. One SQL warehouse, "Serverless Starter Warehouse", 2X-Small, stopped. No apps.
- Serving endpoints: 11 open-weight foundation models (GPT-OSS, Qwen, Llama, Gemma, embeddings); no `databricks-claude-*` endpoint. Measured 2026-11-17, `evidence/2026-11-17/databricks/serving-endpoints.json`.
- Outbound from a serverless job: Open-Meteo forecast and archive 200, Yahoo chart 200, api.anthropic.com 401 (reachable). Measured 2026-11-17, `evidence/2026-11-17/databricks/egress-output.txt`; the personal-email trial's network restriction did not block these hosts.
- Probe script: `evidence/2026-12-01/workspace-cleanup/egress_probe.py`, copied from `/Workspace/Users/<me>/weather-signal/probes/egress_probe.py`; the workspace copy was removed 2026-12-01.
