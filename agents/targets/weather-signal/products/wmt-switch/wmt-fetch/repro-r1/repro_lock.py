import sys, tempfile
sys.path.insert(0, "src"); sys.path.insert(0, ".")
from pathlib import Path
from tests.unit.fakes import FakeStore
from tests.unit.test_history_command import Yahoo, full, N, NOW
from weather_signal import calendar
from weather_signal.ingest import history as h
from weather_signal.ingest.lock import sender_lock, Busy
cal = calendar.load(Path("seed/sessions.csv")); d = Path(tempfile.mkdtemp())
a, b = d / "a.json", d / "b.json"
store, srv = FakeStore(), Yahoo(full(cal))
with sender_lock(a):
    try: h.run_command(store, N, srv, cal, a, NOW, ("WMT",)); print("same state file: ran (unexpected)")
    except Busy as e: print("same state file: Busy")
    h.run_command(store, N, srv, cal, b, NOW, ("WMT",)); print("second state file while the first is held: ran, yahoo calls", srv.calls)
with sender_lock(d / "om-ledger.jsonl"):
    h.run_command(store, N, srv, cal, d / "c.json", NOW, ("XLP",)); print("history while the Open-Meteo sender lock is held: ran")
