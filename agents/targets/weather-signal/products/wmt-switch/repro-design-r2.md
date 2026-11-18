---
slug: wmt-switch
task: reproduce_must_fix
round: 2
reviewer: developer-reviewer (separate skeptic; did not write review-design-r2.md)
read against: archive-bronze.py at 8f62171 (HEAD 6861012 workspace), weather-signal `ui` 9f88ad9 in a detached scratch worktree (removed), plan.md r2
---

# Reproduction of review-design-r2 must-fix M1 to M4

Measured: Databricks profile weather-signal, read-only calls (`schemas list`, `tables list`, `grants get`, `service-principals list`, `fs ls`); `ps`. Read: source, not run. No deploy, drop, write or external-API call; PID 55737 read with `ps` only.

Summary: M1 REPRODUCED, M2 REPRODUCED (collision measured; the destroy path is unbuilt), M3 REPRODUCED for the loss, harm not present today, M4 NOT reproduced.

## M1 REPRODUCED (read)

`agents/tools/archive-bronze.py@8f62171`:
- `:108-112` takes `remote` as `{path: length}`; `:137-142` compares `local != remote` on that dict. Length only, no remote hash; the manifest sha256 (`:130`) is of the local copy.
- `:123` checks `body_sha256` against the file's own `body_text`, which a re-hashed corrupt copy passes.
- No re-list after the run. `grep -n "verify" archive-bronze.py` returns nothing; `archive verify` and `sha2(content` exist only in `bootstrap/plan.md:267,525,532`.
- `:98` `rmtree` of the stage, then `:160` `rmtree(target)` before `:164` `rename`: an interruption between them leaves no `raw/`.
- Measured: `~/Developer/tempstock/data` is empty (no archive yet); PID 55737 (`backfill-then-archive.sh`) is alive, in `backfill --send` pass 1, and archives only at the end of the script. A chunk landing after that archive is not in it.
Not run: a corruption or late-chunk injection (would need a write).

## M2 REPRODUCED as a collision; the "destroy drops the fresh set" half rests on code not yet written

- Measured: `workspace.dev_ops` exists with 5 tables (`fill_alerts`, `guard_acts`, `guard_incidents`, `guard_state`, `pipeline_events`). Schemas present: `dev_bronze`, `dev_gold`, `dev_ops`, `dev_silver`, `default`.
- Read: `wmt-switch/plan.md:212` gives `<prefix>ops`; with prefix `dev_` the fresh set's schema is the same `dev_ops`. The old tables are in it, so "recreate cleanly" cannot hold for `ops` by name alone.
- Read: `bootstrap/plan.md:911-913` has `--destroy` refuse `dev_`, so as written it cannot drop `dev_ops` at all; the review's scenario needs a destroy widened to `dev_`, which the owner ruling implies but no text yet specifies. Finding stands as a design gap, not a present defect.
- Extra, read: `ui` 9f88ad9 `databricks.yml:74-84` sets `lifecycle: {prevent_destroy: true}` on all four schemas and volumes `raw`, `ledger`, `seed`, `ui`. The review's fix (`bundle destroy -t dev` from the old tip) meets that setting; not run, so whether it refuses is unmeasured.

## M3 REPRODUCED for the loss; harm not present now

- Measured: `dbfs:/Volumes/workspace/dev_bronze/ledger/` holds `alphavantage/2026-11-17/{21.json,21.result.json}` and `yahoo`, `_it`. It is a volume in `dev_bronze`, so the schema drop removes it, and `archive-bronze.py:104` copies only `.../raw/`.
- Measured: no `alphavantage/2026-11-18` directory exists (UTC date 2026-11-18), so today's count is 0 and a fresh ledger would not undercount at this moment. The 25-a-day harm needs a call to land before the drop; none has.
- Note: `raw/alphavantage/` envelopes carry `fetched_at`, so call dates are partly recoverable from the archive; the ledger is not the only record of them (slot rotation state is).

## M4 NOT reproduced (measured)

- `service-principals list` returns three: `weather-signal-runner`, `weather-signal-agent`, `dev-weather-signal-ui`. No reader principal exists.
- `grants get table` on all seven `dev_gold.v_ui_*` views shows one grantee each, `3d1e2e09` (the App principal, `app-3zry5h`), SELECT. No hand-made reader grant exists to lose.
- `decisions.md` records the plan to create `weather-signal-reader` (2026-11-17) and, on 2026-11-18, that the reader principal stays owner-gated; the measurement shows it was not created.
Conditional risk if the reader is made before the destroy remains true as design advice; it is not a present defect.
