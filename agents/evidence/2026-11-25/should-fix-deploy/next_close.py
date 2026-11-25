"""Local only: row 7's comparison, each call scored on the next close (the App's measure before 0467926)."""

import json
import pathlib
import subprocess

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parents[3]
old = subprocess.run(["git", "-C", str(ROOT), "show", "0467926^:app/ws_ui/measure.py"],
                     capture_output=True, text=True, check=True).stdout
ns: dict = {}
exec(compile(old, "measure_before_0467926", "exec"), ns)
d = json.loads((HERE / "outputs.json").read_text(encoding="utf-8"))
rows = [dict(zip(d["rows"]["columns"], r, strict=True)) for r in d["rows"]["rows"]]
for r in rows:
    r["close"] = float(r["close"]) if r["close"] is not None else None
SLICES = {"whole run": lambda r: True, "2007-on": lambda r: r["target_date"] >= "2007-01-01",
          "1991-2006": lambda r: r["target_date"] < "2007-01-01"}
for name, keep in SLICES.items():
    m = ns["summary"]([r for r in rows if keep(r)])
    f = (m["by_input"] or {}).get("forecast") or {}
    print(name, "next close:", m["n_trades"], m["hit_rate"], "vs", m["always_buy"],
          "| forecast", f.get("n_trades"), f.get("hit_rate"), "vs", f.get("always_buy"))
