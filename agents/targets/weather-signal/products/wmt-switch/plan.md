---
slug: wmt-switch
target: weather-signal
task: design
track: products
round: 5
written: 2026-11-18
previous: scratch/plan-r4.md
status: design, no code
repository: ~/Developer/tempstock/databricks (after the fold; code at the root beside agents/)
base: weather-signal ui 9f88ad9 (dev's deployed commit)
inputs:
  - review-design-r4.md (its retire findings are moot: the retire tool is dropped)
  - the Lead, 2026-11-18, relaying the owner: "just drop the retire tool and delete the old tables"
  - state/decisions.md, 2026-11-18: "stop making it so complicated. its a poc"; data/ is a plain local folder, one disk
  - scratch/plan-r2.md for lane 1 and the fetch order; scratch/plan-r3.md for the domain half and bootstrap's amendments
context_brief: none. No upstream API is new. Citations are `path:line` at 9f88ad9 unless marked.
lanes:
  - {lane: wmt-fetch, slug: wmt-switch, branch: wmt-fetch, carries: "unchanged from r2; being built"}
  - {lane: wmt-switch, slug: wmt-switch, branch: wmt-switch after wmt-fetch merges, carries: "the WMT domain change and the neutral names"}
  - {lane: bootstrap, slug: bootstrap, branch: bootstrap, carries: "as r3, with the amendments below"}
  - {lane: archive, slug: wmt-switch, branch: archive, carries: "the archive-bronze.py swap and its test"}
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
  - {name: agents/tools/tests/test_archive_swap.py, ci: [macos-local], lane: archive}
---

# wmt-switch, round 5: fetch, archive, rebuild

The owner ruled on 2026-11-18: "just drop the retire tool and delete the old tables". The Lead is
deleting dev's old tables and views by hand; the `raw`, `ledger` and `seed` volumes stay until
tonight's archive lands. So this round has no retire tool and no gates. What is left is three steps:
fetch into dev's raw volume, archive it to `~/Developer/tempstock/data`, and bootstrap a clean dev set
(`dev_raw`, `dev_daily`, `dev_signals`, `dev_app`, `dev_ops`) from that archive.

The domain half (WMT, SPY and XLP; normals 1961-1990) stands as `scratch/plan-r3.md`, "The
invariant", wrote it. Paths are for the folded repository, code at `~/Developer/tempstock/databricks`
beside `agents/`.

## The invariant

No raw envelope exists only in the old dev volume when that volume is removed: the archive in
`~/Developer/tempstock/data/raw` holds every file the volume holds, checked by the archive tool's own
comparison, before anything removes the volume. Fetch quota is spent once; the fresh set reads its
history from the archive, not from the vendors.

## Order

1. The send-then-archive chain (`agents/tools/send-then-archive.sh`, PID 80186 when written) exits on its
   own; nothing here touches it or `~/.local/state/weather-signal/`. (Review r5 M1.)
2. Lane 1 (`wmt-fetch`) is merged into `ui` (done, 469fc41, before the fold).
3. Fetch into dev's existing raw volume, as r2's Order steps 3 and 4 (`scratch/plan-r2.md`):
   `weather-signal --schema-prefix dev_ backfill --send` until exit 0, then one `history --tickers
   WMT,SPY,XLP --state <lane scratch>/history-1991.json` pass by hand until all three are `landed`
   or one is `invalid`. The senders' own `sender_lock` keeps two backfills apart.
4. `agents/tools/archive-bronze.py ~/Developer/tempstock/data`, with the swap fix below. Its checks
   are the gate: the local file set and sizes equal the volume's listing, each envelope's
   `body_sha256` matches its body, no API key in a request. Exit 0 is the go-ahead; anything else
   stops here; it runs only when no process holds `sender_lock` and no other archive run is live. The Lead tells the Workato session the archive holds ERA5 1961-2026 and the three histories.
5. Only after step 4's exit 0 and with no process holding `sender_lock`, the Lead removes what is left
   of the old set: `databricks bundle destroy -t dev --auto-approve` in a checkout of `ui` before the
   rename merges, `app/` then root (review r5 S1, S2). That takes the volumes, schemas, jobs, pipeline, App,
   scope and bundle state. Whether it completes with the tables already dropped by hand is
   unmeasured; if it errs, the Lead deletes the named remainder by hand and clears
   `.bundle/weather-signal/dev` and `.bundle/weather-signal-ui-app/dev`.
6. Bootstrap's first `--target dev --seed-from ~/Developer/tempstock/data` (lane 3).

Step 5 follows step 4's exit 0 and nothing else. A bootstrap deploy over the old bundle state would
plan deletes for every old resource, the raw volume among them (expected from bundle semantics, not
measured), which is why step 5 empties the state first.

## The archive swap (`agents/tools/archive-bronze.py`)

Today the tool removes each owned name, then renames the staged copy in (`:160`, then `:164`, at
workspace `f851ab6`); a kill between them leaves `data/` with no `raw/`. New order, per owned name:
rename `data/<name>` to `.staging/old-<name>`, rename `.staging/<name>` in; `manifest.json` goes last,
since Workato reads it first; then remove `.staging`. At start, before `rmtree(stage)` (`:98`), a name
missing from `data/` with `.staging/old-<name>` present is renamed back. Lands after the send-then-archive chain exits.

## Bootstrap, amended (lane 3)

As `scratch/plan-r3.md` with r4's changes, one of them altered:

- Preflight: `--target dev` refuses when `dev_ops` exists and `.bundle/weather-signal/dev/state` holds
  no state, or when that state records 9f88ad9. After step 5 neither holds.
- `test_schema_names.py` scans the code's paths only, so `agents/` naming `dev_bronze` does not fail it.
- `testpaths = ["tests"]` keeps `agents/tools/tests` out of the code's CI legs.
- At most 20 `t1_` ingest iterations a UTC day, leaving four Alpha Vantage calls for dev's first day.

## What this round cut

The retire tool and everything under it: gates G1 to G10, the sender-lock hold, the inventory and its
classes, the G7 coverage count, the fixed-id residue, the resume marker, the `dev-retire-base` tag,
the `retired/` copy folder and its second copy, the exports of the ledger, tables, grants and secret
names, and five tool tests. Also the `renamex_np` exchange and its journal, and the off-disk copy
question (owner: one disk). Review r4's M1 and S0a to S9 are moot with the tool; none is carried.

Two things the gates covered are now the Lead's by order: the archive must exit 0 before step 5, and
no sender may run between step 4 and step 5. A file landed in that window would be lost with the
volume; the fetch is done by then and the schedules are paused, so the window is expected empty, not
enforced.

## Failure semantics

| Step | Yes | No | Unknown |
|---|---|---|---|
| backfill pass | next pass until exit 0 | exit 75 (Busy): wait | rerun; landing is keyed, so nothing repeats |
| history pass | `landed` | `invalid`: the Lead reads it; throttled: next pass | next pass |
| archive checks | exit 0: step 5 may run | exit 1: stop, rerun the archive | stop |
| archive kill mid-swap | | | next run restores `old-<name>` |
| old-set `bundle destroy` | step 6 | the Lead removes the remainder by hand | as No |
| bootstrap preflight | refuse, no deploy | deploy | refuse |

## What this does not do

- No automated check between the archive and the volume's removal beyond the archive's own.
- No second copy of the archive; one local disk, as the owner ruled.
- No export of the old tables; the owner ruled them deleted.
- No change to lane 1, the send chain or `~/.local/state/weather-signal/`.

## Tests

Lanes 1 to 3 as r3. One new:

| Test | Layer | Mechanism | Fails on base because |
|---|---|---|---|
| `agents/tools/tests/test_archive_swap.py` | tool | a child killed by `SIGKILL` after each rename; the next run leaves a copy at every owned name; `manifest.json` is the last name written; `workato/` untouched | `rmtree` then `rename` leaves no `raw/` |

Control: restore `rmtree` before `rename` and the kill case fails.

## Verification

```sh
cd ~/Developer/tempstock/databricks
uv run --with pytest pytest -q agents/tools/tests/test_archive_swap.py
uv run pytest -q tests/unit/bootstrap tests/unit/test_schema_names.py tests/unit/test_bundle_schema.py tests/unit/test_setup_ddl.py
.venv-connect/bin/python agents/tools/archive-bronze.py ~/Developer/tempstock/data   # exit 0 before step 5
uv run pytest -q tests/integration/test_pipeline_dev.py tests/integration/test_signal_backtest_table.py
```
