import json, subprocess, sys, time
G="workspace.dev_gold"; SI="workspace.dev_silver"; T="workspace.review_ui_r1_s"
def run(s, params=None):
    body={"warehouse_id":"5614ef5d495acf76","wait_timeout":"30s","on_wait_timeout":"CANCEL","statement":s}
    p=subprocess.run(["databricks","api","post","/api/2.0/sql/statements","--json",json.dumps(body)],capture_output=True,text=True)
    d=json.loads(p.stdout); st=d["status"]
    return st["state"], (st.get("error") or {}).get("message","")[:300], d.get("result",{}).get("data_array")
views = {
"v_ui_calls": f"""CREATE OR REPLACE VIEW {T}.v_ui_calls AS
WITH audit AS (SELECT as_of, target_date, max(problem) AS problem, max(copies) AS copies FROM {G}.v_recommendation_audit GROUP BY as_of, target_date)
SELECT coalesce(s.as_of, r.as_of) AS as_of, coalesce(s.target_date, r.target_date) AS target_date, coalesce(s.horizon_days, r.horizon_days) AS horizon_days,
 s.action AS signal_action, s.score, s.confidence AS signal_confidence, s.reasons, s.model_name, s.model_version, s.inputs_max_known_at,
 CAST(get_json_object(s.features, '$.forecast_anomaly_c') AS DOUBLE) AS forecast_anomaly_c,
 CAST(get_json_object(s.features, '$.forecast_known_at') AS TIMESTAMP) AS forecast_known_at,
 CAST(get_json_object(s.features, '$.last_close') AS DOUBLE) AS last_close,
 CAST(get_json_object(s.features, '$.cdw_ret_5d') AS DOUBLE) AS ret_5d,
 r.action AS agent_action, r.downgrade_reason, r.rationale, r.trace_id, r.llm_model_id, r.agent_version, r.written_at,
 CASE WHEN r.as_of IS NULL THEN 'signal_only' ELSE 'agent' END AS source,
 coalesce(r.action, s.action) AS shown_action,
 CASE WHEN a.copies > 1 THEN 'duplicate' ELSE a.problem END AS audit_problem
FROM {G}.signal s FULL OUTER JOIN {G}.recommendations r ON r.as_of = s.as_of AND r.target_date = s.target_date
LEFT JOIN audit a ON a.as_of = coalesce(s.as_of, r.as_of) AND a.target_date = coalesce(s.target_date, r.target_date)""",
"v_ui_outlook": f"""CREATE OR REPLACE VIEW {T}.v_ui_outlook AS SELECT c.*, (unix_timestamp(current_timestamp()) - unix_timestamp(c.as_of)) / 3600.0 AS hours_old
FROM {T}.v_ui_calls c WHERE c.as_of = (SELECT max(as_of) FROM {G}.signal)""",
"v_ui_status": f"""CREATE OR REPLACE VIEW {T}.v_ui_status AS SELECT (SELECT max(as_of) FROM {G}.signal) AS latest_signal_as_of,
 (SELECT max(as_of) FROM {G}.recommendations) AS latest_agent_as_of, g.open_incident, g.post_verified_as_of, g.tables AS guarded_tables,
 (SELECT count(*) FROM {G}.v_recommendation_audit) AS audit_problems,
 (SELECT max_by(outcome, started_at) FROM {G}.agent_runs) AS last_run_outcome, (SELECT max_by(route, started_at) FROM {G}.agent_runs) AS last_run_route,
 (SELECT max(finished_at) FROM {G}.agent_runs) AS last_run_finished_at, current_timestamp() AS read_at FROM {G}.v_guard_hold g""",
"v_ui_index": f"""CREATE OR REPLACE VIEW {T}.v_ui_index AS SELECT t.date, t.index_c, n.normal_c, t.index_c - n.normal_c AS anomaly_c, t.n_metros, p.close AS cdw_close, p.ret AS cdw_ret
FROM {G}.temp_index_daily t LEFT JOIN {G}.normals n ON n.day_of_year = dayofyear(t.date) LEFT JOIN {SI}.prices_daily p ON p.ticker = 'CDW' AND p.trade_date = t.date""",
"v_ui_agent_runs": f"""CREATE OR REPLACE VIEW {T}.v_ui_agent_runs AS SELECT run_id, as_of, started_at, finished_at, route, outcome, detail, (unix_timestamp(finished_at) - unix_timestamp(started_at)) AS duration_s FROM {G}.agent_runs""",
}
for k,v in views.items(): print(k, *run(v)[:2])
qs = {
"calls_sample": f"SELECT as_of,target_date,horizon_days,source,shown_action,audit_problem,trace_id FROM {T}.v_ui_calls ORDER BY as_of, target_date",
"outlook": f"SELECT horizon_days, target_date, source, hours_old FROM {T}.v_ui_outlook ORDER BY horizon_days",
"status": f"SELECT * FROM {T}.v_ui_status",
"firmed1": f"SELECT target_date, horizon_days, max_by(shown_action, as_of) AS action FROM {T}.v_ui_calls WHERE target_date >= current_date() - 30 GROUP BY ALL",
"firmed2": f"SELECT count_if(a6 <> a0) AS changed, count(*) AS dates FROM (SELECT target_date, max_by(shown_action, as_of) FILTER (WHERE horizon_days = 6) AS a6, max_by(shown_action, as_of) FILTER (WHERE horizon_days = 0) AS a0 FROM {T}.v_ui_calls GROUP BY target_date) WHERE a6 IS NOT NULL AND a0 IS NOT NULL",
"hist": f"SELECT target_date, shown_action, source, audit_problem, last_close FROM {T}.v_ui_calls WHERE horizon_days = 0 QUALIFY row_number() OVER (PARTITION BY target_date ORDER BY as_of DESC) = 1",
"audit_page": f"SELECT as_of, target_date, signal_action, agent_action, audit_problem FROM {T}.v_ui_calls WHERE audit_problem IS NOT NULL",
"runs": f"SELECT percentile(duration_s, 0.5) AS p50, max(duration_s) AS max_s FROM {T}.v_ui_agent_runs",
"dup_audit": f"SELECT as_of, target_date, signal_action, scored_action, copies, problem FROM {G}.v_recommendation_audit",
"recs": f"SELECT as_of,target_date,horizon_days,signal_action,action,trace_id FROM {G}.recommendations",
"sig_horizon": f"SELECT horizon_days, count(*), min(date(as_of)), min(target_date) FROM {G}.signal GROUP BY horizon_days ORDER BY 1",
}
for k,q in qs.items(): print("--",k, run(q))
