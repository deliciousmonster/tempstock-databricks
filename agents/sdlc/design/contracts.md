---
status: draft
requirements_rev: 1
shared_with: ~/Developer/tempstock/workato/agents/sdlc/design/contracts.md
---
# The shared data contract

The one interface the two builds share: the local archive at `~/Developer/tempstock/data`, its
`raw/` layout, and the rows format, schema version 1. This file is identical in both repositories;
the databricks copy is canonical, and a change is made there and offered to the Workato Lead. Every
change to the fetch, in format or source, is announced to the other session first (REQ-023).

## Serves

REQ-018, REQ-019, REQ-020, REQ-021, REQ-022, REQ-023, REQ-026, REQ-027.

## Interface

**The archive.** `~/Developer/tempstock/data` holds the deep history once, so a deploy takes
minutes, not quota days against rate-limited APIs. It's a plain local folder and the source of
truth: `raw/`, `rows/`, `manifest.json` and `README.md`, plus `fetch/` (the fetcher) and `state/`
(its ledger, lock and plan).

**raw/.** One gzipped envelope per API response, at
`raw/<source>/<yyyy>/<mm>/<dd>/<hh>/<name>.json.gz`. The date folders are the response's slot start.
Sources:

| Source | Holds |
|---|---|
| `open-meteo-era5` | ERA5 daily temperature for the 50 metros: the normals years and the index spans |
| `open-meteo-previous-runs` | past forecasts, 0 to 6 days ahead, from 2021-03-24 |
| `yahoo` | WMT, SPY and XLP daily history |
| `alphavantage` | the live daily bars |

An envelope is gzipped JSON:

| Key | Meaning |
|---|---|
| `source` | one of the four above |
| `request` | `endpoint` and `params` as sent; never an API key |
| `slot` | what the call covers: a date range `YYYY-MM-DD..YYYY-MM-DD` or an hour |
| `host` | the API host |
| `fetched_at` | UTC ISO 8601 time the response arrived |
| `http_status` | the HTTP status |
| `ratelimit_cost` | Open-Meteo's weighted cost, or null |
| `body_sha256` | sha256 of `body_text` |
| `body_text` | the response body exactly as received |
| `flag` | optional: set on a response the ingest marked |

**rows/, schema version 1.** Plain JSON with no enrichment, one file per unit:

- `rows/open-meteo-era5/<YYYY>.json`
- `rows/yahoo/<TICKER>.json`
- `rows/alphavantage/<TICKER>/<YYYY-MM-DD>.json`

A file's header carries `schema_version` (1), `source`, `symbol` or `metros`, `fetched_at`, `span`,
`units` and `rows`. A price row is `date`, `open`, `high`, `low`, `close`, `adj_close`, `volume`. A
weather row is `date`, `metro`, `temperature` in °C.

**manifest.json.** Lists every file with its sha256, taken over the file as stored (the gzipped file
for `raw/`). A loader checks the manifest hash and, for an envelope, `body_sha256` over `body_text`.

**Who writes what.**

- The local fetcher, `tempstock-fetch` in `data/fetch`, run daily by `run-daily.sh`, is the only
  writer of `raw/`, paced by Open-Meteo's daily quota. Its code is outside both repositories.
- The rows converter, `tempstock-fetch rows build`, is the only writer of `rows/`. Databricks owns
  its build; Workato reads its output.
- The builds read the archive and write nothing into it. Workato reads only `raw/` and
  `manifest.json` until `rows/` lands, writes only under `data/workato/`, and reads no derived
  table.
- Each build fetches what the archive lacks, from its last record to now, and keeps it in its own
  storage: ERA5 up to eight days before today, Previous Runs up to two days before, Yahoo closes up to
  the last closed session, and Alpha Vantage's live daily bars. Pushed or seeded rows win over
  fetched ones.

## Failure semantics

- A file whose sha256 differs from the manifest is refused by the loader, and the load fails; it is
  never repaired in place.
- An envelope whose `body_sha256` differs from its body is refused.
- A partial archive is valid. A loader takes what the manifest lists and the catch-up fetches the
  rest (REQ-016, REQ-017).
- A `rows/` file with an unknown `schema_version` is refused, not guessed at.
- Writes into `raw/` are put-if-absent by key, so an archive file is never replaced by a fetched one,
  and a rerun of the fetch or a seed is safe.

## Notes

- Licensing: Open-Meteo is CC BY 4.0 and is credited wherever it's shown. Alpha Vantage and Yahoo
  prices are for personal, non-commercial use, so price rows never go public in any format. Neither
  the archive nor the crew record is published.
- Planned, not done: the one-time Yahoo full-history fetch for WMT, SPY and XLP (REQ-022), after
  the ERA5 fetch ends; CDW and XLK then leave `rows/`.
- Planned, not built: `weather-signal archive export` in the Databricks CLI.
- The converter is built and tested, and merges into the data folder when the ERA5 fetch ends;
  Workato's `wk push-history` switches to `rows/` after that merge.
- The archive's own `README.md` documents the envelope and the loading steps per platform; this
  file is the contract the two builds hold each other to.
