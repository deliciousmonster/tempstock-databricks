"""Archive weather-signal's bronze volume (the raw API responses) to a local folder.

Owner ruling, 2026-11-18: each platform computes its own normals, index and signal; the shared
folder holds only the raw historical data. So this archives raw/ and nothing derived.

Run with the repo's Connect venv:
  DATABRICKS_CONFIG_PROFILE=weather-signal <repo>/.venv-connect/bin/python -I archive-bronze.py OUT [--prefix dev_]

OUT gets (and only these names are ever written, replaced or removed):
  raw/<source>/...   every bronze file byte for byte (one gzipped JSON envelope per API response)
  manifest.json      path, bytes and sha256 of every file, plus per-source counts and fetch range
  README.md          the envelope format and how to load it into Databricks or Workato
  .staging/          scratch while a run is in progress; swapped in only when every file verifies
Anything else under OUT (for example workato/) is never listed, read or touched.
"""

from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys

OWNED = ("raw", "manifest.json", "README.md")
SOURCES = {
    "alphavantage": "Alpha Vantage TIME_SERIES_DAILY (free key; the key is never in the envelope)",
    "yahoo": "Yahoo Finance chart endpoint, one-time backfill",
    "open-meteo-era5": "Open-Meteo Historical Weather API (ERA5), CC BY 4.0",
    "open-meteo-previous-runs": "Open-Meteo Previous Runs API, CC BY 4.0",
}
ENVELOPE_KEYS = ["source", "request", "slot", "host", "fetched_at", "http_status",
                 "ratelimit_cost", "body_sha256", "body_text"]
OPTIONAL_KEYS = ["flag"]

README = """# Historical data archive (raw)

Generated {generated} from weather-signal's Databricks bronze volume (prefix `{prefix}`). Raw API
responses only; each platform computes its own normals, index and signal from them.

Weather data by Open-Meteo.com, CC BY 4.0 (credit it wherever it's shown). Prices from Alpha
Vantage and Yahoo Finance, for personal, non-commercial use.

## Layout

`raw/<source>/<yyyy>/<mm>/<dd>/<hh>/<name>.json.gz`, one file per API response. The date folders
are the response's slot start (the first day it covers, or the hour it was fetched for live
calls). File names are a hash the ingest assigns; check integrity with `sha256` in
`manifest.json` (over the gzipped file) and `body_sha256` inside it (over `body_text`).

## Envelope

Each file is gzipped JSON with these keys:

| Key | Meaning |
|---|---|
| source | one of {sources} |
| request | `endpoint` and `params` as sent; API keys are never stored |
| slot | what the call covers: a date range `YYYY-MM-DD..YYYY-MM-DD` or an hour |
| host | the API host |
| fetched_at | UTC ISO 8601 time the response arrived |
| http_status | the HTTP status |
| ratelimit_cost | Open-Meteo's weighted call cost, or null |
| body_sha256 | sha256 of `body_text` |
| body_text | the response body exactly as received |
| flag | optional: set on a response the ingest marked (for example a forecast it held) |

## Loading

- Databricks: `databricks fs cp -r raw/ dbfs:/Volumes/<catalog>/<prefix>bronze/raw/` before the
  pipeline's first run; the pipeline rebuilds everything from it with no API calls.
- Workato: read the envelopes and parse `body_text` per source.

Each side fetches whatever this archive lacks (newer days, or years it doesn't hold).
"""


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--prefix", default="dev_")
    ap.add_argument("--catalog", default="workspace")
    a = ap.parse_args()
    out = os.path.abspath(os.path.expanduser(a.out))
    stage = os.path.join(out, ".staging")
    shutil.rmtree(stage, ignore_errors=True)
    os.makedirs(stage)

    from databricks.connect import DatabricksSession

    s = DatabricksSession.builder.serverless().getOrCreate()
    vol = f"dbfs:/Volumes/{a.catalog}/{a.prefix}bronze/raw/"
    raw_dir = os.path.join(stage, "raw")
    subprocess.run(["databricks", "fs", "cp", "-r", vol, raw_dir], check=True,
                   stdout=subprocess.DEVNULL)
    remote = {
        r.path.split("/raw/", 1)[1]: r.length
        for r in s.sql(f"select path, length from read_files('{vol.replace('dbfs:', '')}', "
                       "format=>'binaryFile', recursiveFileLookup=>true)").collect()
    }

    files, per_source = [], {}
    for root, _, names in os.walk(raw_dir):
        for name in sorted(names):
            p = os.path.join(root, name)
            rel = os.path.relpath(p, raw_dir)
            with gzip.open(p, "rb") as g:
                env = json.loads(g.read())
            if not set(ENVELOPE_KEYS) <= set(env) <= set(ENVELOPE_KEYS + OPTIONAL_KEYS):
                print(f"unexpected envelope keys in {rel}: {sorted(env)}", file=sys.stderr)
                return 1
            if hashlib.sha256(env["body_text"].encode()).hexdigest() != env["body_sha256"]:
                print(f"body_sha256 mismatch in {rel}", file=sys.stderr)
                return 1
            if "apikey" in json.dumps(env["request"]).lower():
                print(f"an API key is in the request of {rel}; refusing", file=sys.stderr)
                return 1
            files.append({"path": f"raw/{rel}", "bytes": os.path.getsize(p),
                          "sha256": sha256(p), "source": env["source"], "slot": env["slot"],
                          "fetched_at": env["fetched_at"]})
            src = per_source.setdefault(env["source"], {"files": 0, "bytes": 0, "slots": []})
            src["files"] += 1
            src["bytes"] += os.path.getsize(p)
            src["slots"].append(env["slot"])
    local = {f["path"][4:]: f["bytes"] for f in files}
    if local != remote:
        missing = sorted(set(remote) - set(local))[:5]
        print(f"raw copy differs from the volume: {len(local)} local vs {len(remote)} remote; "
              f"missing e.g. {missing}", file=sys.stderr)
        return 1
    for src in per_source.values():
        slots = sorted(src.pop("slots"))
        src["first_slot"], src["last_slot"] = slots[0], slots[-1]

    generated = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    manifest = {"generated_at": generated, "catalog": a.catalog, "prefix": a.prefix,
                "sources": SOURCES, "envelope_keys": ENVELOPE_KEYS, "optional_keys": OPTIONAL_KEYS, "per_source": per_source,
                "files": files}
    with open(os.path.join(stage, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    with open(os.path.join(stage, "README.md"), "w") as f:
        f.write(README.format(generated=generated, prefix=a.prefix,
                              sources=", ".join(f"`{k}`" for k in SOURCES)))

    for item in OWNED + ("tables",):  # tables/ was written by the first version; retire it
        target = os.path.join(out, item)
        if os.path.isdir(target):
            shutil.rmtree(target)
        elif os.path.exists(target):
            os.remove(target)
        if item in OWNED:
            os.rename(os.path.join(stage, item), target)
    os.rmdir(stage)
    print(f"archived {len(files)} raw files: "
          + ", ".join(f"{k} {v['files']}" for k, v in sorted(per_source.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
