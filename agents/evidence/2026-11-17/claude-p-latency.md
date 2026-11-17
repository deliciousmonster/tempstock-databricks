# claude -p cold-call latency, 2026-11-17 (measured)

`claude -p "Reply with the single word ok." --model haiku --no-session-persistence --output-format json`, ANTHROPIC_API_KEY unset, this Mac.

| run | wall s | duration_ms | duration_api_ms |
|---|---|---|---|
| user MCP config | 5.13 / 3.62 / 5.70 | 1139 / 1034 / 1340 | 1000 / 783 / 912 |
| --strict-mcp-config, none | 2.81 / 4.88 / 3.39 | 1121 / 1632 / 1265 | 974 / 868 / 944 |

About 1 s is the model; 2 to 4 s is process start, paid once per cold process. crewkit >= 0.5.0 keeps one stream-json process per conversation (developercrew README: startup 1.24 s to 0.14 s a call on a small benchmark; crew-scale baseline 629 s / 55 calls before pooling, not rerun).
Yeti does not use claude -p: crates/plugins/yeti-ai/src/prompt.rs calls the provider API with a key from yeti-config's llm block.
