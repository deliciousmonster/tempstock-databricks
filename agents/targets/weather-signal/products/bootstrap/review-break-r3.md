---
slug: bootstrap
task: break_change, round 3 (bootstrap-r4)
read against: d8bf496 (branch bootstrap-r4) on ui 865bf25
reviewer: developer-reviewer; scratch worktree detached at d8bf496, removed
---

# break_change r3, bootstrap-r4

Bar: POC. Citations are `path:line@d8bf496`. Read-only CLI only; no deploy, no write, no vendor call.

## Must-fix

None reproduced.

## Should-fix

- S1. No test defends the exact-title lookup. Replacing `==` with `title(ctx) in str(s.get("title"))`, or with `startswith(prefix)`, at `src/weather_signal/bootstrap/genie.py:46@d8bf496` leaves `pytest tests/unit/bootstrap` at 114 passed (measured). The code is exact; the guard is unproven. `tests/unit/bootstrap/test_genie.py` needs a space titled `dev_weather-signal-old` and `weather-signal` beside the real one, asserting no create and, for scratch, a trash of the exact title only.
- S2. After `trash-space`, `destroy.residue` lists spaces again (`destroy.py:43@d8bf496`). Whether `list-spaces` still returns a trashed space was not measured; if it does, `--destroy` reports residue after a good trash. Expected, not measured (no write allowed).

## Answers

- Rerun over today's partial dev state plans no delete. Measured, read-only: `.worktrees/reprovision/.databricks/bundle/dev/resources.json` holds 38 state keys, none under `genie_spaces`; the log `reprovision/deploy-by-hand.log` shows the space create failed with 403 before it existed. The branch's bundle declares no `genie_spaces`, so nothing in state is absent from it. `grep -rn genie resources databricks.yml` finds no dangling reference. The Lead's own plan run is the authority; none was made here.
- Genie phase idempotence. `found` pages `list-spaces` and matches `title == "<prefix>weather-signal"` exactly (`genie.py:45-46`); done means at least one match, so no second create; a failed list raises Unknown and stops before any write (`test_a_list_that_does_not_answer_stops_before_any_create`). Prefix is always `dev_` or `tN_`, so a non-prefixed space is never matched. A hand-made space titled exactly `dev_weather-signal` would count as done and be left unchecked against space.json; a POC-level edge. Not measured live.
- `--destroy`. `refuse_unless_scratch` still gates it to `tN_` scratch (`destroy.py:12`); trash runs only for exact-title ids (`destroy.py:53-55`); `t9_` does not match `t99_`. Read from source and the unit test, not run live.
- Create shape. `databricks genie create-space --help` (CLI v1.26.0) takes `--json` with `warehouse_id`, `serialized_space`, `title`, `description`; with `--json` no positional args are allowed. Run against a nonexistent profile, the body parsed and the call stopped at profile resolution, so nothing was sent. `genie.py:50-55` builds exactly that body. The `serialized_space` content against the live API is unverified (no create allowed); `serialized()` yields `catalog.prefix_app.v_ui_*`, test-checked.
- Secrets. The only key-bearing call is `secrets put-secret` with the value on stdin; its failure text still omits `tail()` (`phases.py:113`). Every other `tail()` caller (`cli.py:67`, `context.py:55,63`, `phases.py:81,95,174`, `destroy.py:51,56`, `genie.py:62`, `preflight.py:42,112`) runs commands whose argv and output carry no key. The temp file for `--json` holds the space body, no secret.
- Run: `pytest tests/unit/bootstrap tests/unit/ui/test_genie_space.py tests/unit/test_bundle_schema.py` gave 133 passed at d8bf496.
