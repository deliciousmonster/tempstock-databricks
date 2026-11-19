---
slug: bootstrap
task: break_change, round 2 (last gate before --target dev)
read against: 865bf25 (branch bootstrap) on ui c144da9
reviewer: developer-reviewer; scratch worktree detached at 865bf25, removed
---

# break_change r2, bootstrap

Bar: the owner's POC bar. Citations are `path:line@865bf25`. No deploy, no vendor call, no write to the data folder.

## Must-fix

None reproduced.

## Round 1

- M1 fixed. `src/weather_signal/bootstrap/cli.py` `NOT_FOUND` now includes "doesn't exist".
- M2 fixed. The seed phase prints "uploaded N of ...; <skipped_line>; the ledger volume starts empty", and preflight stops with exit 2 without `--seed-from`.

## Checks against the bar

- Writes outside the prefix: none found. Bundle names are prefixed on a `t9_` validate and plan (40 creates, measured); the `setup` grants name only prefixed schemas, tables and functions plus `USE CATALOG`; the bundle-plan guard denies any delete other than `jobs`.
- Seed against the real `~/Developer/tempstock/data` (read-only, archive growing): files are created by atomic temp-and-link, dot-named temp files are skipped, files absent from the manifest are hashed, upload is create-if-absent. A file landing mid-read is either seen whole or not at all (measured by reading the live folder twice).
- Catch-up quota: against the real archive the newest ERA5 end is 2026-11-10 and Previous Runs 2026-11-16, so the plan is 2 chunks, cost 100 units (measured with `catchup.weather_gap`). It does not touch 1961-2013. Expected on 12-15: 3 chunks, 150 units. Only if the seed lacks recent ERA5 does the plan grow (168 chunks, 28,827 units for a seed holding 1961-66 only; the 2000-unit budget defers the rest to later 03:05 runs). That case is not the real seed.
- Look-ahead: the split is at the middle session with both a close and an index row, fits use only labels known at the split, and the normals fallback uses the training half only. Normals computed on the training half are in-sample for that half (S3).
- Real-workspace phases: each SDK and CLI call read; none found that cannot work. The Files API paths, `bundle run ingest --params catch_up=true`, and the UC model alias lookup match what the CLI and SDK accept.
- 900 s catch-up timeout: the real catch-up is 2 small chunks. From the local ledger, ERA5 chunks took about 95 s each including pacing and Previous Runs about 4.5 s each (35 samples, 2.3 to 13.2 s), so a full 2000-unit budget fits. Measured on this Mac's IP; Databricks' IP was not measured.

## Should-fix

- S1. `weather_hour` runs before `catchup.run` in `src/weather_signal/ingest/job.py` `main()`, so the hourly Previous Runs slot lands before the catch-up reads the newest record; the catch-up's previous-runs gap shrinks or is skipped for the day. Expected, not reproduced end to end (no run). Swap the order or let the catch-up see the hour slot.
- S2. The catch-up fetches a full Yahoo history per stale ticker (`catchup.py` `_prices()`). The local fetch also lands Yahoo history; the quota differs but the work duplicates. Fine for a first run, wasteful on a rerun.
- S3. Normals on the training half include the days the model trains on, so training-half fits see in-sample normals. Not look-ahead against the evaluation half.
- S4. The Spark `_half_normals` treats a year as complete when it has any row, so a year with a few days passes the 1961-1990 completeness test. Stated by the owner's ruling as "if complete"; the test is weaker than the words.
- S5. `fetch/README.md` says Alpha Vantage comes from the Databricks ingest job; the catch-up run also takes the Alpha Vantage slot unless `--skip-alphavantage`. One slot, spaced by the ledger, so no quota harm.

## Not measured

- Any call against a real workspace (no deploy).
- The catch-up and the 900 s timeout on Databricks' IP.
- A full end-to-end bootstrap, train and score on the real seed.
- The previous-runs ordering in S1 by a fake run.
