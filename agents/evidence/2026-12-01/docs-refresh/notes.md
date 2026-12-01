# Docs refresh, 2026-12-01

Scope: README.md, docs/*.md, presentation/*.md. Owner's brief of 2026-12-01: present as a demo of
Databricks and crewkit and an exercise in AI evaluation of real-time data against historical patterns.

## Changed (read from the diff)

- README leads with what it is (Databricks, crewkit, evaluation), then the result (gate -2.44 vs p95
  -1.41, claims rows 6i, 4, 6j, 65), then proof-5 (row 42d, new), then architecture and how to run it.
  Cut the Git-folder detail and the "skip ... not tried" aside.
- claims.md: row 1 text, new row 42d (proof-5, from agents/evidence/2026-11-24/proof-5/), row 46 no
  longer gives the old App name as a command, row 52 reworded.
- demo-script.md: History figures brought to the 2026-11-25 rows (51.1% vs 50.2%; 2007-on 2,871 calls
  52.1% vs 52.4%; forecasts 52.7% vs 54.0%); proof section adds proof-5. The fallback screenshot line
  says the image shows the run as of 2026-11-22.
- deck.md, architecture.md: product named TempStock; slide 8 and the architecture page cite proof-5.
  Client and consultant framing replaced with neutral wording.
- docs/design.md title renamed.

## Remaining weather-signal hits (all literal)

Package `weather_signal`, CLI `weather-signal` and its entry points, profile `weather-signal`, service
principals `weather-signal-agent|reader`, secret scope `weather-signal-dev`, state paths under
`~/.local/state/weather-signal`, LaunchAgent label `dev.weather-signal.agent`, the `.bundle/weather-signal`
path, `agents/targets/weather-signal/` paths, and claims row 46's note that the App was
`dev-weather-signal-ui` until 2026-12-01.

## Not changed

- Rows 6a to 7 and 9 to 65 already carry the 2026-11-25 figures; not re-measured.
- docs/known-issues.md and docs/operations.md state crewkit's former private status as history.
- Proof-5 times in row 42d are from its notes.md, which records MST.

## Checks

- Link check (13 relative links in README, docs, presentation): 0 broken.
- `uv run pytest tests/unit -q`: 1524 passed, 3 skipped.
- No em dash, Lovelytics, job, application or hiring wording in scope.
