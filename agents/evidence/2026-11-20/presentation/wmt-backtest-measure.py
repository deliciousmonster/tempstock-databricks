import json,subprocess,sys
sys.path.insert(0,"app")
sql="SELECT cast(target_date as string) target_date, action, input_kind, close FROM workspace.dev_app.v_ui_backtest"
json.dump({"warehouse_id":"5614ef5d495acf76","wait_timeout":"50s","statement":sql,"format":"JSON_ARRAY","disposition":"INLINE"},open("q3.json","w"))
out=subprocess.run(["databricks","--profile","weather-signal","api","post","/api/2.0/sql/statements","--json","@q3.json"],capture_output=True,text=True).stdout
d=json.loads(out); rows=[dict(zip(["target_date","action","input_kind","close"],r)) for r in d["result"]["data_array"]]
for r in rows: r["close"]=float(r["close"]) if r["close"] is not None else None
from ws_ui import measure
print(len(rows)); print(json.dumps(measure.summary(rows),indent=1))
