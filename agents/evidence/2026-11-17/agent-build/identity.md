# Agent identity

`weather-signal-agent` exists and holds its grants from the foundation's `setup.grants`
(`foundation-build/service-principals.md`), but has no OAuth secret. Creating one is an access-key
act the owner hasn't named, so none was created. The build and every live check ran on the
`weather-signal` profile (the owner's user); `test_agent_identity.py` skips with
"identity fell back to `weather-signal`: the agent principal has no OAuth secret yet". The owner's
steps are in the branch's `docs/agent.md`, "The agent principal (owner step)".
