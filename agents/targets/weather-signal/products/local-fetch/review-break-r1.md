# local-fetch: break_change, round 1

Read against: fetcher `~/Developer/tempstock/data/fetch` (not a repository; copied to a scratch dir, run against scratch data dirs, never the real `data/`, `state/` or `~/.local/state/weather-signal/`); repo branch `local-fetch` at `2d6deda` vs `ui` (merge base `c00ab98`), detached scratch worktree. Fakes only, no vendor call. Scratch root: `/private/tmp/claude-502/-Users-jrepp-Developer-tempstock-databricks/e140b65a-22b2-4f90-8347-4830defab960/scratchpad/rev` (`$R` below); harnesses in `$R/h/`, the fetcher copy in `$R/f`. Line numbers are the fetcher files as read on 2026-11-19.

## Must-fix (2)

### M1. A send started after a 429 sends again

The 429 stop lives in memory only. `backfill.py:295` raises `QuotaStop` and `backfill.py:242` counts `quota`, but nothing is persisted that `send` reads next start (`outcomes()` at `backfill.py:173` records `failed`, which it cannot tell from a timeout). Any rerun the same UTC day (a manual `send`, `run-daily.sh` started again after a crash, a reboot) spends one more call, and a weighted 391 in the ledger, on a quota Open-Meteo has just refused. Measured:

```sh
cd $R/f; rm -rf ../s2; mkdir ../s2; cp -R ../d/raw ../s2/raw
A429=3 uv run python ../h/a.py ../s2 stop   # 3 landed, 4th call answered 429, quota=1, stops
A429=0 uv run python ../h/a.py ../s2 stop   # same day: calls 1, server answers 429 again
```

Second run printed `{'2026-11-18': 391.1} calls 1`, `quota=1`. Fix: record the 429 as its own outcome (or a `"why":"429"` line) and have `send` exit 69 without a call while the last such line is from the current UTC day.

### M2. `send` before `migrate-state` forgets the old ledger, and `migrate-state` then refuses for good

`cli.py:124-127` refuses when either state file exists in `<data>/state`; `cmd_send` (`cli.py:71-89`) has no check that `~/.local/state/weather-signal/om-ledger.jsonl` exists unmigrated. `Ledger.load([], path)` (`backfill.py:300`) reads only the new file, so a first `send` spends against an empty day. Worse, `history` writes `history.json` (`history.py:128`), so even a send-free first run of `history` makes `migrate-state` refuse with the ledger still uncopied. Measured:

```sh
cd $R/f; mkdir -p ../m2/state; echo '{"targets":{}}' > ../m2/state/history.json
uv run tempstock-fetch --data ../m2 migrate-state --from ../old   # rc=1, "history.json already in ...; nothing copied"; no ledger copied
ls ../m2/state                                                    # history.json only
```

The happy path holds (control, `../m1`): the ledger copies byte-identical (`cmp` clean), history.json copies, a second run refuses rc=1, and the copy takes the ledger lock (a held lock gives exit 75). Fix: refuse `send` (exit 2) while the old ledger exists and the new one does not, and decide per file in `migrate-state`, not all-or-nothing.

## Should-fix

- S1. A partial last line in the ledger (a kill mid-append, or in the old file) makes `Ledger.load` raise `JSONDecodeError` (`om_ledger.py:34-37`; `outcomes` at `backfill.py:178-183` likewise). Measured: copy of a ledger with a trailing `{"at": "x` raises on load. `send` then crashes with exit 1 and `run-daily.sh:21` retries every 600 s with no message beyond the traceback. No quota is spent.
- S2. A chunk that fails (not invalid) has no `MAX_INVALID` equivalent (`backfill.py:24`, `RETRY_LAST` at `:22`). A permanent 4xx is retried once per pass after the fresh chunks, each costing a weighted call, up to the day ceiling. Bounded by the ledger; wasteful only. Read from source, not run.
- S3. `history.py:121-124`: `found()` is skipped when `status == "landed"`, so an old-format `untargeted` state with `landed` and no `landed_path` fails `still_landed` and is fetched again although raw/ holds it. Measured: state `{"WMT":{"status":"landed"},...}` plus a full raw/ gave 3 Yahoo calls. It re-lands under the same key on the same day (`exists`), under a new key on a later day. I did not read the real `history.json`, so whether it is old-format is unknown. Fix: look at the disk before the reset.
- S4. A single non-envelope file under `raw/` stops every manifest rewrite (`store.py:67-70` logs, `store.py:95` raises); landings continue and the manifest stays correct but stale. Measured with a `junk` file: 2 landed, 1 listed. `cmd_manifest` (`cli.py:112-118`) does not catch `OSError` (a file removed between `rglob` and `read_bytes`), so it ends in a traceback.
- S5. Until `local-fetch` merges, `ui` still has `weather-signal backfill --send` with its own ledger at `~/.local/state/weather-signal/`. `migrate-state` copies, never moves, so the two senders would keep separate counts for one IP. The README should say to stop using the old command first.

## What ran and found nothing

- Quota. `$R/h/a.py` drives `backfill.send` with `LocalFiles`, a fake clock and a fake server over the real plan (144 chunks absent from a copy of the real raw/, `--today 2026-11-18`), three simulated days: per-day weighted spend 6652.5, 6651.4, 5987.1 (all under 7,000), 144 calls, 0 duplicate slots, day 2 and 3 resend nothing (`present=215`). A second pass with the ledger on disk and a `limit` respected the day cap across processes. Two senders: `sender_lock` held, then `cli.main send` and `migrate-state` both exit 75 with one line.
- Landing. `os.link` never overwrites (test plus mutation). A 2-landing run leaves no `.tmp` and no partial name (the `rglob("*.json.gz")` glob never matches temp names). Manifest runs after the link (`store.py:65-70`); a crash between link and manifest leaves a file the manifest omits, never one it lists and is missing. Regenerating the manifest from a copy of the real raw/ gave the 76-file manifest identical to the existing one (same keys, same paths, same sha256).
- API key. `strip_credentials` in `envelope.py:43` and `landing_key`; `_entry` rejects `apikey` in a request (mutation caught). No key reaches the CLI; `FetchFailed` carries the reason only.
- Plan. Against the real raw/ copy it lists 144 chunks, 19291.1 weighted, and Yahoo WMT, SPY and XLP (the existing yahoo files are CDW, SPY and XLK from 2013-06-27, so SPY is rightly re-planned from 1993-01-29). The ERA5 1991-2006 and 2013 onward slots read as present.
- Yahoo. Fake transport: first `history` lands 3 tickers, second makes 0 calls, with `history.json` deleted 0 calls (disk wins).
- `run-daily.sh`, with stub `uv` and `sleep` on PATH and a scratch `TEMPSTOCK_DATA`: send 69 then history 0 slept 85933 s, which equals `86400 - now%86400 + 60` (now%86400 = 528, plus 1 s of run time) and a second pass then exited 0; send 75 exits 75; history 75 exits 75; send 65 and history 0 exits 65; send 1 and history 1 sleeps 600 then retries; send 2 (argparse) sleeps 600 and retries. The log lands in `<data>/state/logs/run-daily-<date>.log`. Two copies cannot send together (the second gets 75).
- Mutations against the fetcher's 93 tests (run with `PYTHONPATH=$R/mu/src`, since a copied `.venv` is editable to the original): `os.replace` for `os.link`, no `QuotaStop` raise, unknown treated as absent, no pre-send ledger line, no driver `ledger.add`, manifest skipped, key check removed, migrate overwrite, history ignoring disk, shared lock instead of exclusive: each fails 1 or 2 tests. `put_if_absent` returning `created` on an OSError fails none; it only inflates `landed` and is cosmetic.
- Repo side, `2d6deda` vs `ui...2d6deda`: only `cli.py`, `README.md`, the two retired `agents/tools` scripts and tests change; `src/weather_signal/ingest/` is untouched (all of `backfill`, `history`, `lock`, `files`, `envelope`, `om_ledger`, `om_cost`, `sources`, `validate`, `job`, `price_bars`, `av_ledger` stay). `import weather_signal.ingest.job, .backfill, .history, .cli` works; `resources/jobs.yml` still points at `weather-signal-ingest`; `pipelines/weather_signal.py` imports `ingest.price_bars`. `uv run pytest -q tests/unit` passes. `tests/unit/test_cli_raw_fetch_moved.py` fails 3 of 4 with `ui`'s `cli.py` put back, so it fails on base. The retired scripts are not referenced outside `agents/` and the README.

## Review checks

No `UPSTREAM-PRACTICE.md` applies to this target (the repo is the owner's own). Not run: `second-opinion` (no key file checked), the repo ruff (243 findings on a branch that touches 1 source file; not compared to `ui`).

## Control

Real `~/Developer/tempstock/data/state/` was absent before and after; the real raw/ and manifest.json were only read (copied). No live ledger was opened.
