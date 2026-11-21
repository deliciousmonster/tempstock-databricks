# Deploy to dev

Validates and deploys the bundle to the `dev` target. Never `prod`: going live there is the user's
act, and this skill stops if asked for it.

**Tools:** `Bash`, `Read`

1. Ask the user for the `databricks` profile to use. Confirm it signs in with
   `databricks current-user me --profile <profile>`; on a failure, stop and say
   `databricks auth login --host https://<workspace-host> --profile <profile>` fixes it.
2. Find the warehouse id: `databricks warehouses list --profile <profile>`. With more than one,
   ask which.
3. Check the workspace without writing to it:
   `uv run weather-signal bootstrap --profile <profile> --target dev --only preflight`.
4. Validate: `databricks bundle validate -t dev --profile <profile> --var warehouse_id=<id>`.
5. Show the user what validate printed, and deploy only on the user's yes:
   `databricks bundle deploy -t dev --profile <profile> --var warehouse_id=<id>`.
   A hand deploy keeps `dev`'s schedules unpaused.
6. A first deploy to a fresh workspace needs the whole bootstrap instead, which seeds the raw
   volume from an archive kept outside this repository; the steps are in `README.md` under
   Provisioning from a fresh clone. Hand that back to the user rather than running it.
7. Report what each step printed, the deployed bundle's target and the warehouse id.
