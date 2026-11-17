# Intake: weather-signal

| Question | Answer | Source |
|---|---|---|
| Role | "Head of Anthropic Forward Deployed Engineering (FDE)", Lovelytics; Canada, United States | job-boards.greenhouse.io/lovelytics/jobs/4362198009, read 2026-11-17 |
| Named tech | Claude, MCP, Databricks, LangGraph, LangChain, LlamaIndex, RAG, agents, tool calling, Cowork and Code, Python | same |
| Weather history | Open-Meteo archive API; multi-coordinate requests; daily and hourly `temperature_2m` | probed 2026-11-17, `evidence/2026-11-17/archive-sample.json` |
| Weather forecast | Open-Meteo forecast API; 10 days hourly confirmed (240 rows); 16 days max per docs | probed 2026-11-17, `evidence/2026-11-17/forecast-sample.json` |
| Open-Meteo terms | Free non-commercial, CC-BY 4.0; 600/min, 5,000/h, 10,000/day; "promotional activities" listed as commercial | open-meteo.com/en/terms, read 2026-11-17 |
| CDW prices | Yahoo chart endpoint (undocumented); daily 2013-06-27 onward, 3,369 rows; hourly from 2023-12-20 | probed 2026-11-17, `evidence/2026-11-17/yahoo-daily.json`, `yahoo-hourly.json` |
| Stooq | Blocked behind a JavaScript challenge | `evidence/2026-11-17/stooq.csv` |
| Databricks access | No CLI, no `~/.databrickscfg`, no env profile on this Mac | checked 2026-11-17 |
| crewkit | v0.14.1, private repository, `~/Developer/crews/crewkit` | its README, read 2026-11-17 |
