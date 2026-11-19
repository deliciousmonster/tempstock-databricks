# local-fetch: the raw history fetch moves into the data folder

Owner, 2026-11-19: "the code moves into the data folder, so that this repo is solely about the
project itself ... we are just moving the raw fetch process that's filling data/raw".

## Invariant

A file under `~/Developer/tempstock/data/raw` is never fetched or written again, and
`manifest.json` lists only files already on disk.

## Shape

- `~/Developer/tempstock/data/fetch`: standalone uv project `tempstock-fetch` (no git; data/ is not
  a repository). Copies, not imports, of the repo's http, envelope, sources, validate, calendar,
  ledger, lock, backfill and history modules, trimmed to the history fetch.
- `plan` lists what raw/ lacks (ERA5 1961-1990 by year, 1991-2007, 2007-2013, the weekly tail;
  Previous Runs from 2021-03-24; Yahoo WMT, SPY, XLP). Read-only: no lock, no ledger, no write.
- `send` and `history` land by temp file and `os.link`, which fails on an existing name;
  `write_manifest` runs after the link, under `state/manifest.lock`, temp then rename.
- History counts as landed when raw/ holds an envelope for the ticker whose slot starts at its
  first day, whatever history.json says.
- State in `<data>/state/`: om-ledger.jsonl and its lock, history.json and its lock, logs/.
  `migrate-state` copies the old files once and refuses when either is already there.
- A 429 from Open-Meteo ends the send pass, exit 69; `run-daily.sh` sleeps to 00:00Z on it.

## Probes on yes, no, unknown

- Landing exists: present skips, absent sends, unknown (stat error) skips and counts unknown.
- Link: created rewrites the manifest; exists counts present; OSError is unknown, nothing written.
- Manifest: a file failing the envelope, sha or API-key check stops the rewrite and leaves the old
  manifest; the landing stands.

## Not fixed here

- Previous Runs' tail chunk changes key daily and ERA5's weekly, so the plan is never empty for
  long; each refresh costs 50 and about 391 weighted (inherited from the repo's plan).
- Two concurrent writers of the manifest serialize on the lock; a reader of the data folder sees
  either the old or the new file, never a partial one.
- The repo's backfill and history modules stay for the ingest job and bootstrap; only their CLI
  entry points and the agents/tools archive and send scripts left the repo.
