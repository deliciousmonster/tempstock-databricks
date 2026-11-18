import sys, shutil, tempfile
sys.path.insert(0, "src"); sys.path.insert(0, ".")
from datetime import UTC, date, datetime
from pathlib import Path
from tests.unit.fakes import FakeStore, FakeClock
from weather_signal.http import RawResponse
from weather_signal.ingest import backfill as bf
R = "/Volumes/workspace/dev_bronze/raw"
vol = open(sys.argv[1]).read().split()
def store_with(vol):
    s = FakeStore()
    for p in vol: s.files[f"{R}/open-meteo-era5/{p}"] = b"x"
    return s
calls = []
def transport(url, params, timeout):
    calls.append((params["start_date"], params["end_date"]))
    return RawResponse(500, {}, b"", datetime.now(UTC))   # fake, no network
work = bf.select(bf.plan(date(2026, 11, 18)), "open-meteo-era5")
for label, limit, store in (("limit 0, volume holds the 31 landed", 0, store_with(vol)),
                            ("send, volume holds the 31 landed", None, store_with(vol)),
                            ("send, volume empty (a recreated dev raw)", None, store_with([]))):
    calls.clear()
    d = Path(tempfile.mkdtemp()); led = d / "om-ledger.jsonl"
    clock = FakeClock(datetime(2026, 11, 19, 0, 5, tzinfo=UTC))
    rep = bf.send(store, R, transport, work, clock.now, clock.sleep, led, limit=limit)
    print(label, "->", rep, "| calls", len(calls), "| sleeps", len(clock.slept))
    if "holds" in label and limit is None:
        landed = {c.slot for c in work}
        print("   first sent", calls[0], "last", calls[-1]); 
    shutil.rmtree(d)
