import sys, tempfile, json
sys.path.insert(0, "src"); sys.path.insert(0, ".")
from pathlib import Path
from tests.unit.fakes import FakeStore
from tests.unit.test_history_command import Yahoo, full, N, NOW
from weather_signal import calendar
from weather_signal.ingest import history as h
cal = calendar.load(Path("seed/sessions.csv")); d = Path(tempfile.mkdtemp())
old = f"{N.raw}/yahoo/2013/06/27/00/abc.json.gz"          # a landing under the 2013 start
store = FakeStore(); store.files[old] = b"x"
st = h.TickerState(status="landed", landed_path=old)
h.save(d / "h.json", {"SPY": st}, N.raw)
srv = Yahoo(full(cal))
state = h.run_command(store, N, srv, cal, d / "h.json", NOW, ("SPY",))
print("yahoo calls:", srv.calls, "| SPY", state["SPY"].status, state["SPY"].landed_path)
