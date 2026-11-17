"""Model of the round 3 evidence cut on the foundation's asof rules (P = 24 and 30)."""
import sys
from datetime import datetime, timedelta, UTC
from weather_signal import asof

def rows(start, hours, p):
    out = []
    for i in range(hours):
        a = start + timedelta(hours=i)
        d = asof.decision_day(a, p)
        for h in asof.horizons(a, p):
            out.append((a, asof.target_date(d, h), h))
    return out

def cut(all_rows, latest):
    ordered = sorted({a for a, _, _ in all_rows if a <= latest})
    keep_asof = set(ordered[-2:])
    last = {}
    for a, t, h in all_rows:
        if a <= latest and t >= latest.date() - timedelta(days=30):
            if (t, h) not in last or a > last[(t, h)]:
                last[(t, h)] = a
    ev = {(a, t, h) for (t, h), a in last.items()}
    ev |= {(a, t, h) for a, t, h in all_rows if a in keep_asof}
    return ev, ordered

for p in (24, 30):
    start = datetime(2026, 10, 1, 0, 30, tzinfo=UTC)
    allr = rows(start, 24 * 48, p)
    cards = shown = verified = 0
    size = []
    for k in range(24):
        latest = datetime(2026, 11, 17, k, 30, tzinfo=UTC)
        ev, ordered = cut(allr, latest)
        size.append(len(ev))
        prev = ordered[-2]
        post = latest                      # the check at `latest` has run when the :15 snapshot reads
        for a, t, h in allr:
            if a != latest:
                continue
            cards += 1
            prev_rows = [r for r in ev if r[0] == prev and r[1] == t]
            if prev_rows:
                shown += 1
                written_worst = prev + timedelta(minutes=41)
                verified += post > written_worst
    print(f"P={p}: outlook cards {cards}; previous-hour call for the same date in the cut {shown}; "
          f"of those verified at the :15 snapshot {verified}; evidence rows {min(size)}..{max(size)}")
