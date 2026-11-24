# rows/ build, data folder, 2026-11-24 (morning, MST)

REQ-021, on the owner's ruling of 2026-11-24 ("Yes, build rows/ (Recommended)"). Local only: no
network call, no Databricks call, nothing pushed (the data repo has no remote).

## Data repo

- Before: `eac126b` (README: coverage and manifest counts after the fetch), working tree clean.
- After: `4d10f38` "rows: built from raw/ for Databricks and Workato (REQ-021)", author
  helpfulsoftwarecrew, no trailer. Staged by path: `rows` and `manifest.json`.
- Committed: 66 files under `rows/open-meteo-era5/` and `manifest.json`. `rows/yahoo/` and
  `rows/alphavantage/` are built on disk but git-ignored, as the data repo's `.gitignore` rules for
  price data; their manifest entries are committed.

## What ran (all from `~/Developer/tempstock/data/fetch`)

1. `uv run --offline --frozen pytest -q tests/test_rows.py`: 9 passed.
2. `uv run --offline --frozen pytest -q`: 109 passed. `ruff check .`: all checks passed.
   `mypy`: no issues in 17 source files.
3. `uv run --offline --frozen tempstock-fetch --data ~/Developer/tempstock/data rows build`:
   exit 0, `{"written": 70, "unchanged": 0, "skipped": []}`; it rewrote `manifest.json` itself.
4. `python3 -I check_rows_manifest.py ~/Developer/tempstock/data` (in this folder; read-only):
   pass. The fetcher has no read-only manifest check, only `manifest`, which rewrites the file.
5. Determinism: `rows build --out <scratch>/rows2` gave 70 files, `diff -r` byte-identical to
   `rows/`. Rerun in place: `{"written": 0, "unchanged": 70, "skipped": []}`; the manifest
   differed only in `generated_at`.

## Counts per file family (measured)

Schema version 1 in every file header and at the manifest's top level.

| Family | Files | Rows | Span |
|---|---|---|---|
| `open-meteo-era5` | 66 (1961.json to 2026.json) | 1,202,750 | 1961-01-01..2026-11-10, 50 metros |
| `yahoo` | 3 (WMT, SPY, XLP) | 24,572 | WMT from 1991-01-02, SPY from 1993-01-29, XLP from 1998-12-22, each to 2026-11-20 |
| `alphavantage` | 1 (`SPY/2026-11-17.json`) | 100 | 2026-06-26..2026-11-16 |

Previous Runs (149 envelopes) has no rows family; the format defines none for it.

## Manifest check (measured)

The script checks: 70 `rows` entries against 70 files on disk, none unlisted or missing; each
entry's sha256, source and span match its file; each header has `schema_version` 1 and the key
order `design/contracts.md` sets; rows are sorted by date then metro and the first and last dates
equal the span; `fetched_at` ends in `Z`; and the manifest's 221 `raw/` entries equal those at
`eac126b`. Rerun after the commit: pass.

## raw/ and state/ untouched (measured)

`stat` of every file under `raw/` and `state/` (228 files: mtime, size, path) before the tests
and after both builds: no difference. `git status --porcelain` after the build showed only
`M manifest.json` and `?? rows/`; after the commit, clean.

## Not done here

`wk push-history` from `rows/` is Workato's. Its Lead needs to know `rows/` exists at data
`4d10f38`.
