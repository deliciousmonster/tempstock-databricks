import mlflow, time
mlflow.set_tracking_uri("databricks://weather-signal")
e = mlflow.set_experiment("/Shared/review_ui_r1_exp")
print("experiment_id", e.experiment_id)
with mlflow.start_span("hourly_run") as s:
    s.set_attributes({"run_id": "r1"})
    print("span.span_id", s.span_id, "| span.trace_id", s.trace_id, "| request_id", getattr(s,"request_id",None))
mlflow.flush_trace_async_logging() if hasattr(mlflow,"flush_trace_async_logging") else None
time.sleep(3)
tid = s.trace_id
t = mlflow.get_trace(tid); print("get_trace by trace_id:", t is not None)
try:
    t2 = mlflow.get_trace(s.span_id); print("get_trace by span_id:", t2 is not None)
except Exception as ex: print("get_trace by span_id: error", type(ex).__name__, str(ex)[:120])
