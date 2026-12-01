import urllib.request, json
urls = {
 "open-meteo forecast": "https://api.open-meteo.com/v1/forecast?latitude=40.71&longitude=-74.01&hourly=temperature_2m&forecast_days=1",
 "open-meteo archive": "https://archive-api.open-meteo.com/v1/archive?latitude=40.71&longitude=-74.01&start_date=2020-01-01&end_date=2020-01-02&daily=temperature_2m_mean",
 "yahoo chart": "https://query1.finance.yahoo.com/v8/finance/chart/CDW?range=5d&interval=1d",
 "anthropic api": "https://api.anthropic.com/v1/models",
}
out = {}
for k, u in urls.items():
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20)
        out[k] = f"HTTP {r.status}, {len(r.read())} bytes"
    except urllib.error.HTTPError as e:
        out[k] = f"HTTP {e.code} (reachable)"
    except Exception as e:
        out[k] = f"FAILED: {type(e).__name__}: {str(e)[:150]}"
print(json.dumps(out, indent=1))
dbutils.notebook.exit(json.dumps(out)) if "dbutils" in globals() else None
