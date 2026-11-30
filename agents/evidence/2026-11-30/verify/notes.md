# dev proof verify rerun, 2026-11-30 8:42 to 8:44 am MST

Read-only. Nothing deployed, restarted, run or granted. Code: main at 6840505, which holds the
checker fix a79ee30. `bootstrap.json` and `bootstrap.log` are fresh copies of proof-5's
(agents/evidence/2026-11-24/proof-5/), byte-identical after the run, so proof-5's own report is
untouched.

    UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-default-groups --group connect --extra agent \
      python -m weather_signal.deploy.proof verify --profile weather-signal \
      --seed-from ~/Developer/tempstock/data --out agents/evidence/2026-11-30/verify --wait-min 5

Exit 0. Result: 38 of 38 (`verify.md`, `verify.json`, `verify-stdout.log`).

## Yesterday's two failures (measured)

- `bootstrap phases` passes: "exit 0; reader, readercheck added after this bootstrap began". The
  `PHASE_SINCE` path in the fix is what judged proof-5's 11-24 log.
- `app serving` passes: "deployment 01f1ecab... startup complete" (3:49:17 am MST today). This
  is not a live test of the redeploy fix. The App was deployed again at 3:49 am (deployment
  01f1ecab..., not yesterday's 01f1ec35...), and its 200-line log tail, read separately at
  8:45 am, starts at that runtime start and holds no `Application shutdown` line at all. So the
  check passed without meeting the old-process shutdown that failed it yesterday; that case rests
  on the fix's unit test (read, not rerun here). Who or what deployed at 3:49 am was not traced.

## Not kept here

The App log tail itself is not copied into this folder (it names a workspace user path); only the
lines above were read from it.
