# Design review r5, wmt-switch

Read against `ui` at e3cbd47 in a detached scratch worktree (removed). One read-only
`databricks bundle plan -t dev` per bundle. No deploy, destroy or vendor call; PID 80186 and
`~/.local/state/weather-signal/` untouched.

## Must-fix

### M1. Step 1 waits on a process that no longer exists; the live sender is PID 80186

`ps -p 55737` returns no process. The sender that holds `sender_lock` and archives at the end is
`agents/tools/send-then-archive.sh` as PID 80186 (`ps -o pid,command -p 80186`). Step 1 therefore
gates nothing, and step 5 reads "follows step 4's exit 0 and nothing else". If the Lead destroys
the volume while 80186 is mid-send, the landed files are lost with it and their Open-Meteo quota
is spent. If the Lead runs step 4 while 80186 reaches its own archive call, both runs use
`.staging` (`archive-bronze.py:98` `rmtree(stage)`), and the second start removes the first's stage.

Fix, in the plan's own words: step 1 is "PID 80186 has exited" (`ps -p 80186` empty, log ends with
`archive done`), and step 5 adds "no process holds `sender_lock`" to step 4's exit 0.

Reproduce: `ps -p 55737 -o pid,command; ps -p 80186 -o pid,command; grep -n 55737 plan.md`.

Read, not run: the script's `cd $W/weather-signal-foundation` (`send-then-archive.sh:8`) names a
folder the fold removed (`ls ~/Developer/tempstock/databricks/weather-signal-foundation` fails).
It works only because the failed `cd` leaves the shell in `.worktrees/foundation`, which has
`.venv-connect`. Not the plan's file, so a note for the Lead; the archive step uses an absolute path.

## Should-fix

- S1. Step 5 says "a checkout at 9f88ad9". Use a checkout of `ui`. Measured: from a fresh `ui`
  worktree with no `.bundle/`, `bundle plan -t dev` reads state from the workspace and reports
  `update jobs.score`, `create pipelines.weather_signal`, 1 to add, 2 to change, 0 to delete, 31
  unchanged; `app/` reports 1 unchanged. So the deleted pipeline is already seen as absent (a
  create, not an error), and the local `.bundle/` clean-up in step 5 and the preflight's reading of
  `.bundle/weather-signal/dev/state` find nothing locally; the old checkout holding it is deleted.
  Preflight should refuse on `dev_ops` existing (already stated) and not rely on a local state file.
- S2. Destroy order: `app/` first, then the root. The App bundle's own comment says it deploys
  second; reverse for destroy. Unmeasured: the plan cannot show a destroy, and none was run.
- S3. The `bundle destroy` result is expected to be clean, not measured. The remainder-by-hand
  fallback is enough for a POC; no data is lost if it errs, since schemas and volumes are all
  bundle resources (`resources/catalog.yml`, `resources/ui.yml`) and the archive gate precedes it.
- S4. Lane 3 has no single spec. A builder reads r2 B1 to B10, r3's replacements and r4's, then r5.
  r3's B6 still says "the retire's G4 plus the export: the old ledger is copied out and the drop
  waits for a UTC day with no claim", and r3's B3 points at "the preflight refusal under `dev_ops`
  above", both inside the retire section r5 cuts. List in r5: B3 as r3 (today's `root_path`, prefix
  `dev_`), B6 replaced by the 20-iteration cap (the old ledger dies with step 5 and nothing calls
  Alpha Vantage while ingest is paused), and the `prevent_destroy` on dev's raw case (belongs after
  step 5 only; it would block a later `bootstrap --destroy`). Also r3's worktree path
  `weather-signal/.worktrees/bootstrap` becomes `.worktrees/bootstrap`.
- S5. Lane table says wmt-fetch "being built" and Order step 2 "merges"; it merged into `ui`.
- S6. `.venv-connect` is per worktree (absent in a new one). Verification's third line needs the
  lane's own venv built first.

## Checked and holding

- `archive-bronze.py` `:98`, `:160`, `:164` match the plan's citations at `ui`; the swap order
  (rename aside, rename in, manifest last, restore before `rmtree(stage)`) leaves a copy at every
  owned name after a kill at any point (read, not run).
- All volumes and schemas the destroy removes are bundle resources, so the archive's exit 0 is the
  only loss gate needed; nothing under `data/workato/` is owned (`OWNED = raw, manifest.json,
  README.md`).
- `testpaths = ["tests"]` (pyproject) keeps `agents/tools/tests/` out of code CI; that folder does
  not exist yet, the archive lane creates it. `tests/unit/test_sessions.py` and
  `test_validate_before_land.py` exist at `ui`; `tests/unit/bootstrap/` is new for lane 3.
- Lane 2 can be built from r5 plus r3 "The invariant" and r2's lane 2 section; chunk boundaries in
  `ingest/backfill.py` (`ERA5_START` 1961, `ERA5_SEGMENTS`) are in `ui`. The old-code chain
  (foundation, `ERA5_START = HISTORY_START`) fetches only the 2013+ and Previous Runs tails, whose
  slots are the same in both plans (expected, from the constants; not run).
- Lane 1's step-3 command and the plan's other paths resolve after the fold.
