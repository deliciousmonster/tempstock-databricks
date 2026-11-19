# deploy-ready: plan

Owner, 2026-11-19: "Proceed" on the Lead's list to make the app complete, proven and mechanically
deployable from the local repo to a Databricks workspace. Data load is out of scope (the local fetch
in ~/Developer/tempstock/data/fetch owns it).

Branch `deploy-ready` off `ui` 04e10f6, worktree `.worktrees/deploy-ready`. POC rules: simplest
change that works; must-fix only for data loss, wrong destroy, quota.

## Changes

1. **Prod train grant.** The prod runner principal lacks `CREATE_MODEL_VERSION` (and whatever
   else registering `signals.stock_signal` needs) on the model / schema. Add it to setup grants for
   every target; test the grant list.
2. **Schedules stay live across deploys.** `databricks.yml` dev and scratch set
   `presets.trigger_pause_status: PAUSED`, so every deploy re-pauses score/ingest/ui-snapshot.
   Bootstrap's last phase must leave them UNPAUSED and a later `bundle deploy` must not re-pause
   them on dev. Keep scratch paused. Prod: unpaused only by bootstrap's last phase (going live is
   the owner's act, and they have said "start it" for dev; for prod the phase must require an
   explicit `--live` flag). Pick the simplest mechanism (a bundle var for the pause status that
   bootstrap sets, or drop the preset for dev) and state it in the design note.
3. **Catch-up failure semantics.** Each catch-up run on the fresh set logged
   `planned 1, landed 0, failed 1` ("yahoo SPY: 1 sessions missing or null, first 2026-11-18";
   src/weather_signal/ingest/validate.py:206) yet the job ended SUCCESS. Find why. Likely the
   current, not-yet-settled session. Fix so a settling session is skipped (not a failure) and a
   real failed chunk exits non-zero and fails the job. Tests for both.
4. **Agent in the provisioning path.** The agentic layer (src/weather_signal/agent, launchd on this
   Mac) is not installed and the agent principal has no OAuth secret. Add a bootstrap phase,
   after refresh, that: creates an OAuth secret for the `weather-signal-agent` service principal
   if the profile it uses has none; writes it straight into the CLI profile / keychain the agent's
   `launchd.environment` reads (procedure-secrets: never in argv, logs, stdout or the evidence);
   and runs `python -m weather_signal.agent install --yes` for the target's profile. Idempotent on
   rerun. Unit tests with the fake runner; no real secret in any test. If the platform makes a
   secret write impossible without a human (e.g. a browser OAuth), the phase stops with one
   printed instruction for the owner instead, and the design note says so.
5. **Preflight creates the Connect env** if missing (uv sync of the extra it needs) rather than only
   checking for it, or prints the one command; pick one and note it.
6. **One-shot provisioning doc.** README section: from a fresh clone and a new workspace, the
   exact commands (profile login, `weather-signal bootstrap --target <t> ...`) and what each
   input is. Bootstrap should discover warehouse id / catalog where it can, so the operator passes
   only the profile and target.

## Out of scope

Data fetch, the Genie duplicate-on-lag should-fix, UI changes.

## Proof

Tests failing on base for 1-5; suite and gates green
(`uv run --project ~/Developer/crews/developercrew developer gates all --profile python --dir <wt> --base ui`).
No live Databricks writes from the Engineer: the Lead's devops run proves it live (teardown of dev_,
one clean bootstrap from empty, browser check of the App).
