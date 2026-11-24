# Sourcing audit against the owner's data/ rule (2026-11-24)

The rule, relayed by the Workato Lead on 2026-11-24 in the owner's words: "no data used to
preload/bootstrap any table in either workato or databricks should come from anywhere but the
data/ folder. and any new data used to backfill or update (hourly or daiily) should happen within
the app."

Read at `main` 8da3853. No code changed, nothing run against a workspace. What was measured is
marked as such; everything else was read from the code or from earlier evidence folders.

## Where bootstrap's fetches run

Bootstrap on the Mac makes no request to Open-Meteo, Yahoo or Alpha Vantage. Its network calls
from the Mac go to the workspace alone: the CLI, the Files API upload of the seed
(`deploy/seed.py:204-211`), the volume listing (`seed.py:232-253`) and Spark Connect SQL. The
Alpha Vantage key is read on the Mac only to put it into the secret scope (`phases.py:154-159`).
`proof_outlook.py:252` is a GET of the App's own URL, in `weather-signal proof`, not bootstrap.
The LaunchAgent the agent phase installs runs `weather_signal.agent run`
(`agent/launchd.py:49`) and reaches only the AI Gateway; the ":20 weather fallback" in
`jobs/ingest.py:1` is a stale docstring, nothing on the Mac ingests.

Every data fetch runs in the ingest job on Databricks serverless. Bootstrap's `catchup` phase is
`databricks bundle run ingest --params catch_up=true` (`phases.py:295-297`), ordered after `seed`
and before `pipeline` (`phases.py:327-329`). So the catch-up is "within the app" by location;
the question the rule raises is what it fetches, since its output is in the raw volume before
the pipeline builds any table.

| What | file:line | Host | Raw source, then table | Where | During bootstrap |
|---|---|---|---|---|---|
| Previous Runs hour | `ingest/hourly.py:63`, called `jobs/ingest.py:50` | previous-runs-api.open-meteo.com | `open-meteo-previous-runs`, then `daily.forecast_daily`, `signals.forecast_index` | ingest job | yes, every run |
| ERA5 day at hour 03 | `hourly.py:89`, `jobs/ingest.py:52-53` | archive-api.open-meteo.com | `open-meteo-era5`, then `daily.weather_observed_daily`, `signals.temp_index_daily`, `signals.normals` | ingest job | only if it runs at 03 |
| Alpha Vantage slot | `hourly.py:161`, `sources.py:112`, `jobs/ingest.py:56` | www.alphavantage.co | `alphavantage`, then `daily.prices_raw`, `daily.prices_daily` | ingest job | yes |
| Intraday bars | `ingest/intraday.py:126` | query1.finance.yahoo.com | `yahoo-intraday`, then the intraday table (display only) | ingest job, `intraday` task | yes |
| Weather tail after data/'s end | `catchup.py:157-168`, fetched `backfill.py:123` | both Open-Meteo hosts | as above | ingest job | yes |
| Weather holes before data/'s end | `catchup.py:92-102`, `:197`, starts at `:34` | both Open-Meteo hosts | as above | ingest job | yes |
| Yahoo full history per ticker | `catchup.py:271-283`, `yahoo_history.py:33-37`, `sources.py:132` | query1.finance.yahoo.com | `yahoo`, then `daily.prices_raw`, `daily.prices_daily` | ingest job | yes, see below |

Normals take no fetch. `signals.normals` is computed in the pipeline
(`weather_signal_etl/transformations/pipeline.py:280-283`, `pipeline/transforms.py:357`) from
`temp_index_daily`, which is built from the ERA5 envelopes in the raw volume. With data/ seeded,
1961 to 1990 comes from data/.

`serving/sources.py` makes no request; it labels each source's freshness by cadence.

## Breaks

### 1. The Yahoo full-history refetch

`catchup.py:278` skips a ticker only when one landed envelope spans its start through the last
closed session (`due`, `catchup.py:271`). Otherwise `catchup.py:283` calls
`yahoo_history.attempt`, which asks Yahoo for `start_for(ticker)..today` (`yahoo_history.py:33-37`):
WMT from 1991-01-01, SPY from 1993-01-29, XLP from 1998-12-22.

data/'s three histories end on the slot 2026-11-21 (measured, below). Once Monday 2026-11-23's
close is past, `due` is 2026-11-23 and no envelope reaches it, so a bootstrap today downloads all
three full histories from Yahoo and lands them in raw before the pipeline's first build. This
holds for any bootstrap run after the session following data/'s last fetch, which is every
bootstrap once data/ stops being refreshed. Read, not run.

`prices_daily` keeps each source's first-seen close (`transforms.py:320-331`), so data/'s earlier
envelopes still decide the close for dates they hold; the new envelope enters `prices_raw` and the
`revisions` and `disagreements` counts for 1991 onward. It is a preload of history from Yahoo, not
new data, so it breaks the first clause even though it runs in the app. Read, not measured on a
workspace.

On a fresh clone of data/ it is worse: `raw/yahoo/` and `raw/alphavantage/` are in data/'s
`.gitignore`, so the clone holds no prices. `seed.load` leaves the manifest's files out
(`seed.py:69-70`), preflight only notes "prices start when it lands" (`preflight.py:71-73`), and
the catch-up then takes every ticker's whole history from Yahoo.

### 2. Weather holes filled from Open-Meteo

`holes()` (`catchup.py:92-102`) plans a fetch for every gap between each source's configured start
(`catchup.py:34`: ERA5 1961-01-01, Previous Runs 2021-03-24) and data/'s newest end, and
`catchup.run` puts them in the plan (`catchup.py:197`, `:200`). Any history data/ lacks inside its
span is fetched from Open-Meteo during bootstrap, before the pipeline builds.

This path has filled history before. In proof-3 the bootstrap catch-up landed ERA5 1986 and
Previous Runs 2022-11-30..2022-12-13 and 2024-05-29..2024-06-11 from Open-Meteo
(`agents/evidence/2026-11-20/proof-3/catchup-failure.md`). data/ has since been completed, so with
today's data/ the only hole is Previous Runs 2024-01-10..2024-01-23. Open-Meteo returns it null at
source, so nothing lands; but a fresh provision without `--ledger-from` has no unavailable mark
and re-asks Open-Meteo for it on every catch-up until one is written (`catchup.py:241-248`).

A source with nothing landed is not fetched (`catchup.py:157-168`), so the weather side never
takes a whole history from Open-Meteo. Yahoo has no such guard.

### Not breaks

- The tails after data/'s end (ERA5 from 2026-11-11, Previous Runs from 2026-11-20, prices after
  the last close), the hourly slots and intraday are new data fetched in the ingest job, which is
  the second clause's "within the app".
- Normals, as above.

### Wording that says otherwise

`preflight.py:17-20` and `docs/operations.md:89` say bootstrap "fetches only the catch-up after"
the seed; the catch-up also fills holes and refetches Yahoo histories. data/'s own README says
"Each side fetches whatever this archive lacks (newer days, or years it doesn't hold)", which the
owner's first clause now rules out for years.

## data/ coverage (measured, read only)

A script in the session scratchpad read `~/Developer/tempstock/data/manifest.json`, hashed every
file under `raw/` and decoded each envelope's slot. 221 manifest entries, all on disk, no sha256
mismatch, no file outside the manifest.

| Source | Files | Span from the envelopes | Needed from |
|---|---|---|---|
| open-meteo-era5 | 67 | 1961-01-01..2026-11-10, no gap | 1961-01-01: met |
| open-meteo-previous-runs | 149 | 2021-03-24..2024-01-09, 2024-01-24..2026-11-19 | 2021-03-24: met, less the null-at-source fortnight |
| yahoo WMT | 1 | 1991-01-01..2026-11-21 | 1991-01-01: met |
| yahoo SPY | 2 | 1993-01-29..2026-11-21, and 2013-06-27..2026-11-17 | 1993-01-29: met |
| yahoo XLP | 1 | 1998-12-22..2026-11-21 | 1998-12-22: met |
| alphavantage SPY | 1 | 2026-11-17 | not a history |

All four histories a fresh provision needs are on this Mac's disk. `git ls-files raw` in data/
lists 67 ERA5 and 149 Previous Runs files and no price file: the price histories exist only as
untracked files on this Mac.

## Smallest fix

Make the catch-up fetch only after data/'s end, and make preflight refuse what data/ lacks:

- `catchup._prices`: when a ticker has a landed history, fetch from its last landed day to today,
  not from `start_for(ticker)`; `yahoo_history.attempt` and `validate.history` take that start.
  A ticker with nothing landed is left to data/, as the weather sources already are.
- `catchup.run`: on the bootstrap's `catch_up=true` run, skip `holes()`; leave history gaps to
  data/ and the null fortnight to its unavailable mark.
- `preflight.check`: `Stop(2)` when data/ lacks a configured ticker or a weather source, in place
  of the note at `preflight.py:71-73`.

Each with a unit test on a fake volume that fails on `main`: a catch-up over a seeded history one
session stale asks Yahoo for the tail only, and one over a seed with a hole asks Open-Meteo for
nothing before data/'s end.
