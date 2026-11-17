import json, re, sys
from datetime import datetime, timedelta

ISO = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$")
MAX_AGE, SKEW = timedelta(minutes=75), timedelta(minutes=5)


class Unreadable(ValueError):
    pass


def ts(v, required=True):
    if v is None and not required:
        return None
    if not isinstance(v, str) or not ISO.match(v):
        raise Unreadable(v)
    return datetime.fromisoformat(v.replace("Z", "+00:00"))


def state(row, now):
    if row.get("guarded_tables") != 2 or row.get("open_incident") is None:
        return "not_set_up"
    if row["open_incident"]:
        return "held"
    if row.get("audit_problem"):
        return "flagged"
    try:
        n, read_at, as_of = ts(now), ts(row.get("read_at")), ts(row.get("as_of"))
        written = ts(row.get("written_at"), required=False)
        post = ts(row.get("post_verified_as_of"), required=False)
    except Unreadable:
        return "unreadable"
    age = n - read_at
    if age > MAX_AGE or age < -SKEW:
        return "stale"
    if post is None or post <= (written or as_of):
        return "awaiting"
    return "verified"


f = json.load(open(sys.argv[1]))
bad = 0
for c in f["cases"]:
    row = {**f["base"], **c["with"]}
    now = row["read_at"] if c.get("now_is_read_at") else c.get("now", f["now"])
    got = state(row, now)
    bad += got != c["want"]
    print(f"{'ok ' if got == c['want'] else 'BAD'} {c['name']:<32} {got}")
print("py mismatches:", bad)
