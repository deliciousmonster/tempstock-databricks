---
slug: wmt-switch
target: weather-signal
task: design
track: products
round: 4
written: 2026-11-18
previous: scratch/plan-r3.md
status: design, no code
repository: ~/Developer/tempstock/databricks (after the fold; code at the root beside agents/)
base:
  tag: dev-retire-base
  commit: 9f88ad902075dc2f98c2570e7431fd069fa752a0
  tree: 571b2c7b8a578ad34f0bd4fb301a21547a36ee82
  app_state_commit: c06d5e9319f499f16aa24c0eb868bfe20e4a8937
  app_state_tree: afe9c503b13e51042299a8055f15f31e7a288d6b
inputs:
  - review-design-r3.md (M1 to M4, S1 to S8)
  - repro-design-r3.md (binding: M1 to M4 reproduced, 4 of 4)
  - state/decisions.md, "kill all the old tables" and the single-repo ruling ("Code at the root")
  - scratch/plan-r3.md for every section this round does not restate
  - agents/tools/archive-bronze.py, read only; weather-signal `ui` 9f88ad9 `ingest/lock.py`, `ingest/backfill.py`, `resources/ui.yml`, read only
context_brief: none. No upstream API is new. Citations are `path:line` at 9f88ad9 unless marked.
lanes:
  - {lane: wmt-fetch, slug: wmt-switch, branch: wmt-fetch, carries: "unchanged from r2; being built"}
  - {lane: wmt-switch, slug: wmt-switch, branch: wmt-switch after wmt-fetch merges, carries: "the WMT domain change and the neutral names"}
  - {lane: bootstrap, slug: bootstrap, branch: bootstrap, carries: "as r3, with the preflight rule and test_schema_names scope changed below"}
  - {lane: retire, slug: wmt-switch, branch: retire (agents/tools in the folded repo), carries: "retire-old-dev.py, the archive swap, their tests"}
layers:
  - {name: unit, path: "tests/unit/test_*.py"}
  - {name: spark, path: "tests/spark/test_*.py"}
  - {name: contract, path: "tests/contract/test_*.py"}
  - {name: ui, path: "tests/ui/test_*.py, tests/app/test_*.py"}
  - {name: integration, path: "tests/integration/**/test_*.py (dev workspace, Mac)"}
  - {name: tool, path: "agents/tools/tests/test_*.py (Mac, outside the code's testpaths)"}
tests:
  - {name: tests/unit/test_backfill_plan.py, ci: [linux], lane: wmt-fetch}
  - {name: tests/unit/test_validate_before_land.py, ci: [linux], lane: wmt-fetch}
  - {name: tests/unit/test_sessions.py, ci: [linux], lane: wmt-fetch}
  - {name: tests/unit/test_universe.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_retired_tickers.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_index.py, ci: [linux], lane: wmt-switch}
  - {name: tests/spark/test_silver_transforms.py, ci: [linux], lane: wmt-switch}
  - {name: tests/contract/test_price_payloads.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_av_ledger.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_features_parity.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_signal_model.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_signal_backtest.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_champion.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_bundle_schema.py, ci: [linux], lane: wmt-switch and bootstrap}
  - {name: tests/spark/test_ui_views.py, ci: [linux], lane: wmt-switch}
  - {name: tests/spark/test_backtest_view.py, ci: [linux], lane: wmt-switch}
  - {name: tests/contract/test_snapshot_contract.py, ci: [linux], lane: wmt-switch}
  - {name: tests/ui/test_history_backtest.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/test_metro_analysis.py, ci: [linux], lane: wmt-switch}
  - {name: tests/unit/bootstrap/test_seed.py, ci: [linux], lane: bootstrap}
  - {name: tests/unit/test_schema_names.py, ci: [linux], lane: bootstrap}
  - {name: tests/unit/bootstrap/test_preflight.py, ci: [linux], lane: bootstrap}
  - {name: tests/unit/test_setup_ddl.py, ci: [linux], lane: bootstrap}
  - {name: tests/integration/test_pipeline_dev.py, ci: [macos-local], lane: bootstrap}
  - {name: tests/integration/test_signal_backtest_table.py, ci: [macos-local], lane: bootstrap}
  - {name: agents/tools/tests/test_retire_gates.py, ci: [macos-local], lane: retire}
  - {name: agents/tools/tests/test_retire_order.py, ci: [macos-local], lane: retire}
  - {name: agents/tools/tests/test_retire_coverage.py, ci: [macos-local], lane: retire}
  - {name: agents/tools/tests/test_retire_inventory.py, ci: [macos-local], lane: retire}
  - {name: agents/tools/tests/test_retire_resume.py, ci: [macos-local], lane: retire}
  - {name: agents/tools/tests/test_archive_swap.py, ci: [macos-local], lane: retire}
---

# wmt-switch, round 4: the retire's gates made to answer what they claim

Round 4 changes the retire step and nothing else of substance. The domain half, lanes 1 and 2, the
fresh set's names and the "What the retire destroys" table stand as `scratch/plan-r3.md` wrote them.
The four reproduced must-fix are each a gate that passed on something other than its claim: G3 on any
pipeline state but one, G7 on a command that never reads the volume, G6 on a listing taken minutes
before the drop, and the residue's `CASCADE` on schemas nobody had listed. Each now refuses unless the
probe returns the positive answer the invariant needs.

Paths are written for the folded repository: `<root>` is `~/Developer/tempstock/databricks`, holding
`databricks.yml`, `src/`, `app/`, `tests/` and `agents/` (decisions, "Code at the root"). Before the
fold, `<root>/src` is `weather-signal/src` and so on; nothing in the retire depends on which side of
the fold it runs, except the base reference below.

## The invariant

**The retire.** No byte that exists only in the old dev set is destroyed. Between the last read of the
raw volume and the first destroy call there is no remote call and no window in which a sender can
start; at that read the volume equals the archive path for path and sha256 for sha256, and every
chunk the fetch owes is in it; every object in the four old schemas is either compared, exported or
named as rebuilt from code; the act reaches only names and ids fixed before it began. Every probe that
does not answer refuses, and so does every answer the gate does not name.

**The domain.** Unchanged from r2 and r3.

Where r3 breaks it (`repro-design-r3.md`, all four measured or read): G3 passes eight pipeline states
and ten update states besides RUNNING (M1); `backfill --plan` prints a day-keyed plan and reads no
volume, and `--check` does not exist (M2); G7, G8 and G9 run between G6's read and the destroy (M3);
`DROP SCHEMA ... CASCADE` reaches 12 `dev_silver` objects, 9 views, 9 functions, 3 materialized views,
a volume and a model in `dev_gold`, and three volumes in `dev_bronze` that no gate lists (M4).

## The base, in a form that survives the fold

The retire destroys what dev's bundle state records, from the code that state was deployed from.
Three identities name it, each checked by the tool, and the third binds.

1. **Commit** `9f88ad902075dc2f98c2570e7431fd069fa752a0`, by full id. The fold keeps every code
   commit unchanged: it fetches the old branches and makes each folded branch a merge whose second
   parent is the old tip (`agents/tools/fold-repo.sh:92` and `:104-111`, read from the untracked draft
   on 2026-11-18, not run), so 9f88ad9 stays reachable from folded `main` with the same id. The
   tag does not survive: the fetch passes `--no-tags` (`:92`). So the Lead makes the annotated tag
   `dev-retire-base` in the folded repository, after the fold, on the full id above; a tag made
   before the fold is lost unless the script is changed to carry it. Either way the tool resolves
   the tag and requires it to equal the full id.
2. **Tree** `571b2c7b8a578ad34f0bd4fb301a21547a36ee82` (measured, `git rev-parse 9f88ad9^{tree}`).
   If a later fold draft rewrites history instead, the commit id changes and the tree, with code at
   the root, does not; the tool requires `git rev-parse dev-retire-base^{tree}` to equal it, so the
   check holds under either import. The App bundle's state records `c06d5e9`, tree
   `afe9c503b13e...`, an ancestor of the base with `app/databricks.yml` unchanged between them
   (measured in r3, `git diff --stat`, empty).
3. **Deployed equals config.** In a detached worktree at the tag, `databricks bundle plan -t dev -o
   json` lists 34 entries, every one the no-change action, and the same in `app/` for its entries
   (main measured in review r3: `0 to add, 0 to change, 0 to delete, 34 unchanged`; `app/` not yet
   measured). This is G1's binding half: it holds whatever the fold does to commit ids, and it fails
   the moment anything deploys over dev.

The state files also record the commit as a string (`9f88ad902075...` for main, `c06d5e9...` for the
App); G1 compares those literals, which are data in the workspace and not git objects, so the fold
cannot move them.

r3's Order step 2 ("the Lead tags `dev-retire-base` at `9f88ad9` now") is replaced by this. The tag
may be deleted once `retired/dev-<date>/result.json` records a clean post-check (r3, S4).

## Order

Steps 1 to 5 stand as r3 wrote them, with two changes. The fold (decisions, single repo) runs after
PID 55737 exits and before lanes 2 and 3 merge; lane branches carry over by the fold's branch import.
And step 6 now reads:

6. In one sitting, the Lead alone: `retire-old-dev.py check`, read its output; `retire-old-dev.py run`;
   then bootstrap's first `--target dev --seed-from ~/Developer/tempstock/data`. **No `-t dev` deploy
   from any checkout runs between `run` and bootstrap** (S8): old code has no guard against recreating
   the old set, and the tool cannot add one to code it does not own. The Lead removes the pre-fold
   worktrees (`ui`, `foundation-r2`, `agent`, `analysis`) before step 6 so no old checkout is at hand.
   The tool no longer runs from `.worktrees/ui/.venv-connect` (S8's second point): it runs in the
   main checkout's Connect venv, `<root>/.venv-connect` (expected name after the fold rebuilds venvs;
   the Lead's brief carries the real path if it differs).

## The retire step

`<root>/agents/tools/retire-old-dev.py`, profile `weather-signal`. Verbs `check` (phases A and B, no
act) and `run` (phases A, B and the act). Exit 0 done, 1 refused or unknown, 2 a gate answered no;
every refusal names the gate and the first offending object. About 450 lines, expected, so it splits:
`retire_gates.py` (each gate a function taking its probe output as an argument), `retire_coverage.py`
(G7), `retire_inventory.py` (G10), and `retire-old-dev.py` (argv, runners, the sequence). Each new
module stays under 400 lines.

**Fixed names and ids**, measured today and written into the tool, never globbed (S3):

| Kind | Name | Id |
|---|---|---|
| schemas | `workspace.dev_bronze`, `dev_silver`, `dev_gold`, `dev_ops` | |
| jobs | `dev_weather-signal-backtest`, `-ui-snapshot`, `-score`, `-ingest` | 396313915233032, 775942202350103, 108295920566839, 516317494327516 |
| pipeline | `dev_weather-signal` | 0e6763d6-adb3-49ec-a92d-0973d5cd50c6 |
| App | `dev-weather-signal-ui` | principal client id 3d1e2e09-7d55-4b77-a326-0c291784c3a0 |
| Genie space, dashboard | `dev_weather-signal` and the dashboard | ids read from the state file by `check`, printed, and copied into the tool by the Lead before `run` |
| model | `workspace.dev_gold.cdw_signal` | |
| scope | `weather-signal-dev` | |
| bundle roots | `.bundle/weather-signal/dev`, `.bundle/weather-signal-ui-app/dev` | |
| old `dev_ops` tables | `fill_alerts`, `guard_acts`, `guard_incidents`, `guard_state`, `pipeline_events` | |

The experiment line is gone: `/Shared/weather-signal-dev train` does not exist (review r3, measured).
Nothing outside this table is passed to a destroy, drop or delete verb.

**The copy folder.** `<root>/retired/dev-<UTC date>/`, ignored by the root `.gitignore` (`/retired/`),
outside `~/Developer/tempstock/data`.

### Phase A: exports and slow checks (any order, minutes)

| Gate | Probe | Passes when |
|---|---|---|
| G2 no lifecycle hold | `bundle validate -t dev -o json` in both bundles at the tag | no resource carries `lifecycle.prevent_destroy` (measured none, review r3) |
| G5 archive self-check | read `data/manifest.json`; walk `data/raw` | as r3 |
| G8 second copy | `ditto` into `retired/dev-<date>/archive/`, G5 on the copy | as r3 |
| G8b off-disk copy | owner decision (below) | as the decision says; absent a decision, skipped and recorded as one disk |
| G9 exports | ledger, tables, grants, secret names, volume contents | as r3, plus: each MANAGED table exported `VERSION AS OF` the Delta version read beside it, which `inventory.json` records; `seed/` and `ui/` volumes copied with `fs cp -r` (seed measured empty, `ui` holds `snapshot.json`) |
| G10a inventory | per schema: `tables list`, `volumes list`, `functions list`, `registered-models list --catalog-name workspace --schema-name <s>`; `DESCRIBE HISTORY <t> LIMIT 1` per MANAGED table | every object falls in exactly one class of the rule below; written to `inventory.json` |

**G10's rule (M4).** Each object found is classified, first match wins, and anything left over refuses
with its name:

- *compared*: the volume `dev_bronze.raw` (G6 compares every file).
- *exported data*: a MANAGED table in G9's list, at the Delta version G9 exported; the volumes
  `ledger`, `seed`, `ui`, whose files G9 copied and counted.
- *exported definition*: a VIEW or a function; G9 writes `SHOW CREATE TABLE` or `DESCRIBE FUNCTION
  EXTENDED` output for each into `ddl/`, so it is kept whatever made it.
- *pipeline-made*: a MATERIALIZED_VIEW or STREAMING_TABLE whose `pipeline_id` is
  `0e6763d6-adb3-49ec-a92d-0973d5cd50c6`; it rebuilds from raw. A table with another or no
  `pipeline_id` is not in this class.
- *dropped by ruling*: the model `cdw_signal` and its versions (r3, "What the retire destroys").

A MANAGED or EXTERNAL table not in G9's list, a volume not named above, a model other than
`cdw_signal`, or an object type the rule does not name refuses. Measured today the four schemas hold
exactly these classes (repro r3, M4), so G10 passes on today's workspace, expected.

### Phase B: the final block, nothing between it and the first destroy (M3)

Phase B runs after phase A, in this order, and its last remote call is G6's read:

1. **Locks taken (S4).** The tool opens each sender's lock file
   (`~/.local/state/weather-signal/om-ledger.jsonl.lock`, `history.json.lock`, and the lane-1 state
   file's `.lock`) in mode `a`, never writing to it, and takes `fcntl.flock(LOCK_EX | LOCK_NB)`, the
   same call `sender_lock` makes (`ingest/lock.py:15-28`). `BlockingIOError` refuses: a sender holds
   it. The locks stay held until the act ends, so a `backfill` or `history` started after this point
   exits Busy before it sends or lands anything. `ps` matching `weather.signal|weather_signal|
   archive-bronze` and PID 55737 stays as a second check; a match refuses.
2. **G3 workspace writers (M1).** `pipelines get 0e6763d6-...`: passes only when `state == "IDLE"`
   and every `latest_updates[].state` is one of `COMPLETED`, `FAILED`, `CANCELED`; any other value, a
   missing field, an empty `latest_updates` or a non-zero exit refuses. For each of the four job ids,
   `jobs list-runs --job-id <id> --active-only -o json`: passes only on exit 0 and an empty run list;
   an error or unparseable output refuses. `jobs get <id>`: each schedule `PAUSED`, or no schedule
   and no trigger (measured: three paused, backtest none).
3. **G1 identity**, with S6. `schemas list workspace`: none of `dev_raw`, `dev_daily`, `dev_signals`,
   `dev_app` exists, all four old schemas exist; `tables list workspace dev_ops` is exactly the five
   old names; the two state commit literals and the tree check above; `bundle plan` in both bundles
   reports every entry as the no-change action.
4. **G4 Alpha Vantage, widened (S5).** `alphavantage/<UTC today>/` absent or empty, as r3; and no
   record under `alphavantage/<today>/` or `<yesterday>/` carries a `sent_at` within 24 hours of now
   (read from the volume, not from the copy, so it is current).
5. **G10b inventory re-list.** The same listings as G10a and the Delta version per MANAGED table;
   passes only when the result equals `inventory.json` field for field. An object added, a version
   moved after its export, or a listing that errs refuses.
6. **G6 read**, the last remote call: one statement over `read_files('/Volumes/workspace/dev_bronze/
   raw/', format=>'binaryFile', recursiveFileLookup=>true)` for path, length and `sha2(content, 256)`,
   joined to the `format=>'json'` read for `body_sha256`, `source`, `slot` and `request`. Then two
   local comparisons over that one result set, no further I/O:
   - **G6 equality**, as r3: path sets equal, per-file sha256 and `body_sha256` equal the manifest.
   - **G7 coverage (M2)**, below.
7. `started.json` is written and fsynced into the copy folder (S2), then the first destroy.

The order is a test, not prose: `test_retire_order.py` records every runner call and asserts that the
call immediately before the first destroy-class call is the G6 read, and that no remote call and no
`sleep` sits between them. Moving any gate after G6, or adding any call there, fails it. The window
that remains is the time of two in-memory comparisons and one file write (expected, milliseconds; not
measured), during which no sender can start (step 1), no job can start unattended (paused), and a
manual run in the workspace is the one writer not excluded. That gap is stated, not closed.

### G7, the absent-chunk probe (M2)

`backfill --plan` prints a plan and reads nothing (`cli.py:58-63`), and `--check` does not exist.
G7 is code in `retire_coverage.py`, a pure function of three arguments: the plan, the manifest, and
G6's volume rows.

- The plan comes from the main checkout's installed package, after lane 1 merges:
  `weather_signal.ingest.backfill.plan(d)` and `backfill.landing("", chunk)`, both pure
  (`plan(today: date)`, measured signature; `landing` builds the path from the request and the
  chunk's start, `backfill.py:120-128`). The tool first asserts it imported lane 1's plan: the first
  `open-meteo-era5` chunk starts 1961-01-01. The base code starts 2013-06-27, so the wrong venv
  refuses rather than passes.
- `d` is the UTC date of the manifest's `generated_at`. The plan is day-keyed: `era5_end = d - 8` and
  Previous Runs ends at `d - 2` (`backfill.py:71-76`), so the last chunk of each source changes its
  span, and with it its landing key, at each rollover (repro r3, measured).
- A chunk of `plan(d)` that is not its source's last is **present** when `landing("", c)` is a path in
  G6's rows and in the manifest. A source's last chunk is present when a file of that source exists
  in both under the chunk's start directory (`<source>/YYYY/MM/DD/00/`), whatever its key.
- Chunks in `plan(today)` but not in `plan(d)` are **expected-late**: printed with their slots,
  never required. They are data after the archive, which the fresh set fetches on its own.
- Yahoo: three rows whose `source` is `yahoo` and `request` ticker is WMT, SPY and XLP, with slots on
  1991-01-01, 1993-01-29 and 1998-12-22.
- Any absent chunk, any missing ticker, a plan that raises, or a row without `request` refuses with
  the first slot named.

This reads the volume (through G6's rows) and the archive (through the manifest), and the pass
condition is a count of absent chunks that the code computes. A `backfill --check` in the product
would serve operators too, but it would join lane 1's scope, which no must-fix needs; declined for
now, named under Alternatives.

### The act

1. Detached worktree at the tag: `<root>/.worktrees/retire`.
2. **Main bundle first, then the App (S2).** In its root, `databricks bundle destroy -t dev
   --auto-approve`; then in its `app/`. r3 put the App first because the main bundle's `gold` grants
   name the App's principal (`resources/ui.yml:86-89`); review r3 reads that as the reason to go the
   other way, and so does this round: the main destroy revokes those grants while the principal still
   exists, and it is the destroy that drops the raw volume, so it is the one that must follow G6.
   Whether either order fails under the direct engine is unmeasured.
3. **Residue by id (S3).** For each row of the fixed table: `get` by id or full name; present is
   deleted by its own verb (`jobs delete <id>`, `pipelines delete <id>`, `apps delete`,
   `genie` and `lakeview` trash by id, `registered-models delete`, `secrets delete-scope`, and
   `DROP SCHEMA ... CASCADE` for a schema). Before a schema drop, G10b's listing is taken again for
   that schema; anything not in `inventory.json` refuses the drop (M4 holds through the residue,
   not only before it). A `get` that errs other than not-found deletes nothing and exits 1.
4. Post-check: none of the table's rows exists; both bundle roots hold no state. `result.json` gets
   the inventory, the G7 report and the post-check; the day's evidence log gets names and counts.

**Resume (S2).** `started.json` records the time and the gates' results. A `run` that finds it skips
G1, G6, G7 and G10 (they read what may be gone), reruns G5 on both local copies, the lock and G3
checks, and then steps 2 to 4; each destroy and delete tolerates "not found". Without the marker a
partial state refuses at G1, as before.

## Archive swap (S1)

r3's claim that an interruption never leaves a name empty was false between the two renames. The
swap now uses an atomic exchange: `renamex_np(new, target, RENAME_SWAP)` from libc through `ctypes`,
which APFS supports (from `rename(2)` on macOS; expected, not measured here; the tool's first act on
a new box is a probe swap of two temp directories, and a failure refuses before any copy). With it
`data/raw` is never absent; after the call the old copy sits at the staged path.

- Stage: `.staging/new/{raw,README.md,manifest.json}` and a journal `.staging/swap.json` listing the
  three steps.
- Swap in order `raw`, `README.md`, then `manifest.json` last. Workato reads `manifest.json` first
  (agreement, decisions), so the manifest is the commit marker: before it swaps, readers see the old
  manifest; a reader that verifies files against it would see new files under an old manifest, so
  the README tells readers to take a file's sha256 from the manifest and treat a mismatch as "archive
  in progress, retry". Not measured on Workato's side; the Lead messages workato-a5 before the change.
- Recovery at start, before the stage is cleared (`archive-bronze.py:98` clears it today): if
  `swap.json` exists, finish the swaps it lists forward from `.staging/new`; if a name is missing
  from `data/` and `.staging/old/<name>` exists, rename it back. Only then is `.staging` removed.
- The first run on an empty `data/` uses plain `os.rename`, there being nothing to exchange.

It lands after PID 55737 exits (r3 Order, step 2).

## Bootstrap, amended further (S6, the fold)

- **Preflight rule, changed (S6).** r3's "refuse when `dev_ops` exists and `dev_raw` does not" could
  lock out a first deploy that stopped half-way, since one `bundle deploy` creates all five schemas
  and the CLI does not state the order (unmeasured). The rule is now: `--target dev` refuses when
  `dev_ops` exists and `.bundle/weather-signal/dev/state` holds no state (an orphan), or when that
  state records commit `9f88ad902075...`. A half-built run whose deploy wrote state passes; one that
  created schemas and wrote no state refuses, and the Lead drops the empty schemas by hand after
  listing them. Neither test names a medallion word.
- **`test_schema_names.py` scope (the fold).** After the fold, `agents/` sits in the same repository
  and is full of the old names, as is `agents/tools/retire-old-dev.py`. The test scans the code's
  paths only (`git ls-files -- databricks.yml src resources app tests pipelines dashboards genie
  notebooks schemas seed`) and keeps its `docs/` history exclusion; a case asserts a file under
  `agents/` naming `dev_bronze` does not fail it, and one under `src/` does.
- **testpaths.** The root `pyproject.toml` keeps `testpaths = ["tests"]`, so the code's CI legs do
  not collect `agents/tools/tests`, which need `ps`, `lsof` fakes and a Mac.
- **B8's Alpha Vantage budget (S5).** Dev's ingest is paused from step 5 to bootstrap, so dev spends
  nothing; `t1_` iterations spend at most one call each from a scratch ledger. The Lead runs at most
  20 `t1_` ingest iterations a UTC day, leaving four of the 24 for dev's first day. The provider's own
  day boundary is unmeasured and stays so: measuring it is a vendor call.

## Should-fix, answered

- **S1. Taken.** The atomic exchange, manifest last, recovery before the stage is cleared. The test
  injects a failure at each step and a kill between steps (a child process killed by signal, so the
  `except` path never runs) and asserts every owned name exists at every point and recovery ends with
  the manifest matching `raw/`.
- **S2. Taken.** `started.json` and resume; main bundle first.
- **S3. Taken.** Ids and full names in a fixed table; Genie space, dashboard and model added to the
  residue and the post-check.
- **S4. Taken.** The tool takes the senders' own `flock` and holds it through the act; `ps` is the
  second check.
- **S5. Taken in part.** The 24-hour `sent_at` refusal and the `t1_` budget. The provider's day is
  declined: a vendor call.
- **S6. Taken.** G1 asserts the five `dev_ops` names; the preflight rule is state-based.
- **S7. Owner decision**, below. Without one, G8b records one disk and the retire proceeds, since the
  ruling and the Lead's order ask for a verified archive, not a second disk.
- **S8. Taken.** The order forbids `-t dev` deploys in the window, the old worktrees go first, and the
  tool no longer reads `.worktrees/ui/.venv-connect`.

## Failure semantics

Rows for lane 1, the Yahoo pass, G2, G5, G8, G9 and seed stand as r3. Changed and new:

| Probe, read or act | Yes | No | Unknown |
|---|---|---|---|
| sender `flock` taken by the tool | held to the end | `BlockingIOError`: refuse | open fails: refuse |
| `ps` match or PID 55737 present | refuse | continue | `ps` errs: refuse |
| G3 pipeline `IDLE`, every update terminal | continue | refuse | missing field, other state, error: refuse |
| G3 jobs: no active run, schedule paused | continue | refuse | listing errs: refuse |
| G1 new schema absent, five old `dev_ops` names, literals, tree, plan no-change | continue | refuse | any listing or plan errs: refuse |
| G4 claim today or `sent_at` in 24 h | refuse until clear | continue | refuse |
| G10a every object classed | continue | exit 2 naming it | listing errs: refuse |
| G10b re-list equals `inventory.json` | continue | exit 2 naming the change | refuse |
| G6 read, then equality | continue | exit 2 (extra: rerun the archive; missing: to the Lead) | refuse |
| G7 no absent chunk, three tickers, lane 1's plan imported | continue | exit 2 naming the slot | plan raises or a row lacks `request`: refuse |
| `started.json` written and fsynced | destroy | refuse, nothing destroyed | refuse |
| `bundle destroy` main, then App | continue | exit 1; rerun resumes from `started.json` | exit 1 |
| residue `get` by id | delete by its verb | nothing | error other than not-found: nothing deleted, exit 1 |
| schema re-list before `DROP ... CASCADE` | drop | refuse that drop, exit 2 | refuse |
| archive swap probe on the box | proceed | refuse before copying | refuse |
| bootstrap `-t dev`: orphan `dev_ops` or base commit in state | refuse, no deploy | continue | refuse |

No unknown authorizes a send, an upload, a deploy, a drop or a deletion.

## Alternatives

r3's stand. New this round:

- **`backfill --check` in the product** for G7. An operator could use it too, but it widens lane 1,
  which is built and not otherwise reopened, and the retire still has to join it to G6's read to keep
  G6 last. Declined; a follow-up if operators want it.
- **G7 against a fresh `plan(today)`.** Fails on the day after the archive for chunks that never
  existed (repro r3). Rejected for `plan(d)` at the manifest's date.
- **Hash the volume twice, before and after phase A.** Narrows nothing, since the gap that matters is
  after the last read. Rejected for the ordering and the held locks.
- **Keep the old raw volume until the new `dev_raw` verifies**, as an off-disk copy. Needs the volume
  unbound from the bundle before destroy, which is unmeasured, and the ruling empties the set.
  Offered to the owner as an S7 option only if he wants it; not designed.
- **App first.** r3's order; reversed (S2).

## What this does not do

- No change to lane 1, PID 55737 or `~/.local/state/weather-signal/` beyond the tool taking and
  releasing the senders' locks at run time.
- No guard in old code against a dev deploy; the order covers it.
- No exclusion of a run started by hand in the workspace UI during the final block's milliseconds.
- No retire design for the fresh set or prod; no reader principal; r3's other exclusions stand.

## Tests

Lanes 1 and 2 as r2; lane 3 as r3 plus the two cases above. The retire's, all failing on workspace
`1334650` (no tool) unless marked:

| Test | Layer | Mechanism | Fails on base because |
|---|---|---|---|
| `test_retire_gates.py` | tool | each gate function fed recorded probe output: G3 with `STARTING`, `RESETTING`, `STOPPING`, `RECOVERING`, a missing `state` and an empty `latest_updates` each refuse, `IDLE` with `COMPLETED` passes; a job listing that errs refuses; G1 with a sixth `dev_ops` table refuses; G4 with a `sent_at` 23 hours old refuses and 25 hours passes; flock held by a child process refuses | no tool; r3's predicate passes all four states |
| `test_retire_order.py` | tool | fakes record every runner call through `run`: the call before the first destroy is the G6 read, with no remote call between; a G6 fake answering a one-byte difference ends with zero destroy and drop calls; resume with `started.json` reruns G5 and G3 and never G6 | no tool; r3's sequence puts G7 to G9 after G6 |
| `test_retire_coverage.py` | tool | a fixture plan and rows built with `landing`: one non-tail chunk missing refuses naming it; a tail chunk with a different span key passes; a chunk only in `plan(d+1)` is reported expected-late and passes; a plan whose first ERA5 chunk is 2013-06-27 refuses; a missing XLP row refuses | no probe exists |
| `test_retire_inventory.py` | tool | a VIEW and a function pass as exported definitions; a MANAGED table not in G9's list refuses; a MATERIALIZED_VIEW with another `pipeline_id` refuses; a moved Delta version refuses at G10b; the pre-drop re-list with a new table refuses that schema's drop | no inventory |
| `test_retire_resume.py` | tool | `started.json` present, main destroy done, App present: the run destroys the App and residue and never calls G1 or G6; residue `get` erring other than not-found deletes nothing; `dev_raw`, `default` and a name off the fixed table are never passed to a delete | no tool |
| `test_archive_swap.py` | tool | a failure injected at each swap step and a `SIGKILL` between steps in a child: every owned name exists at every observed point; recovery finishes forward and the manifest matches `raw/`; `workato/` untouched; a clean run leaves no `.staging` | `rmtree` then `rename` leaves no `raw/` |

Controls, each run once at build and recorded: restore r3's "not `RUNNING`" predicate and the
`STARTING` case fails; move G9 after G6 and `test_retire_order` fails; replace G7 with a plan-only
count and the missing-chunk case fails; drop G10's leftover check and the unlisted-table case fails;
swap `renamex_np` for `rmtree` plus `rename` and the kill case fails.

## Verification

```sh
cd ~/Developer/tempstock/databricks
# tool tests (Mac)
uv run --with pytest pytest -q agents/tools/tests
uvx ruff check --isolated agents/tools/retire-old-dev.py agents/tools/retire_*.py agents/tools/archive-bronze.py
# the base survives the fold
git rev-parse 'dev-retire-base^{tree}'   # 571b2c7b8a578ad34f0bd4fb301a21547a36ee82
# lane 3
uv run pytest -q tests/unit/bootstrap tests/unit/test_schema_names.py tests/unit/test_bundle_schema.py tests/unit/test_setup_ddl.py
# read-only, prints every gate, the inventory and the G7 report
DATABRICKS_CONFIG_PROFILE=weather-signal .venv-connect/bin/python -I agents/tools/retire-old-dev.py check
# the act, then bootstrap, one sitting, no other dev deploy between
DATABRICKS_CONFIG_PROFILE=weather-signal .venv-connect/bin/python -I agents/tools/retire-old-dev.py run
uv run pytest -q tests/integration/test_pipeline_dev.py tests/integration/test_signal_backtest_table.py
```

## Owner decision

S7, the off-disk copy. Both archive copies sit on the Mac's one data volume (measured: 44 GiB free of
460, no external volume mounted). A Google Drive folder and iCloud Drive are present under
`~/Library/CloudStorage` and `~/Library/Mobile Documents`. Losing the disk after the retire costs about
five quota days of refetch (r3). G8b runs whichever is chosen: copy, G5 on the copy, and the owner's
word that the provider shows it synced, since the tool cannot see the upload complete.
