# Final sync and verify, 2026-12-01 11:48 am to 12:51 pm MST

Owner: "Sync the Git folder". Profile `weather-signal`. Nothing deployed, run, granted or
scheduled. The only write was `databricks repos update` on the Git folder, and it was a no-op.

## Git folder (id 4378943080997590)

Before and after: branch main, head e0ec39a (measured 11:48 am and 12:50 pm).

`gitfolder` can't run alone: bootstrap's `--only` takes `preflight` and nothing else. So I ran
`databricks repos update 4378943080997590 --branch main` twice (11:48 am); each returned rc 0 with
an empty body, and the head stayed at e0ec39a.

The folder tracks `config.GIT_FOLDER_URL`, the public release repo
github.com/deliciousmonster/tempstock-databricks, whose main is e0ec39a (`git ls-remote`, 12:50 pm).
origin is tempstock-databricks-private, main at a6754cf. So the folder already sits at its own
remote's head. Putting it on origin's head would mean re-pointing it at the private repo (a new
folder or a URL change), which the 11-21 decisions don't call for and which goes past "touch nothing
else". Not done; the owner decides.

## Proof verify, from the main checkout at a6754cf

`bootstrap.json` and `bootstrap.log` are fresh copies of proof-5's (2026-11-24/proof-5). Their
sha1s match proof-5's after both runs (544385de..., 2cbb4b97...).

    UV_PROJECT_ENVIRONMENT=.venv-connect uv run --no-default-groups --group connect --extra agent \
      python -m weather_signal.deploy.proof verify --profile weather-signal \
      --seed-from ~/Developer/tempstock/data --out agents/evidence/2026-12-01/final-verify --wait-min 5

Run 1, 11:49 to 11:55 am: exit 1, 37 of 38 (`run1-1149-verify.{md,json}`, `run1-1149-verify-stdout.log`).
The `launch agent` check passes from the main checkout, and the App checks find dev-tempstock.

The one failure:

    | FAIL | App serves the outlook | HTTP 200, 7 calls; v_ui_outlook 7; differ on 2026-12-01 hold, 2026-12-01 hold, ... 2026-12-07 hold, 2026-12-07 hold |

Each date appears twice with the same action, so the as_of differs. Measured at 11:56 am:
/api/outlook served snapshot as_of 17:30Z (10:30 am MST; snapshot built 11:18 am), while
v_ui_outlook held as_of 18:30Z (11:30 am), written by the 11:40 agent hour. The snapshot job runs
at :15 every hour (`resources/ui_snapshot.job.yml`, `0 15 * * * ?` UTC). So from each agent hour's
write (about :44) to the next :15 rebuild, the App lags the view by an hour, and a 5-minute poll
can't bridge that. This is a checker fault (the check depends on time of hour), not a dev fault.
11-30's 38 of 38 ran at 8:42 am, before that hour's agent write.

Run 2, 12:22 pm, after the 12:15 rebuild: no checks ran. The SDK couldn't authenticate the
`weather-signal` profile (`run2-1222-auth-fail.txt`: "the refresh token is invalid"). The CLI on the
same profile still answered then, from a cached access token that expires 12:56 pm. Not rerun: the
fix is the owner's `databricks auth login --profile weather-signal`, and after 12:44 the agent hour
had moved the view again.

## The 12:40 pm agent hour (launchd dev.weather-signal.agent)

I waited for the hour with a bounded background shell on the log, not by polling. Lines in
`agent-1240-hour.log`.

- 12:49:55 pm: `app check: dev-tempstock compute ACTIVE, deployed`. launchd last exit 0.
- Run row (workspace.dev_signals.agent_runs): run_id e359f2fa..., as_of 19:30Z (12:30 pm),
  started 12:40:08 pm, outcome ok, rows_written 7, error null.
- Its trace tr-14468ff6... is in experiment 1254185069330042, the bundle's
  `.bundle/weather-signal/dev/TempStock agent` (the one tagged `weather_signal_experiment=dev_agent`),
  status OK.

The 11:40 hour, for contrast, failed its app check against dev-weather-signal-ui (NotFound).
