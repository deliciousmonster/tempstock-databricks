# Service principals, created 2026-11-17 (dev, profile weather-signal)

Read back with `databricks service-principals list` on 2026-11-17:

| Name | Application id | Active | OAuth secret |
|---|---|---|---|
| weather-signal-runner | 1b895fd1-ff55-476c-80dc-d420fa2f3fd4 | yes | none created |
| weather-signal-agent | 1d4f74a4-5668-406b-bcbe-9373c9244fb8 | yes | none created |

Grants on dev_gold.signal and dev_gold.recommendations were applied by `weather-signal setup`
(dev-setup-1.txt). Neither principal has run anything: the jobs still run as the deploying user,
and the agent contract test skips without a `weather-signal-agent` CLI profile. Both are unmeasured.
