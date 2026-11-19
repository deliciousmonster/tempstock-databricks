import sys, time
from databricks.connect import DatabricksSession
prof = sys.argv[1]
print("host TZ:", time.tzname, "offset_s", -time.timezone)
s = DatabricksSession.builder.profile(prof).serverless().getOrCreate()
print("session tz conf:", s.conf.get("spark.sql.session.timeZone"))
def show(tag):
    for r in s.sql("SELECT * FROM workspace.dev_signals.v_guard_hold").collect():
        for k, v in r.asDict().items():
            print(tag, k, type(v).__name__, repr(v))
    r = s.sql("SELECT current_timezone() AS tz, CAST(TIMESTAMP'2026-11-19 06:30:00 UTC' AS STRING) AS s, TIMESTAMP'2026-11-19 06:30:00 UTC' AS t").collect()[0]
    print(tag, "literal", r.tz, r.s, repr(r.t))
show("default")
s.conf.set("spark.sql.session.timeZone", "UTC")
show("utc")
