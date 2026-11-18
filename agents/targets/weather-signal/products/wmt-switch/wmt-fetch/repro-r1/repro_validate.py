import sys, json
sys.path.insert(0, "src"); sys.path.insert(0, ".")
from datetime import UTC, date, datetime, time
from pathlib import Path
from weather_signal import calendar
from weather_signal.ingest import validate
cal = calendar.load(Path("seed/sessions.csv"))
NOW = datetime(2026, 11, 18, 4, 20, tzinfo=UTC)
def body(days, closes=None, extra_ts=()):
    ts = [int(datetime.combine(d, time(14, 30), tzinfo=UTC).timestamp()) for d in days] + list(extra_ts)
    closes = closes if closes is not None else [100.0] * len(ts)
    r = {"timestamp": ts, "indicators": {"quote": [{"close": closes}]}}
    return json.dumps({"chart": {"result": [r]}}).encode()
start = date(1991, 1, 1)
days = cal.between(start, cal.latest_closed_before(NOW))
print("sessions", len(days), "first", days[0])
ok = validate.history(body(days), NOW, cal, start); print("control full:", ok)
# 1 null close on one interior session
c = [100.0] * len(days); c[2000] = None
print("1 null close on session", days[2000], "->", validate.history(body(days, c), NOW, cal, start))
# 2 every close null
print("2 all closes null ->", validate.history(body(days, [None]*len(days)), NOW, cal, start))
# 3 extra bar on a Saturday
sat = int(datetime(1995, 7, 1, 14, 30, tzinfo=UTC).timestamp())
print("3 Saturday bar ->", validate.history(body(days, [100.0]*(len(days)+1), (sat,)), NOW, cal, start))
# 4 body begins a session before the requested start for SPY (1993-01-29)
d2 = cal.between(date(1993, 1, 1), cal.latest_closed_before(NOW))
print("4 SPY start 1993-01-29, body from", d2[0], "->", validate.history(body(d2), NOW, cal, date(1993, 1, 29)))
# 5 split hidden behind a null close
c = [100.0]*len(days); c[1000] = None
for i in range(1001, len(days)): c[i] = 50.0
print("5 -50% step after a null close on", days[1000], "->", validate.history(body(days, c), NOW, cal, start))
c = [100.0]*len(days)
for i in range(1001, len(days)): c[i] = 50.0
print("5b same without the null ->", validate.history(body(days, c), NOW, cal, start))
