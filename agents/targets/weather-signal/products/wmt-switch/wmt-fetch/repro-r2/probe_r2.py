import sys, json
sys.path.insert(0, "src")
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from weather_signal import calendar
from weather_signal.ingest import validate
cal = calendar.load(Path("seed/sessions.csv"))
def ts(d, h=14, m=30): return int(datetime.combine(d, time(h, m), tzinfo=UTC).timestamp())
def body(pairs, adj=True):
    pairs = sorted(pairs, key=lambda p: p[0])
    q = {"close": [c for _, c in pairs], "open": [c for _, c in pairs]}
    r = {"timestamp": [t for t, _ in pairs], "indicators": {"quote": [q]}}
    if adj: r["indicators"]["adjclose"] = [{"adjclose": [c for _, c in pairs]}]
    return json.dumps({"chart": {"result": [r]}}).encode()
def show(n, v): print(f"{n:62s} {v.ok} {v.reason}")
start = date(1991, 1, 1)
# A: WMT first bar 1991-01-02, fetched Wed 2026-11-18 04:20Z (before open)
now = datetime(2026, 11, 18, 4, 20, tzinfo=UTC)
days = cal.between(start, cal.latest_closed_before(now))
show("A first bar 1991-01-02, start 1991-01-01", validate.history(body([(ts(d), 100.0) for d in days]), now, cal, start))
# B: fetched mid-session 2026-11-18 16:00Z, last bar today partial close
now2 = datetime(2026, 11, 18, 16, 0, tzinfo=UTC)
d2 = cal.between(start, cal.latest_closed_before(now2)); print("latest closed", d2[-1], "today session", cal.is_session(date(2026,11,18)))
show("B last bar today partial, close set", validate.history(body([(ts(d), 100.0) for d in d2]+[(ts(date(2026,11,18)),100.5)]), now2, cal, start))
show("C last bar today, close null", validate.history(body([(ts(d), 100.0) for d in d2]+[(ts(date(2026,11,18)),None)]), now2, cal, start))
# D: extra intraday-stamp bar same day as latest closed (Yahoo appends a live quote bar)
show("D live bar at 16:00Z today, close set", validate.history(body([(ts(d), 100.0) for d in d2]+[(ts(date(2026,11,18),16,0),100.5)]), now2, cal, start))
# E: null row on a holiday (Good Friday 2015-04-03)
gf = date(2015,4,3); print("2015-04-03 session?", cal.is_session(gf))
show("E null-close bar on Good Friday", validate.history(body([(ts(d), 100.0) for d in days]+[(ts(gf),None)]), now, cal, start))
show("E2 non-null bar on Good Friday", validate.history(body([(ts(d), 100.0) for d in days]+[(ts(gf),100.0)]), now, cal, start))
# F: trailing null on newest closed session (Yahoo not yet populated)
p=[(ts(d),100.0) for d in days]; p[-1]=(p[-1][0],None)
show("F newest closed session close null", validate.history(body(p), now, cal, start))
# G: body two sessions behind, lands final
p=[(ts(d),100.0) for d in days[:-2]]
show("G body ends two sessions before latest closed", validate.history(body(p), now, cal, start))
# H: fetched on a Saturday/weekend (Sunday 2026-11-22 10:00Z), last bar Friday
now3 = datetime(2026,11,22,10,0,tzinfo=UTC); d3=cal.between(start, cal.latest_closed_before(now3))
show("H weekend fetch", validate.history(body([(ts(d),100.0) for d in d3]), now3, cal, start))
# I: bar timestamps at 00:00 UTC / 13:30 UTC / 21:00 UTC
for h,m in ((0,0),(13,30),(21,0),(4,0)):
    show(f"I timestamps {h:02d}:{m:02d}Z", validate.history(body([(ts(d,h,m),100.0) for d in days]), now, cal, start))
# J: non-US exchange-local timestamps, e.g. 00:00 at UTC-5 -> 05:00Z; and 23:00Z previous day (UTC+1 style)
show("J timestamps 23:00Z previous calendar day", validate.history(body([(ts(d-timedelta(days=1),23,0),100.0) for d in days]), now, cal, start))
# K: a real old split-ish: 3:2 unadjusted step -33% passes guard; 2:1 -50% refused
