"""Archive weather-signal's bronze volume and silver/gold tables to a local folder.

Run with the repo's Connect venv:
  DATABRICKS_CONFIG_PROFILE=weather-signal <repo>/.venv-connect/bin/python -I archive-bronze.py OUT [--prefix dev_]

OUT gets:
  raw/<source>/...      every bronze file byte for byte (gzipped JSON as received); push back to a
                        volume with `databricks fs cp -r` and the pipeline re-ingests it.
  tables/<name>.csv     each silver/gold table flat, header row, UTC ISO dates; loads into Databricks
                        (COPY INTO / read_files) or a Workato data table or recipe.
  manifest.json         sha256, bytes and row counts for every file, date ranges, the source of each.
  README.md             how to push it into each system.
Writes into OUT/.staging first and swaps it in only when every file verifies.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys

TABLES = [
    ("silver", "metros"),
    ("silver", "sessions"),
    ("silver", "prices_daily"),
    ("silver", "weather_observed_daily"),
    ("silver", "forecast_daily"),
    ("gold", "temp_index_daily"),
    ("gold", "forecast_index"),
]
SOURCES = {
    "alphavantage": "Alpha Vantage TIME_SERIES_DAILY (free key)",
    "yahoo": "Yahoo Finance chart endpoint, one-time backfill",
    "open-meteo-era5": "Open-Meteo Historical Weather API (ERA5), CC BY 4.0",
    "open-meteo-previous-runs": "Open-Meteo Previous Runs API, CC BY 4.0",
}
DATE_COLS = ("date", "trade_date", "target_date", "session_date")

README = """# weather-signal data archive

Generated {generated} from workspace prefix `{prefix}`. Every file's hash, size and row count is in
`manifest.json`; check it with `python3 -c` over the manifest or `shasum -a 256`.

Weather data by Open-Meteo.com, CC BY 4.0 (credit it wherever it's shown). Prices from Alpha
Vantage and Yahoo Finance, for personal, non-commercial use.

## raw/ (bronze, as received)

Each API response, gzipped JSON, named by its own sha256, under `<source>/<yyyy>/<mm>/<dd>/<hh>/`.
To seed a fresh Databricks workspace before the pipeline's first run:

    databricks fs cp -r raw/ dbfs:/Volumes/<catalog>/<prefix>bronze/raw/ --profile <profile>

The pipeline then rebuilds silver and gold from these files with no API calls.

## tables/ (silver and gold, flat CSV)

One CSV per table, header row, dates as YYYY-MM-DD, timestamps as UTC ISO 8601.

- Databricks: `COPY INTO <table> FROM '<volume path>/tables/<name>.csv' FILEFORMAT = CSV
  FORMAT_OPTIONS ('header' = 'true', 'inferSchema' = 'true')`, or `read_files(...)`.
- Workato: import each CSV into a Data Table, or read it in a recipe with the CSV parser.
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
    os.makedirs(os.path.join(stage, "tables"))

    from databricks.connect import DatabricksSession

    s = DatabricksSession.builder.serverless().getOrCreate()
    manifest: dict = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "catalog": a.catalog,
        "prefix": a.prefix,
        "sources": SOURCES,
        "raw": [],
        "tables": [],
    }

    vol = f"dbfs:/Volumes/{a.catalog}/{a.prefix}bronze/raw/"
    raw_dir = os.path.join(stage, "raw")
    subprocess.run(["databricks", "fs", "cp", "-r", vol, raw_dir], check=True,
                   stdout=subprocess.DEVNULL)
    remote = {
        r.path.split("/raw/", 1)[1]: r.length
        for r in s.sql(f"select path, length from read_files('{vol.replace('dbfs:', '')}', "
                       "format=>'binaryFile', recursiveFileLookup=>true)").collect()
    }
    for root, _, files in os.walk(raw_dir):
        for name in sorted(files):
            p = os.path.join(root, name)
            rel = os.path.relpath(p, raw_dir)
            digest = sha256(p)
            manifest["raw"].append({"path": f"raw/{rel}", "bytes": os.path.getsize(p),
                                    "sha256": digest})
    local = {e["path"][4:]: e["bytes"] for e in manifest["raw"]}
    if local != remote:
        missing = sorted(set(remote) - set(local))[:5]
        print(f"raw copy differs from the volume: {len(local)} local vs {len(remote)} remote; "
              f"missing e.g. {missing}", file=sys.stderr)
        return 1

    for layer, name in TABLES:
        fq = f"{a.catalog}.{a.prefix}{layer}.{name}"
        df = s.table(fq)
        cols = df.columns
        order = [c for c in DATE_COLS if c in cols][:1]
        rows = (df.orderBy(*order) if order else df).toPandas()
        p = os.path.join(stage, "tables", f"{name}.csv")
        for c in rows.columns:
            if str(rows[c].dtype).startswith("datetime64"):
                rows[c] = rows[c].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        rows.to_csv(p, index=False, quoting=csv.QUOTE_MINIMAL, date_format="%Y-%m-%d")
        n_remote = df.count()
        if len(rows) != n_remote:
            print(f"{fq}: wrote {len(rows)} rows, table has {n_remote}", file=sys.stderr)
            return 1
        entry = {"path": f"tables/{name}.csv", "table": fq, "rows": len(rows),
                 "columns": cols, "bytes": os.path.getsize(p), "sha256": sha256(p)}
        if order:
            entry["range"] = [str(rows[order[0]].min()), str(rows[order[0]].max())]
        manifest["tables"].append(entry)

    with open(os.path.join(stage, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    with open(os.path.join(stage, "README.md"), "w") as f:
        f.write(README.format(generated=manifest["generated_at"], prefix=a.prefix))

    for item in ("raw", "tables", "manifest.json", "README.md"):
        target = os.path.join(out, item)
        if os.path.isdir(target):
            shutil.rmtree(target)
        elif os.path.exists(target):
            os.remove(target)
        os.rename(os.path.join(stage, item), target)
    os.rmdir(stage)
    print(f"archived {len(manifest['raw'])} raw files, "
          + ", ".join(f"{t['path'][7:-4]} {t['rows']}" for t in manifest["tables"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
