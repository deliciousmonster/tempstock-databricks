---
slug: wmt-switch
target: weather-signal
task: design
track: products
round: 3
written: 2026-11-18
previous: scratch/plan-r2.md
status: design, no code
repository: ~/Developer/tempstock/databricks/weather-signal
base: ui 9f88ad9 (the commit dev's main bundle state records; read, no commits made)
inputs:
  - review-design-r2.md (M1 to M4, S1 to S6, "Plan changes this ruling needs" 1 to 9)
  - repro-design-r2.md (binding: M1, M2, M3 reproduced; M4 not reproduced, kept as a should-fix)
  - state/decisions.md, the owner entry "kill all the old tables" (2026-11-18) and the Lead's order under it
  - scratch/plan-r2.md for every section this round does not restate (lane 2 change list, r1 answers, quota days)
  - agents/tools/archive-bronze.py and backfill-then-archive.sh, read only
context_brief: none. No upstream API is new. Citations are `path:line` at ui 9f88ad9 unless marked.
lanes:
  - {lane: wmt-fetch, slug: wmt-switch, branch: wmt-fetch off ui, carries: "unchanged from r2; being built"}
  - {lane: wmt-switch, slug: wmt-switch, branch: wmt-switch off ui after wmt-fetch merges, carries: "the WMT domain change and the neutral names"}
  - {lane: bootstrap, slug: bootstrap, branch: bootstrap off main, carries: "the rename, the fresh dev set under dev_, the seed exclusion, the reader grant, the dev-state guard, prevent_destroy on dev's raw"}
  - {lane: retire, slug: wmt-switch, branch: none (workspace repo, agents/tools), carries: "retire-old-dev.py, its tests, the archive swap fix"}
layers:
  - {name: unit, path: "tests/unit/test_*.py"}
  - {name: spark, path: "tests/spark/test_*.py"}
  - {name: contract, path: "tests/contract/test_*.py"}
  - {name: ui, path: "tests/ui/test_*.py, tests/app/test_*.py"}
  - {name: integration, path: "tests/integration/**/test_*.py (dev workspace, Mac)"}
  - {name: tool, path: "agents/tools/tests/test_*.py (workspace repo, Mac)"}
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
  - {name: agents/tools/tests/test_retire_old_dev.py, ci: [macos-local], lane: retire}
  - {name: agents/tools/tests/test_archive_swap.py, ci: [macos-local], lane: retire}
---

# wmt-switch, round 3: WMT on a dev set rebuilt from the archive, after the old one is retired

The owner ruled on 2026-11-18: "kill all the old tables. basically, empty the workspace and recreate
it cleanly." There is no side-by-side set. The old dev set (`dev_bronze`, `dev_silver`, `dev_gold`,
`dev_ops`, its pipeline, jobs, App, scope and bundle state) is retired once, and bootstrap then
creates `dev_raw`, `dev_daily`, `dev_signals`, `dev_app` and `dev_ops` under the same bundle root and
names. The Lead's order under the ruling binds: nothing is dropped until the lane-1 fetch has landed
and the archive in `~/Developer/tempstock/data/raw` is shown complete against the volume.

This round adds the retire step, settles review r2's M1 to M3 inside it, keeps M4 as a should-fix,
and removes what the ruling made moot: B3, B6, Q1, adopt-by-bind for the dev App, and every
"stays until retired" line.

## The invariant

Two halves, one per product.

**The domain.** One stock is named once, and the dev set holds nothing from before it.
`config.PRIMARY = "WMT"`, `config.BENCHMARKS = ("SPY", "XLP")`; every price read, feature key,
model name, view, label and prompt derives from them. No CDW or XLK envelope enters `dev_raw/raw`.
Normals come from ERA5 years strictly before WMT's first session, 1961 to 1990, every year present.
Unchanged from r2 ("The invariant", `scratch/plan-r2.md`).

**The retire.** No byte that exists only in the old dev set is destroyed. Before the first drop, the
raw volume as listed at that moment equals the archive, path for path and sha256 for sha256, in two
local copies; no process that can land a file is running; the Alpha Vantage ledger is copied out; and
the act reaches only the four old schema names and the old bundle's own state. Every probe that does
not answer refuses.

Where today breaks it (reproduced, `repro-design-r2.md`): `archive-bronze.py:137-142@8f62171`
compares lengths only and the manifest's sha256 is of the local copy; nothing re-lists the volume
after the archive runs; there is one copy on one disk; the ledger volume sits in `dev_bronze`
(`resources/catalog.yml:35-41`) and the archive copies only `raw/` (`archive-bronze.py:104`); and the
fresh `dev_ops` has the old one's name, which already exists with five tables (measured).

## What changed from round 2

| Round 2 | Round 3 |
|---|---|
| old dev set stays until the owner retires it | retired by `agents/tools/retire-old-dev.py`, gated, just before bootstrap's first dev run |
| Q1: fresh prefix `dev2_` or `dev_` | gone; the prefix is `dev_` (ruling) |
| B3: new `root_path`, new scope name, `app_prefix` split, `test_scope.py` case | gone; same root, same names, created after the old state is destroyed |
| bootstrap adopts the dev App by bind | gone; the App is destroyed with the old App bundle and created by phase 4 |
| B6: one AV caller by listing other scopes' ingest runs | gone; replaced by the ledger copy and the midnight gate (M3) |
| "What a fresh start loses" lists what stays in the old set | lists what is exported before the drop and what is gone |
| archive swap is `rmtree` then `rename` | rename aside, rename in, then remove (the tool changes) |
| none | bootstrap refuses `-t dev` while the old state or an orphan `dev_ops` is present |
| none | dev's `raw` schema and `raw`, `ledger` volumes carry `prevent_destroy` in the new code |

Lane 1 (`wmt-fetch`) is unchanged: no must-fix needs its scope. Its diff in `.worktrees/wmt-fetch`
already moves the Yahoo slot, `slot_time` and `landing_key` to the ticker's start (`start_for`, read
from the working tree, not run), which closes review r2 S2's second point. S2's first point is prose:
`history` locks `<state path>.lock` (`ingest/history.py:189`), not the Open-Meteo ledger lock
(`ingest/backfill.py:270`), so "a second sender exits Busy" holds for `backfill` only; step 4 below is
safe by its place in the order, and two `history` runs on two state files do not exclude each other.

## Order

1. PID 55737 finishes on its own. It sends the remaining chunks, runs one dev pipeline update and one
   score run, and runs `archive-bronze.py` as it stands (it reads the file when it reaches that line;
   the swap fix in step 2 is made only after the PID is gone, so the chain runs the code it started
   with). Measured at 22:06Z: alive, 26 minutes elapsed; `data/` empty.
2. The archive swap fix lands in `agents/tools/archive-bronze.py` (next section). Lane 1 merges into
   `ui`. The Lead tags `dev-retire-base` at `9f88ad9` now, before any branch moves: dev's main bundle
   state records `{"branch": "ui", "commit": "9f88ad902075..."}` and the App bundle's records
   `c06d5e9` (both measured from `state/metadata.json`, read-only); `c06d5e9` is an ancestor of
   `9f88ad9` and `app/databricks.yml` is unchanged between them (`git diff --stat`, empty).
3. Lane 1 fetch, as r2 steps 3 and 4: `backfill --send` passes until exit 0, then one `history
   --tickers WMT,SPY,XLP --state <lane scratch>/history-1991.json` pass by hand, repeated until all
   three are `landed` or one is `invalid`.
4. `archive-bronze.py ~/Developer/tempstock/data` again, with the fixed swap. The Lead tells
   workato-a5 the archive holds ERA5 1961-2026 and the three histories.
5. Lanes 2 and 3 build and merge. Dev's dashboard and App keep serving the CDW set meanwhile; nothing
   lands in dev's volume after step 4 (the chain is gone, schedules are paused, lane 1 is done).
6. In one sitting: `retire-old-dev.py check`, then `retire-old-dev.py run` (its gates rerun inside
   `run`), then bootstrap's first `--target dev --seed-from ~/Developer/tempstock/data`. Retire sits
   last so dev is empty for the length of one bootstrap run, not for the length of lanes 2 and 3.
   If step 4's archive is older than any landing, `check` says so and step 4 reruns first.

## The retire step

One script, `agents/tools/retire-old-dev.py`, run with the `ui` checkout's Connect venv under profile
`weather-signal`. It lives in the workspace repository because its fixed list names `dev_bronze`,
`dev_silver` and `dev_gold`, which `test_schema_names.py` (B2) bans from weather-signal's tracked
files. Two verbs: `check` runs every gate and the exports and writes their results; `run` reruns every
gate and then acts. Exit 0 done, 1 refused or unknown, 2 a gate answered no; every refusal names the
gate. About 250 lines, expected.

**Fixed names.** Schemas `workspace.dev_bronze`, `workspace.dev_silver`, `workspace.dev_gold`,
`workspace.dev_ops`; bundle roots `.bundle/weather-signal/dev` and `.bundle/weather-signal-ui-app/dev`;
the experiment whose exact name `check` prints from `experiments list` filtered by the prefix
`/Shared/weather-signal-dev` and the Lead copies into the list before `run` (unmeasured; review r2 S1
names `/Shared/weather-signal-dev train`). Nothing outside this list is ever passed to a drop or
delete verb: not `workspace.default`, the runner, agent or reader principals, the warehouse, the
Mac's `om-ledger.jsonl`, `history.json`, or anything under `~/Developer/tempstock/data`.

**The copy folder.** `~/Developer/tempstock/databricks/retired/dev-<UTC date>/`, outside the shared
`data/` folder (the Workato agreement names that folder's top level, and a new name there is a
message first), and outside git: the Lead adds `/retired/` to the workspace's `.gitignore` with the
tool.

### Gates (M1, M2, M3), in this order, each Unknown refusing

| Gate | Probe | Passes when |
|---|---|---|
| G1 identity | `schemas list workspace`; `workspace export` of both `state/metadata.json` | none of `dev_raw`, `dev_daily`, `dev_signals`, `dev_app` exists; `dev_bronze` exists; main state commit is `dev-retire-base`, App state commit is `c06d5e9` or an ancestor of the tag with `app/databricks.yml` unchanged |
| G2 no lifecycle hold | `bundle validate -t dev -o json` in both bundles at the tag | no resource carries `lifecycle.prevent_destroy` (expected none, below) |
| G3 no writer | `ps -axo pid,command`; `lsof` on `~/.local/state/weather-signal/om-ledger.jsonl.lock`, `history.json.lock` and the lane-1 state file's `.lock`; `jobs list-runs --active-only` for the four old job ids; `pipelines get` state | PID 55737 absent; no command line holding `weather-signal` with `backfill`, `history` or `ingest`, and none holding `archive-bronze.py`; `lsof` exits 1 with no output for each lock; no active run; pipeline not `RUNNING` |
| G4 AV day | `fs ls dbfs:/Volumes/workspace/dev_bronze/ledger/alphavantage/<UTC today>/` | absent or empty. A claim there means a call today: refuse with "rerun after 00:00Z" |
| G5 archive self-check | read `data/manifest.json`; walk `data/raw` | file set equals the manifest's; each file's bytes and sha256 equal the manifest's; each envelope's `body_sha256` equals sha256 of its `body_text` |
| G6 volume equals archive | one SQL read of `read_files('/Volumes/workspace/dev_bronze/raw/', format=>'binaryFile', recursiveFileLookup=>true)`: path, length, `sha2(content, 256)`; one of `read_files(..., format=>'json')`: path, `body_sha256` | file count equal; path set equal (an extra volume file is a late landing; a missing one is a deletion; both refuse); per file, volume sha256 equals manifest sha256 and volume `body_sha256` equals the local envelope's |
| G7 coverage | `weather-signal --schema-prefix dev_ backfill --plan --source open-meteo-era5` from the `ui` checkout after lane 1; manifest Yahoo entries | 0 chunks absent of 67; three Yahoo envelopes whose request ticker is WMT, SPY, XLP with slots from 1991-01-01, 1993-01-29, 1998-12-22 |
| G8 second copy | `ditto data/raw data/manifest.json` into `retired/dev-<date>/archive/`, then G5 against the copy | the copy's manifest file sha256 equals the original's and G5 passes on it |
| G9 exports | ledger, tables, grants, secret names (below) | each written, row counts equal the `count(*)` read beside it |

G6 is the re-list immediately before the drop that the Lead's order asks for: `run` executes G1 to
G9 back to back and the first destroy call follows G6 by seconds, under G3's answer that nothing can
write. G5 and G6 together are what review r2 calls `archive verify`; they are functions in this
script, and bootstrap's `archive verify` (its phase 5a) may import neither, since it lives in the
other repository. The two meet on the manifest format, which B5 pins.

**G9's exports**, all read-only, into the copy folder:

- `ledger/`: `fs cp -r dbfs:/Volumes/workspace/dev_bronze/ledger/` (measured contents:
  `alphavantage/2026-11-17/{21.json,21.result.json}`, `yahoo`, `_it`); scanned for `apikey` and the
  key's value read from `~/.config/alphavantage/API_KEY` in process, refusing on either, as the
  archive tool does.
- `tables/<name>.csv`: `signal`, `signal_backtest`, `recommendations`, `agent_runs` from `dev_gold`,
  and the five `dev_ops` tables, through the statement API on the warehouse; each beside its count.
- `grants.json`: `grants get` on the four schemas, four volumes, the model and every `v_ui_*` view
  (review r2 M4's fallback, and the record of what the App held).
- `secrets.txt`: `secrets list-secrets weather-signal-dev`, names only. Measured now: one,
  `alphavantage-api-key`, reproducible from `~/.config/alphavantage/API_KEY`.

### The act, after every gate passes

1. A detached worktree at `dev-retire-base`: `.worktrees/retire`.
2. In its `app/`: `databricks bundle destroy -t dev --auto-approve`. The App goes first because the
   main bundle's `gold` grants name the App's principal (`resources/ui.yml`, `ui_app_dev`).
3. In its root: `databricks bundle destroy -t dev --auto-approve`. Its state holds 34 entries
   (measured): the four schemas, four volumes, `cdw_signal`, four jobs, the pipeline, dashboard,
   Genie space, scope `weather-signal-dev`, and their grants and permissions.
4. Residue, by bootstrap's two-listing rule (`bootstrap/plan.md`, `--destroy` step 2): list the four
   schema names, the App `dev-weather-signal-ui`, jobs and pipelines named `dev_weather-signal*`, the
   scope, the experiment; a name seen before step 2 and again now is deleted by its own verb
   (`DROP SCHEMA ... CASCADE` for a schema); an error in either listing deletes nothing and exits 1.
   Whether `bundle destroy` drops a non-empty schema or a model with versions under the direct engine
   is unmeasured; this step is what makes the answer not matter.
5. Post-check: none of the four schemas, the App, the old jobs or the pipeline exists; both bundle
   roots hold no state. Written to `retired/dev-<date>/result.json` and to the day's evidence log
   (names and counts only).

### `prevent_destroy`, read (repro-design-r2's extra find)

At 9f88ad9 the hold is on prod only. `databricks.yml:37` opens `targets:`, `:38-60` is `dev:` with no
`lifecycle` key, and `:61` opens `prod:`, whose `resources` block at `:73-83` sets `prevent_destroy`
on the four schemas and the volumes `raw`, `ledger`, `seed`, `ui`. `git grep -n prevent_destroy
9f88ad9` finds those eight lines, the saved schema, and `tests/unit/test_bundle_schema.py:137`, which
asserts prod only. So `bundle destroy -t dev` at the tag does not meet it (read from the config; the
destroy itself not run). The retire never overrides a hold: G2 refuses if a validated dev config shows
one, and the script never edits a bundle file and never passes `--force-lock` or `--force`.

The new code puts the hold where the retire will need it never to be crossed by accident: bootstrap's
dev target sets `prevent_destroy` on `dev_raw` and its `raw` and `ledger` volumes, beside prod's
renamed set; scratch and accept keep none, so `--destroy` on `tN_` still works. A later retire of the
new dev set is a deliberate edit at a commit of its own, out of scope here.

### `dev_ops` (M2)

The name stays: the fresh set is `dev_raw`, `dev_daily`, `dev_signals`, `dev_app` and `dev_ops`,
which review r2 read as the ruled set, and `ops` says what it holds. The collision is closed by order
and two guards, not by a new name:

- the retire refuses while any of the four new schemas exists (G1) and while the main state's commit
  is not the tag, so a rerun after bootstrap has deployed reaches nothing;
- bootstrap's preflight for `--target dev` refuses (exit 1, no deploy) when `dev_ops` exists and
  `dev_raw` does not, or when `.bundle/weather-signal/dev/state/metadata.json` records the commit of
  `dev-retire-base`. Neither test names a medallion word, so `test_schema_names.py` holds.

`--destroy` keeps refusing `dev`, `dev_`, `accept` and `prod`; the scope rule (`fullmatch tN_`) is not
widened.

### The archive swap (M1, `archive-bronze.py:157-165`)

It changes. Today it removes the target, then renames the staged copy in (`:160`, then `:164`); an
interruption between them leaves `data/` without `raw/`, and Workato reading nothing. The new order,
per owned name: rename the old into `.staging/old-<name>`, rename the new into place, and only after
all three are in place remove `.staging`. An interruption leaves the old or the new copy at each
name, never neither, and the next run's `rmtree(stage)` (`:98`) clears the leftovers. The change lands
after PID 55737 exits (Order, step 2), since the chain will run the tool as it is.

## Lane 3, bootstrap, amended

Changes to `products/bootstrap/plan.md` round 5 as its Lead brief should carry them; that file is not
edited here. B1, B2, B4, B5, B7 and B9 stand as r2 wrote them, with B2's `<prefix>` now `dev_` for
dev. The rest:

- **B3, replaced.** Target `dev` keeps today's `root_path`, `schema_prefix: dev_`, scope
  `weather-signal-dev` and `app_prefix: dev-`; no new root, no scope rename, no `test_scope.py` case.
  The preflight refusal under "`dev_ops`" above is B3 now.
- **B6, replaced (M3).** The Alpha Vantage rule is the retire's G4 plus the export: the old ledger is
  copied out and the drop waits for a UTC day with no claim, so the fresh ledger starting empty is
  true for the day it starts. Seeded runs skip `ingest`, so the first dev run makes no call either
  way. The 24-a-day ceiling in `av_ledger` is unchanged. B6's preflight listing and its tests go.
- **Adopt-by-bind, dropped** (`bootstrap/plan.md:201-256`, `test_adopt.py`, `test_adopt_live.py`,
  O11). The App is created by phase 4 as on every scope. The refusal while
  `.bundle/weather-signal-ui-app/<target>` holds state stays, and after the retire it holds none.
- **B8.** The Lead's rule: `t1_` seeds every archive file except the newest ERA5 chunk and the newest
  Previous Runs chunk, so the fetch path runs each Open-Meteo source once. The three Yahoo histories
  are seeded, not fetched: they are not chunks, and Yahoo returned 429 on 7 of 7 tries on 2026-11-17
  (decisions). `history`'s fetch path is covered by lane 1's unit tests and its one dev landing; the
  first `ingest` on `t1_` exercises Alpha Vantage with one call (review r2 S5).
- **Reader grant (M4, should-fix).** No reader principal exists (measured, three principals). If the
  owner has `weather-signal-reader` made before the retire, `setup.grants` gains a keyword-only
  `reader: str | None = None` and grants it `SELECT` on each `<prefix>app.v_ui_*`; setup looks the
  principal up by display name and skips with a logged line when it is absent. The retire's
  `grants.json` records whatever was held either way.
- **`prevent_destroy` on dev's raw**, as above, with a `test_bundle_schema.py` case.
- **B10** stands.

## What the retire destroys, and what is kept

| What | Rebuilt in the fresh set | Kept outside it |
|---|---|---|
| raw envelopes | `dev_raw/raw` from the archive, CDW and XLK excluded at seed (B4) | `data/raw` and `retired/dev-<date>/archive`, every file |
| every `daily` and `signals` table derived from raw | by the pipeline, `known_at` from the envelope | nothing needed |
| live `signal` rows (CDW and the 2014 test rows), `recommendations`, `agent_runs` | empty until the first score and agent hour | `retired/.../tables/*.csv` |
| CDW backtest `h0:threshold_wf:1`, 3,369 rows | no; the WMT backtest replaces it | CSV, and `evidence/2026-11-18/backtest/evaluation.txt` |
| `guard_*`, `fill_alerts`, `pipeline_events` | empty | CSV |
| `cdw_signal` and its versions; the experiment | `stock_signal`, trained by phase 11 | not kept; the backtest CSV and evaluation are its record |
| Alpha Vantage ledger | starts empty on a day with no claim | `retired/.../ledger/` |
| scope `weather-signal-dev` | recreated; its one key from `~/.config/alphavantage/API_KEY` | `secrets.txt`, names only |
| dev App `dev-weather-signal-ui` and its principal | created by phase 4; whether Free Edition frees the name at once and keeps the URL is unmeasured; the owner's consent step repeats | nothing |
| Open-Meteo ledger, `history.json` | not in Databricks; local under `~/.local/state/weather-signal/` | untouched by any bundle verb or by the retire. The Open-Meteo ledger keeps counting the IP's quota across sets, which is right; `history.json`'s old target key is `dev_bronze`'s and the fresh set's is `dev_raw`'s, and the fresh set reads its histories from the seed |

## Review r2, answered

- **M1.** G3, G5, G6, G7, G8 and the swap fix. Measured that `data/` is empty and PID 55737 is
  alive; the gates are designed, not run.
- **M2.** The retire is its own command from the tag, with a fixed list and G1; `dev_ops` keeps its
  name under the two guards; `prevent_destroy` is prod-only at the tag (read) and G2 refuses if that
  is ever false.
- **M3.** G4 and the ledger export. Measured at 22:06Z on 2026-11-18: no `alphavantage/2026-11-18`
  directory, so G4 would pass today.
- **M4.** Not reproduced (no reader principal; the seven `v_ui_*` views grant SELECT to the App alone,
  repro, measured). Kept as the should-fix above.
- **S1.** The table above, G9, and the local-state row.
- **S2.** Lane 1 notes under "What changed". Lane 1's diff already edits `test_backfill_send.py` and
  `test_history_command.py` (`git status` in its worktree). XLP's first bar and the 40% gate on SPY
  and XLP stay unmeasured until step 3's landing, which is the measurement.
- **S3.** Taken: B3, B6, Q1 gone.
- **S4.** Lanes 1 and 2 merge into `ui`; bootstrap's Branches step fast-forwards `main` to `ui` after
  lane 2 and the rename commit rebases onto that `main`. `dev-retire-base` keeps 9f88ad9 reachable
  after `ui` is deleted; the tag may go once `retired/.../result.json` records a clean post-check.
- **S5.** B8 above.
- **S6.** r1's S4 and S5 stay in the re-run report.
- **Changes 1 to 9.** 1: every "stays" line is gone and the order places the retire. 2 and 3: Q1 and
  B3 gone. 4: adopt dropped. 5: B6 replaced. 6: the retire section, built in its own lane with its
  tests. 7: B8. 8: Failure semantics. 9: the tag.

## Failure semantics

| Probe, read or act | Yes | No | Unknown |
|---|---|---|---|
| PID 55737 alive | nothing sends, nothing is retired | proceed | treat as alive |
| `sender_lock` (backfill) held | exit 75, nothing sent | send in plan order | n/a (flock answers) |
| Yahoo history pass | `landed` in the lane's state file | invalid: stop, the Lead reads the reason; throttled: next pass | next pass fetches again |
| G1 a new schema exists, or the state commit is not the tag | refuse, exit 1 | continue | refuse |
| G2 a dev resource carries `prevent_destroy` | refuse, nothing edited | continue | refuse |
| G3 a writer runs, a lock is held, a job or pipeline is active | refuse | continue | refuse (`lsof` or a listing that errs) |
| G4 a claim dated today in the AV ledger | refuse until 00:00Z | continue | refuse |
| G5 archive self-check | continue | exit 2 naming the first file | refuse |
| G6 volume equals archive | continue | exit 2: an extra file means rerun the archive; a missing one goes to the Lead | refuse |
| G7 coverage | continue | exit 2 naming the slot or ticker | refuse |
| G8 second copy verifies | continue | exit 2, the copy is removed and remade on the next run | refuse |
| G9 an export's count differs or holds a key | refuse | continue | refuse |
| `bundle destroy` (App, then main) | continue | exit 1, residue not run, the Lead reads the error; a rerun reaches the same gates | exit 1 |
| residue name seen in both listings | dropped by its verb | nothing | an errored listing deletes nothing |
| bootstrap `-t dev` with orphan `dev_ops` or old-state commit | refuse, no deploy | continue | refuse |
| seed: envelope ticker | in `TICKERS`: upload | skip, logged | exit 1, nothing uploaded |

No unknown authorizes a send, an upload, a deploy, a drop or a deletion.

## Alternatives

- **Retire through bootstrap's `--destroy`, widened to `dev_`.** One verb for two jobs, and the scope
  rule that keeps `--destroy` inside `tN_` is the thing worth keeping; the old names are also banned
  from that repository's tracked files. Rejected (review r2 M2).
- **Drop the schemas by SQL alone, no `bundle destroy`.** Leaves the jobs, pipeline, App, scope and a
  bundle state that the new `-t dev` would read and plan deletes from. Rejected.
- **Rename the fresh `ops` schema** (for example to `guard`). Removes the collision by name, but adds
  a sixth word to a set the owner chose and still needs the order, since the old set must be gone
  before `dev_raw` exists anyway. Rejected; the two guards cover it.
- **Retire right after the archive, before lanes 2 and 3.** Dev shows nothing for days. Rejected for
  step 6's placement.
- **Override `prevent_destroy` on dev.** There is none at the tag. If there were, an edit at the
  retire's commit would be the only route, and G2 makes that a stop for the Lead, not a flag.
- **Carry the old ledger into `dev_raw/ledger`.** The fresh set's slot rotation would start from CDW
  and XLK slots that no longer exist. Rejected; the midnight gate gives the same guarantee.
- **A second archive copy off this disk.** Stronger than G8, but every target (an external drive, a
  cloud folder) is the owner's to name. Not done; G8 is a second path on the same disk, and the
  limitation is stated.

## What this does not do

- No change to lane 1's scope, PID 55737, its log, or the chain's archive run.
- No second-disk copy (above).
- No re-scoring of past live hours; the backtest is the history.
- No retire design for the fresh set or for prod.
- No reader principal is created; that stays owner-gated.
- No fix for the leap-year flaw, the pooled fit, a future WMT split or dividends; no edge claimed for
  WMT. Workato's side is theirs.

## Design note (docs/design.md, "Stock and history")

r2's note stands, with its last sentence replaced: Tables live in `raw`, `daily`, `signals`, `app` and
`ops` under a prefix. A set is rebuilt from the raw archive, never migrated in place; a retired
ticker's envelopes stay in the archive but never enter a set. Dev's raw volume and ledger carry
`prevent_destroy`, so removing them is a deliberate edit, never a side effect of a destroy.

## Tests

Every test fails on `ui` 9f88ad9 (or, for the tool tests, on workspace `75df65c`) unless marked pin.
Lane 1 and lane 2 rows are r2's, unchanged (`scratch/plan-r2.md`, "Tests"). Lane 3 and the retire:

| Test | Lane | Layer | Mechanism | Fails on base because |
|---|---|---|---|---|
| `test_seed.py` (cases) | 3 | unit | CDW Yahoo and XLK AV envelopes in a fixture archive are not uploaded; unreadable is exit 1, zero uploads; `last_forecast_at` read from a manifest without it | no seed |
| `test_schema_names.py` | 3 | unit | no tracked file outside `docs/` history names the medallion words; `Names` yields five schemas | 348 lines |
| `test_preflight.py` (cases) | 3 | unit | `--target dev` with `dev_ops` present and `dev_raw` absent: exit 1 and the fake deploy records zero calls; with the state commit equal to the tag's: exit 1, zero calls; both absent: proceeds | no rule |
| `test_bundle_schema.py` (case) | 3 | unit | dev sets `prevent_destroy` on the raw schema and the `raw` and `ledger` volumes; scratch sets none | `:137` checks prod only |
| `test_setup_ddl.py` (case) | 3 | unit | `grants(..., reader="r")` holds a SELECT on every `app.v_ui_*`; `reader=None` holds none | no parameter |
| `test_pipeline_dev.py`, `test_signal_backtest_table.py` | 3 | integration | r2's assertions on the fresh set; plus `prices_raw` holds no CDW or XLK row and no schema named for the old set exists | no fresh set |
| `test_retire_old_dev.py` | retire | tool | fakes for the CLI, SQL and `ps`/`lsof` runners: each of G1 to G9 answering no, and raising, ends in refusal with the fake destroy and drop recording zero calls; an extra volume file and a one-byte sha difference each refuse; a claim under today's AV folder refuses and yesterday's does not; a residue listing errs and nothing drops; `dev_raw`, `default` and a name absent from the first listing are never passed to a drop | no tool |
| `test_archive_swap.py` | retire | tool | the second `os.rename` raises: `data/raw` still holds the old files, `workato/` untouched; a clean run leaves no `.staging` | `rmtree` first leaves no `raw/` |

Controls: remove G6's path-set comparison and the extra-file case fails; restore `rmtree` before
`rename` and `test_archive_swap` fails; drop the preflight's orphan-`dev_ops` rule and its case
fails. r2's lane controls stand.

## Verification

```sh
# lanes 1 and 2: r2's commands (scratch/plan-r2.md, "Verification")
# lane 3
cd ~/Developer/tempstock/databricks/weather-signal/.worktrees/bootstrap
uv run pytest -q tests/unit/bootstrap tests/unit/test_schema_names.py tests/unit/test_bundle_schema.py tests/unit/test_setup_ddl.py
# retire tool
cd ~/Developer/tempstock/databricks/agents/tools
uv run --with pytest pytest -q tests/test_retire_old_dev.py tests/test_archive_swap.py
uvx ruff check --isolated retire-old-dev.py archive-bronze.py
# before the act, read-only
DATABRICKS_CONFIG_PROFILE=weather-signal ../../weather-signal/.worktrees/ui/.venv-connect/bin/python -I retire-old-dev.py check
# the act, then bootstrap, one sitting
DATABRICKS_CONFIG_PROFILE=weather-signal ../../weather-signal/.worktrees/ui/.venv-connect/bin/python -I retire-old-dev.py run
# after bootstrap's first dev run (Connect venv)
uv run pytest -q tests/integration/test_pipeline_dev.py tests/integration/test_signal_backtest_table.py
```

## Owner decision

None blocks. The ruling settles the prefix and the destroy; the second-disk copy and the reader
principal are the owner's whenever he wants them and change nothing here.
