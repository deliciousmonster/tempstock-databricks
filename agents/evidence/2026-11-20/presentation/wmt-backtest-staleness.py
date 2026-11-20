"""Read-only. Lag distribution of observed-input calls, N1 counts, and measure.summary with stale observed calls dropped."""
import json,subprocess,sys,os
sys.path.insert(0,"app")
def q(sql):
    json.dump({"warehouse_id":"5614ef5d495acf76","wait_timeout":"50s","statement":sql},open("q.json","w"))
    o=subprocess.run(["databricks","--profile","weather-signal","api","post","/api/2.0/sql/statements","--json","@q.json"],capture_output=True,text=True).stdout
    return json.loads(o)["result"]["data_array"]
T="workspace.dev_signals.signal_backtest"
LAG="datediff(target_date, to_date(get_json_object(features,'$.observed_date')))"
print("-- period of dev_signals.normals (row 6d)")
print(q("SELECT period, count(*) FROM workspace.dev_signals.normals GROUP BY 1"))
print("-- lag percentiles (days), observed-input calls, 0/.5/.9/.95/.99/1")
print(q(f"SELECT count(*), percentile({LAG},array(0,0.5,0.9,0.95,0.99,1)) FROM {T} WHERE input_kind='observed'"))
print("-- lag histogram")
print(q(f"SELECT {LAG} lag, count(*) FROM {T} WHERE input_kind='observed' AND {LAG}<=40 GROUP BY 1 ORDER BY 1"))
print("-- N1: observed calls with lag > 30")
print(q(f"SELECT input_kind, action, count(*), min(target_date), max(target_date), max({LAG}), count(distinct get_json_object(features,'$.observed_date')) FROM {T} WHERE {LAG}>30 GROUP BY 1,2"))
CUT=int(os.environ.get("CUT","14"))
print("-- observed calls with lag in (cut-?, 30]:",q(f"SELECT count(*) FROM {T} WHERE input_kind='observed' AND {LAG}>{CUT} AND {LAG}<=30"))
V="workspace.dev_app.v_ui_backtest"
rows=[dict(zip(["target_date","action","input_kind","close","lag"],r)) for r in q(f"SELECT cast(v.target_date as string), v.action, v.input_kind, v.close, datediff(v.target_date, to_date(get_json_object(b.features,'$.observed_date'))) FROM {V} v JOIN {T} b ON b.target_date=v.target_date AND b.backtest_run_id=v.backtest_run_id WHERE v.backtest_run_id='h0:threshold_wf:1'")]
for r in rows:
    r["close"]=float(r["close"]) if r["close"] is not None else None
    r["lag"]=int(r["lag"]) if r["lag"] is not None else None
from ws_ui import measure
print("rows",len(rows))
def drop(rs):
    # pair adjacent sessions first (measure._moves does), then blank stale trades to hold so they leave the trade count but not the day pairing
    return [dict(r,action="hold") if (r["input_kind"]=="observed" and r["lag"] is not None and r["lag"]>CUT) else r for r in rs]
for name,sl in (("whole run",rows),("2007-on",[r for r in rows if r["target_date"]>="2007-01-01"]),("1991-2006",[r for r in rows if r["target_date"]<"2007-01-01"])):
    print(f"== {name}, observed calls older than {CUT} days dropped")
    print(json.dumps(measure.summary(drop(sl)),indent=1))
