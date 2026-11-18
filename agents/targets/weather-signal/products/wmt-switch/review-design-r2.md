---
slug: wmt-switch
task: design_review
round: 2
reviewer: developer-reviewer
plan: products/wmt-switch/plan.md (round 2)
read against: ui 9f88ad9 (scratch worktree .worktrees/review-wmt-r2, removed); workspace files at 6861012; bootstrap plan r5
scope: plan r2 as written, then the owner ruling that arrived mid-review ("kill all the old tables. basically, empty the workspace and recreate it cleanly"; fresh set is dev_raw, dev_daily, dev_signals, dev_app, ops; B8 settled by the Lead). Not decided here: nothing; both owner questions are now answered.
---

# wmt-switch design review, round 2

Measured means run here (grep counts, `ps`); read means from the source, not run. No deploy, no `bundle` command, no Databricks call, no Open-Meteo, Yahoo or Alpha Vantage call was made; PID 55737 was read with `ps -p` only.

Verdict: four must-fix, all on the destroy the ruling adds. Under the plan as written (coexistence), lane 1 is safe to fetch with and B3, B4, B6 hold; the ruling makes B3 and B6 unnecessary and makes the plan's "old tables stay" statements false. Round 1 is closed: M1 and S1 to S7 are each taken, answered with a reason that holds, or moot (table below).

## Must-fix

### M1. Nothing in the plan or the tools proves the archive complete before an irreversible drop

The destroy deletes the only copy of 1961-2026 ERA5 (about five quota days to refetch) and three Yahoo histories. What exists today to prove the archive:

- `agents/tools/archive-bronze.py:137-142@6861012` compares local path to length against the volume at the moment the tool ran. It does not compare bytes. `body_sha256` (`:124`) is checked only against the file's own `body_text`, so a file corrupted in the copy and re-hashed is not detected, and the manifest sha256 is computed over the local copy.
- Nothing re-lists the volume afterwards. A chunk landed after the archive ran (the chain's last pass, a lane 1 pass, an `ingest` run) is in the volume and not in the archive; the drop deletes it.
- `archive verify` and the `read_files ... sha2(content, 256)` comparison exist only in bootstrap's design (`bootstrap/plan.md` "Seeding from an archive"), not in code. The tool's swap is `rmtree` then `rename` (`:160,164`), so an interrupted run leaves `data/` without `raw/` and Workato reading nothing.
- The archive is one copy on one disk.

Fix: the retire step refuses unless all of these hold, checked in this order immediately before the first drop, each Unknown meaning refuse: (a) no process holds the Open-Meteo sender lock, no `backfill`/`history`/`archive-bronze` process runs, and PID 55737 is gone; (b) every manifest file exists locally with the manifest's bytes and sha256 (`archive verify`); (c) the volume's file list and `sha2(content,256)` per file, read at that moment, is a subset of the manifest's, with equal sha; (d) the 67 ERA5 slots of `backfill --plan` and the three history landings are in the manifest (`backfill --check`, `history --check` against the archive's paths); (e) a second copy of `raw/` and `manifest.json` exists on a different path, verified. Until `archive verify` is built, (b) and (c) are a script the plan names, not an assumption.

### M2. `dev_ops` exists in both the old and the new set, and the destroy can drop the fresh set

The old set is `dev_bronze`, `dev_silver`, `dev_gold`, `dev_ops` (`resources/catalog.yml`, `databricks.yml:47`). The ruled fresh set reuses `dev_` and keeps `ops` (B2). bootstrap's `--destroy` deletes by exact name from a residue listing (`bootstrap/plan.md:918-925`) and today refuses `dev` and `dev_` (`:911-913`). Generated from `Names`, a dev destroy after any new-set creation drops `dev_ops` with the guard state, `fill_alerts` and `pipeline_events` of the fresh set; a rerun of a half-done run does the same.

Also, the schema-name test the plan adds (`test_schema_names.py`, B2) bans the words bronze, silver and gold in tracked files, so a retire list written as code cannot contain the old names.

Fix: the retire step is its own one-time command, not `--destroy`. It runs from the old tip checkout (the code that wrote the state, `.worktrees/ui` at the deployed commit, with its own `bundle destroy -t dev`, and `bundle destroy` in `app/` for the App), so the bundle drops only what its state owns. A fixed list of the four old names plus the residue `DROP SCHEMA ... CASCADE` runs only when `dev_raw`, `dev_daily`, `dev_signals` and `dev_app` are all absent; one present is exit 1. The list lives in the Lead's retire script under `agents/tools/`, outside the tracked-source test, and the plan says so. `--destroy` keeps refusing `dev`, `dev_`, `accept` and `prod`; the scratch scope rule (`fullmatch tN_`) is the thing that stops a destroy from reaching outside weather-signal and should not be widened.

### M3. The Alpha Vantage ledger is lost, so the 25-calls-a-day guard restarts at zero

The ledger is in `dev_bronze/ledger` (`resources/catalog.yml:35-41`), read through `av_ledger` (`ingest/av_ledger.py:133-155`) and is the only record of today's calls and the slot rotation. The plan keeps it "stays" (r2 table, `plan.md:303`) and B6 relies on listing `*weather-signal-ingest` job runs. After the retire step the jobs and their run history are gone, so B6's listing cannot answer, and a fresh ledger says zero calls on a key that may have spent some today.

Fix: before the drop, copy the `ledger` volume next to the archive (`data/` is weather-signal's; a subfolder the tool does not own, such as `.retired/dev-ledger/`, is outside the tool's OWNED names and survives its swap). The first fresh `ingest` waits for the next UTC midnight when that copy shows any call dated today. Keep the 24 a day ceiling in the fresh ledger either way.

### M4. The read-only principal's grants are not remade, so the dbsql MCP beat breaks silently

The reader's `SELECT` on `v_ui_*` was granted by hand under the owner's 2026-11-17 ruling and bootstrap leaves such grants "extra and left alone" (`bootstrap/plan.md`, "Inclusion, not equality"). They are not in `setup.grants`. Dropping the schemas drops them, and the fresh set's setup does not recreate them. The same holds for any hand grant on the old objects (the runner's `EXECUTE` is in the bundle and returns; the App principal is new and gets its grants by reference).

Fix: `setup` makes the reader's `SELECT` on `app.v_ui_*` (the principal by `lookup:` or by a name the preflight reads), and a test proves a second `CREATE OR REPLACE` keeps it. Or the retire script prints the old grant list into the evidence folder and the plan names the hand step. Either way the plan names it; the loss is unmentioned today.

## Should-fix

### S1. What the drop also loses, to name and decide

Not reproducible from raw, and gone with the schemas: `signal` live rows, `recommendations`, `agent_runs`, the CDW backtest `h0:threshold_wf:1`, the 2014 test rows, the guard incidents, `fill_alerts`, `pipeline_events`, every `cdw_signal` version and the experiment `/Shared/weather-signal-dev train`. Export `signal`, `agent_runs`, `recommendations` and the backtest summary to the evidence folder first (read-only, cheap). The scope `weather-signal-dev` is bundle-owned (`catalog.yml:60-62`) and its key is reproducible from `~/.config/alphavantage/API_KEY`, but its other keys are unknown: list them (`secrets list-secrets`, names only) before the drop, since unknown contents authorize the delete otherwise. Local state is not touched by a bundle destroy and should stay so: the Open-Meteo ledger (`~/.local/state/weather-signal/om-ledger.jsonl`), and `history.json`, whose `dev_` target entries share the new set's key `n.raw` (`history.py:54-58`) and make a first fresh history pass read old landing paths (`still_landed` refetches on a missing file; set `--state` to a new file or rely on `--check` under the seed).

The App is deleted with its principal; the name `dev-weather-signal-ui` is reused. Whether Free Edition frees the name at once, and whether the URL is unchanged, is unmeasured. The owner's consent step repeats.

### S2. Lane 1 alone is safe to fetch with; four gaps before it merges

Read from `ui` 9f88ad9; lane 1 changes only ingest and seed code and sends only through `backfill --send` and `history`, both explicit.

- `history` does not take the Open-Meteo sender lock. `history.run_command` locks `<state path>.lock` (`ingest/history.py:189`), `backfill` locks the ledger file (`ingest/backfill.py:270`). The plan's "a second sender exits Busy" (`plan.md:119-120`, and the Failure semantics row for `sender_lock`) holds for `backfill` only. Step 4 is safe because of its place after the chain, not because of a lock. State that, and that two `history` runs with two state files do not exclude each other.
- The per-ticker start is named only for `attempt_for`'s fetch argument. `slot`, `slot_time`, `src.params` and `landing_key` all use `HISTORY_START` (`history.py:156-157,169,173`); a SPY request from 1993-01-29 under a slot reading `1991-01-01..` mislabels the envelope and a seed `--check` that recomputes the path must compute the same. Say the slot uses the ticker's start.
- Existing tests that assert the old start are not in lane 1's list: `tests/unit/test_backfill_send.py:279-283` (`HISTORY_START == date(2013, 6, 27)`) and `tests/unit/test_history_command.py:38`. Lane 1 does not merge green without them.
- XLP's first Yahoo bar of 1998-12-22 and the 40% gate on SPY and XLP are unmeasured (only WMT was probed, r1 S3). `validate.history` after the change stops on an invalid body (`history.py:94-100` retries daily at 04:20 with no cap), which the plan handles by hand; keep it that way and say the first landing is the measurement. Reading `ps`: PID 55737 is alive (17 minutes elapsed when read), so step 1 is a real precondition.

### S3. B3, B6 and Q1 are no longer needed; the lane list changes

See "Plan changes this ruling needs". Lanes 1 and 2 do not change; lane 3 loses machinery and gains the retire step.

### S4. Branch topology under the lanes

Lanes 1 and 2 are off and merge into `ui`; lane 3 is cut from `main` after `main` fast-forwards to `ui` (`bootstrap/plan.md` "Branches", steps 1 to 3), and step 4 later deletes `ui` and its worktree. The plan says the rename commit comes "after lane 2 merges" and is "rebased once" without naming onto what. If `main` has moved already, lane 1 and 2 merge into `main`, not `ui`; say which, and that bootstrap rebases onto it. The old tip commit that wrote the dev state must stay reachable for the retire step (tag it before `git branch -d ui`).

### S5. B8 as the Lead settled it

"Seed `t1_` with everything but the newest chunk per source" leaves the Yahoo and Alpha Vantage envelopes unsaid: they are not chunks. State whether `t1_` fetches the three Yahoo histories (three calls; Yahoo returned 429 on 7 of 7 earlier, decisions 2026-11-17) or seeds them. Not an owner question.

### S6. Report items carried from r1, still right

S4 (anomaly per era) and S5 (forecast-only fit, reported) are taken as measurements and stay in the re-run report. The r1 numbers in the plan now match the source (below).

## Round 1, closed or declined

| r1 item | r2 | Holds? |
|---|---|---|
| M1 destination and order | dev's volume, 36 chunks and 3 histories, archive, then seed | Yes; the chunk arithmetic reproduces (segment 2 ends 2007-12-27: 17 x 365 from 1991-01-01); depends on M1 above for the proof |
| S1 clean re-land | "What a fresh start loses", B4, neutral names | Yes, and widened by S1 above |
| S2 history key | dropped; new `--state` file | Yes (the `exit_code`/`_in` sites need no change) |
| S3 SPY/XLP unmeasured | first landing is the measurement; 40% gate | Held, with the XLP date unmeasured (S2 above) |
| S4, S5 | taken as reports | Yes |
| S6 tails starve | declined: nothing reads Previous Runs in the window | Holds; the old set is now destroyed, so moot |
| S7 counts | corrected | Measured here at 9f88ad9: 63 lines in 24 files outside tests, 106 in 32 in tests, 348 lines in 52 files for bronze/silver/gold (137 in tests); matches the plan |

## Checked and held

- B4: the ticker is in the request, `YAHOO.format(ticker=...)` at `ingest/sources.py:16,130` and `symbol` at `:102`, so the classification reads the envelope, not the hashed key; an unreadable envelope is exit 1 with nothing uploaded. Excluding CDW and XLK at seed is the smaller change and the stronger invariant than a filter in `prices_daily`. Old SPY 2013 and new SPY 1993 Yahoo envelopes both enter; `_per_source` keeps the first-seen close per bar and Yahoo's `known_at` is `close_utc + 24 h` (`transform.py:290-296`), so the overlap is harmless.
- B5: the tool's manifest has no `schema_version` or `last_forecast_at` (`archive-bronze.py:148-150`); reading the newest `fetched_at` from the files is correct.
- The lane split's first claim: lane 1 sends only what its command line names, and nothing in lane 1 names a ticker beyond `--tickers`.
- The running chain executes from `weather-signal-foundation` (`agents/tools/backfill-then-archive.sh`, `cd $W/weather-signal-foundation`), so merging lane 1 into `ui` does not change its plan.
- Old dev's normals use years 1991 to 2020 only (`index.py:8`), so 1961-1990 files in the volume would add `temp_index_daily` rows if a pipeline update ran, and change no normal.

## Plan changes this ruling needs

1. Replace "the old dev tables stay until the owner retires them" everywhere (`plan.md:58-63,235,299-303,381`, the table "What a fresh start loses" column "In the old dev set") with the retire step, ordered after the archive is verified (M1) and before bootstrap's first dev run.
2. Fresh prefix is `dev_`. Delete Q1 (`plan.md:457-468`), the `dev2_` text, the "Keep the `dev_` prefix" alternative (`:369-372`), and the new-prefix lines of B3.
3. Delete B3's new `root_path`, the `weather-signal-<new prefix>` scope, the `app_prefix` split and the `test_scope.py` case. The old state is emptied by `bundle destroy` from the old tip, then the same root and names are created; `-t dev` from new code never sees old state, because there is none. The `Scope` keeps `app_prefix` as the prefix with `_` as `-`.
4. Drop bootstrap's adopt-by-bind for the dev App (`bootstrap/plan.md:201-256`, `test_adopt.py`, `test_adopt_live.py`, O11): the App is deleted with the old bundle and created by phase 4 as on every other scope. Keep the refusal while `.bundle/weather-signal-ui-app/<target>` exists.
5. Delete B6 and its preflight listing and tests; replace with M3 (ledger copy, wait to midnight when today has calls).
6. Add the retire step (M1, M2, M4, S1) as a named lane 3 deliverable with its own tests: refuses on each failed gate, refuses when any of the four new schemas exists, scoped to the four old names and the exact residue, never `workspace.default`, the runner, agent or reader principals, the warehouse, the Mac's ledger or `history.json`.
7. B8: record the Lead's rule and the Yahoo question (S5).
8. Failure semantics: add rows for the retire gates, each Unknown refusing; "No unknown authorizes a drop".
9. Branches: keep the old tip commit reachable (tag) until the retire step has run, then it may go.

Footer: written by developer-reviewer, round 2, read at ui 9f88ad9 and workspace 6861012; scratch worktree `.worktrees/review-wmt-r2` removed. Not reproduced by a separate skeptic yet; a must-fix binds only after one does.
