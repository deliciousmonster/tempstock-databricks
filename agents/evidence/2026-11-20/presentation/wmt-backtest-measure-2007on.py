import json,subprocess,sys
sys.path.insert(0,"app")
sql="SELECT cast(target_date as string) target_date, action, input_kind, close, backtest_run_id FROM workspace.dev_app.v_ui_backtest"
json.dump({"warehouse_id":"5614ef5d495acf76","wait_timeout":"50s","statement":sql},open("q5.json","w"))
out=subprocess.run(["databricks","--profile","weather-signal","api","post","/api/2.0/sql/statements","--json","@q5.json"],capture_output=True,text=True).stdout
d=json.loads(out); rows=[dict(zip(["target_date","action","input_kind","close","backtest_run_id"],r)) for r in d["result"]["data_array"]]
for r in rows: r["close"]=float(r["close"]) if r["close"] is not None else None
from ws_ui import measure
print("run ids:",{r["backtest_run_id"] for r in rows})
sl=[r for r in rows if r["target_date"]>="2007-01-01"]
print("rows from 2007-01-01:",len(sl))
print(json.dumps(measure.summary(sl),indent=1))
