# crewkit pin, 2026-11-17

git ls-remote https://github.com/deliciousmonster/crewkit.git: HEAD and main at 423704f (0.15.0); no ref at 258ef9b.
git fetch --depth 1 <url> 258ef9b: 'fatal: couldn't find remote ref 258ef9b'. Pinned as a path dependency on ~/Developer/crews/crewkit-agent-sdk (258ef9b, crewkit 0.16.0), with a TODO to move to v0.16.0 once tagged.

Later the same day: v0.16.0 tagged and pushed (6a480b4). `[tool.uv.sources]` now reads
`crewkit = { git = "https://github.com/deliciousmonster/crewkit.git", tag = "v0.16.0" }`; `uv lock -P crewkit`
resolved `git+...?tag=v0.16.0#6a480b41`; the fetch went through gh's credential helper, no token written
anywhere. The TODO is gone. The suite reran green after the move (unit, contract, process: 382 passed).
