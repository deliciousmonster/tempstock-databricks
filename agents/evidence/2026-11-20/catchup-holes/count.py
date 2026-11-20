"""Plan tonight's catch-up over the archive manifest with fakes: no network."""
import json, sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
sys.path.insert(0, ".")
from tests.unit.fakes import FakeStore
from tests.unit.test_train import cal_of
from weather_signal import config
from weather_signal.ingest import backfill, catchup, yahoo_history
from weather_signal.ingest.fetch import RawResponse

data = Path.home() / "Developer/tempstock/data"
man = json.loads((data / "manifest.json").read_text())
n = config.Names("workspace", "dev_")
s = FakeStore()
for f in man["files"]:
    s.files[f"{n.raw}/{f['path'][len('raw/'):]}"] = (data / f["path"]).read_bytes()
now = datetime(2026, 11, 21, 0, 5, tzinfo=UTC)
cal = cal_of(sorted(date(2026, 11, 20) - timedelta(days=i) for i in range(7) if (date(2026,11,20)-timedelta(days=i)).weekday() < 5))
sent, tried = [], []
resp = RawResponse(200, {}, b"{}", now)
backfill.fetch_checked = lambda c, t, r: sent.append(c) or (resp, None)
yahoo_history.attempt_for = lambda *a: lambda t: tried.append(t) or ("valid", "p")
rep = catchup.run(s, n, None, cal, now, lambda: now, lambda w: None)
for c in sent:
    print(f"{c.source:26} {c.slot}  cost {c.cost:.0f}")
print("open-meteo calls", len(sent), "weighted", round(sum(c.cost for c in sent)), "deferred", rep.deferred)
print("yahoo calls", tried)
print("holes", len(rep.holes), rep.holes[:4], rep.holes[-2:])
