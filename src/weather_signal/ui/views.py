"""The `gold.v_ui_*` views and `gold.fn_ui_*` functions every UI surface reads (plan, "The views").

`selects(n)` returns each view's body so the spark tests can build it over fixtures; `statements(n)`
is what `setup` runs. JSON fields are read with `get_json_object`, which local Spark also parses.
"""

from __future__ import annotations

from weather_signal.config import Names

VIEWS = (
    "v_ui_calls",
    "v_ui_outlook",
    "v_ui_status",
    "v_ui_index",
    "v_ui_agent_runs",
    "v_ui_sources",
)

# Read by the App alone; the agent's gate, Genie and the snapshot keep to VIEWS.
BACKTEST_VIEW = "v_ui_backtest"

CALL_COLUMNS = (
    "as_of TIMESTAMP, target_date DATE, horizon_days INT, signal_action STRING, "
    "signal_confidence DOUBLE, forecast_anomaly_c DOUBLE, last_close DOUBLE, agent_action STRING, "
    "shown_action STRING, downgrade_reason STRING, rationale STRING, audit_problem STRING, "
    "run_outcome STRING, written_at TIMESTAMP, source STRING"
)
CALL_SELECT = (
    "as_of, target_date, horizon_days, signal_action, signal_confidence, forecast_anomaly_c, "
    "last_close, agent_action, shown_action, downgrade_reason, rationale, audit_problem, "
    "run_outcome, written_at, source"
)


def _calls(n: Names) -> str:
    gold = n.schema("gold")
    return f"""
WITH audit AS (
  SELECT as_of, target_date,
         concat_ws(',', array_sort(array_distinct(flatten(array(
           collect_set(problem),
           IF(max(copies) > 1, array('duplicate'), CAST(array() AS ARRAY<STRING>))))))) AS problems
  FROM {gold}.v_recommendation_audit GROUP BY as_of, target_date),
runs AS (
  SELECT as_of, max_by(outcome, started_at) AS run_outcome FROM {gold}.agent_runs GROUP BY as_of)
SELECT coalesce(s.as_of, r.as_of) AS as_of,
       coalesce(s.target_date, r.target_date) AS target_date,
       coalesce(s.horizon_days, r.horizon_days) AS horizon_days,
       s.action AS signal_action, s.score, s.confidence AS signal_confidence, s.reasons,
       s.model_name, s.model_version, s.inputs_max_known_at,
       CAST(get_json_object(s.features, '$.forecast_anomaly_c') AS DOUBLE) AS forecast_anomaly_c,
       CAST(get_json_object(s.features, '$.forecast_known_at') AS TIMESTAMP) AS forecast_known_at,
       CAST(get_json_object(s.features, '$.last_close') AS DOUBLE) AS last_close,
       CAST(get_json_object(s.features, '$.cdw_ret_5d') AS DOUBLE) AS ret_5d,
       r.action AS agent_action, r.downgrade_reason, r.rationale, r.trace_id,
       r.llm_model_id, r.agent_version, r.written_at,
       CASE WHEN r.as_of IS NULL THEN 'signal_only' ELSE 'agent' END AS source,
       r.action AS shown_action,
       nullif(a.problems, '') AS audit_problem,
       u.run_outcome
FROM {gold}.signal s
FULL OUTER JOIN {gold}.recommendations r ON r.as_of = s.as_of AND r.target_date = s.target_date
LEFT JOIN audit a ON a.as_of = coalesce(s.as_of, r.as_of)
  AND a.target_date = coalesce(s.target_date, r.target_date)
LEFT JOIN runs u ON u.as_of = coalesce(s.as_of, r.as_of)"""


def _outlook(n: Names) -> str:
    gold = n.schema("gold")
    return (
        f"SELECT c.* FROM {gold}.v_ui_calls c "
        f"WHERE c.as_of = (SELECT max(as_of) FROM {gold}.signal)"
    )


def _status(n: Names) -> str:
    gold = n.schema("gold")
    return f"""
SELECT (SELECT max(as_of) FROM {gold}.signal) AS latest_signal_as_of,
       (SELECT max(as_of) FROM {gold}.recommendations) AS latest_agent_as_of,
       g.open_incident, g.post_verified_as_of, g.tables AS guarded_tables,
       (SELECT count(*) FROM {gold}.v_recommendation_audit) AS audit_problems,
       (SELECT max_by(outcome, started_at) FROM {gold}.agent_runs) AS last_run_outcome,
       (SELECT max_by(route, started_at) FROM {gold}.agent_runs) AS last_run_route,
       (SELECT max(finished_at) FROM {gold}.agent_runs) AS last_run_finished_at,
       current_timestamp() AS read_at
FROM {gold}.v_guard_hold g"""


def _index(n: Names) -> str:
    # Review r4 M1: the spine is every index day and every CDW close, so neither side drops the other.
    gold, silver = n.schema("gold"), n.schema("silver")
    return f"""
WITH t AS (SELECT date, index_c, n_metros FROM {gold}.temp_index_daily),
p AS (SELECT trade_date AS date, close, ret FROM {silver}.prices_daily WHERE ticker = 'CDW')
SELECT coalesce(t.date, p.date) AS date, t.index_c, nm.normal_c,
       t.index_c - nm.normal_c AS anomaly_c, t.n_metros, p.close AS cdw_close, p.ret AS cdw_ret
FROM t FULL OUTER JOIN p ON p.date = t.date
LEFT JOIN {gold}.normals nm ON nm.day_of_year = dayofyear(coalesce(t.date, p.date))"""


def _agent_runs(n: Names) -> str:
    return (
        "SELECT run_id, as_of, started_at, finished_at, route, outcome, detail, "
        "(unix_timestamp(finished_at) - unix_timestamp(started_at)) AS duration_s "
        f"FROM {n.table('gold', 'agent_runs')}"
    )


def _sources(n: Names) -> str:
    gold, silver, bronze, ops = (n.schema(s) for s in ("gold", "silver", "bronze", "ops"))
    return f"""
WITH env AS (
  SELECT source, max(fetched_at) AS last_fetched_at,
         count_if(fetched_at > current_timestamp() - INTERVAL 24 HOURS) AS landed_24h,
         count_if(NOT coalesce(sha_ok, false) OR coalesce(http_status, 0) <> 200) AS bad_kept
  FROM {bronze}.raw_envelopes GROUP BY source),
fresh AS (
  SELECT 'silver' AS layer, 'forecast_hourly' AS dataset, max(known_at) AS at FROM {silver}.forecast_hourly
  UNION ALL SELECT 'silver', 'prices_daily', max(known_at) FROM {silver}.prices_daily
  UNION ALL SELECT 'gold', 'forecast_index', max(known_at) FROM {gold}.forecast_index
  UNION ALL SELECT 'gold', 'temp_index_daily', CAST(max(date) AS TIMESTAMP) FROM {gold}.temp_index_daily),
upd AS (
  SELECT max_by(origin.update_id, timestamp) AS update_id FROM {ops}.pipeline_events
  WHERE event_type = 'update_progress'),
upd_state AS (
  SELECT max_by(get_json_object(details, '$.update_progress.state'), timestamp) AS state,
         max(timestamp) AS at
  FROM {ops}.pipeline_events
  WHERE event_type = 'update_progress' AND origin.update_id = (SELECT update_id FROM upd)),
per_exp AS (
  SELECT element_at(split(e.dataset, '[.]'), -1) AS dataset, e.name,
         sum(e.passed_records) AS passed, sum(e.failed_records) AS failed
  FROM {ops}.pipeline_events p
  LATERAL VIEW explode(from_json(get_json_object(p.details, '$.flow_progress.data_quality.expectations'),
    'array<struct<name:string,dataset:string,passed_records:bigint,failed_records:bigint>>')) t AS e
  WHERE p.event_type = 'flow_progress' AND p.origin.update_id = (SELECT update_id FROM upd)
  GROUP BY 1, 2),
per_ds AS (
  SELECT dataset, max(passed + failed) AS rows_checked, sum(failed) AS violations,
         count(*) AS expectations FROM per_exp GROUP BY dataset)
SELECT 'source' AS kind, 'bronze' AS layer, source AS name, last_fetched_at AS at,
       landed_24h AS n, bad_kept AS n_bad, CAST(NULL AS STRING) AS state FROM env
UNION ALL SELECT 'fresh', layer, dataset, at, NULL, NULL, NULL FROM fresh
UNION ALL SELECT 'update', 'pipeline', 'last_update', at, NULL, NULL, state FROM upd_state
UNION ALL SELECT 'expectations', CASE WHEN d.dataset = 'raw_envelopes' THEN 'bronze' ELSE 'silver' END,
       d.dataset, u.at, d.rows_checked, d.violations, u.state
FROM per_ds d CROSS JOIN upd_state u"""


def backtest(n: Names) -> str:
    """Backtest rows with the session's close and that year's fit; `input_kind` says forecast, observed or none."""
    gold, silver = n.schema("gold"), n.schema("silver")
    return f"""
SELECT b.backtest_run_id, b.as_of, b.target_date, b.action, b.score, b.confidence, b.reasons,
       b.model_name, b.model_version, b.input_kind,
       CAST(get_json_object(b.features, '$.forecast_anomaly_c') AS DOUBLE) AS anomaly_c,
       CAST(get_json_object(b.features, '$.observed_date') AS DATE) AS observed_date,
       CAST(get_json_object(b.features, '$.model_coef') AS DOUBLE) AS model_coef,
       CAST(get_json_object(b.features, '$.model_threshold_c') AS DOUBLE) AS model_threshold_c,
       b.inputs_max_known_at, p.close AS cdw_close, b.created_at
FROM {gold}.signal_backtest b
LEFT JOIN {silver}.prices_daily p ON p.ticker = 'CDW' AND p.trade_date = b.target_date"""


def selects(n: Names) -> dict[str, str]:
    """Each view's body by name, in creation order (`v_ui_outlook` reads `v_ui_calls`)."""
    return {
        "v_ui_calls": _calls(n),
        "v_ui_outlook": _outlook(n),
        "v_ui_status": _status(n),
        "v_ui_index": _index(n),
        "v_ui_agent_runs": _agent_runs(n),
        "v_ui_sources": _sources(n),
    }


def functions(n: Names) -> list[str]:
    """The five UC functions the Claude beat reads; each is one SELECT over one view."""
    gold = n.schema("gold")
    return [
        f"CREATE OR REPLACE FUNCTION {gold}.fn_ui_outlook() RETURNS TABLE ({CALL_COLUMNS}) "
        "COMMENT 'The latest outlook: one row per target date. shown_action is the agent call; "
        "null means no agent call, and signal_action is the model signal, not a call.' "
        f"RETURN SELECT {CALL_SELECT} FROM {gold}.v_ui_outlook",
        f"CREATE OR REPLACE FUNCTION {gold}.fn_ui_calls(target_date DATE) "
        f"RETURNS TABLE ({CALL_COLUMNS}) "
        "COMMENT 'Every call made for one target date, each as_of and horizon.' "
        f"RETURN SELECT {CALL_SELECT} FROM {gold}.v_ui_calls c "
        "WHERE c.target_date = fn_ui_calls.target_date",
        f"CREATE OR REPLACE FUNCTION {gold}.fn_ui_runs(hours INT) RETURNS TABLE "
        "(run_id STRING, as_of TIMESTAMP, started_at TIMESTAMP, finished_at TIMESTAMP, "
        "route STRING, outcome STRING, detail STRING, duration_s BIGINT) "
        "COMMENT 'Agent runs started in the last N hours.' "
        f"RETURN SELECT * FROM {gold}.v_ui_agent_runs r "
        "WHERE r.started_at >= current_timestamp() - make_interval(0, 0, 0, 0, fn_ui_runs.hours)",
        f"CREATE OR REPLACE FUNCTION {gold}.fn_ui_sources() RETURNS TABLE "
        "(kind STRING, layer STRING, name STRING, at TIMESTAMP, n BIGINT, n_bad BIGINT, state STRING) "
        "COMMENT 'Sources, freshness and the last pipeline update with its expectations.' "
        f"RETURN SELECT * FROM {gold}.v_ui_sources",
        f"CREATE OR REPLACE FUNCTION {gold}.fn_ui_status() RETURNS TABLE "
        "(open_incident BOOLEAN, post_verified_as_of TIMESTAMP, guarded_tables BIGINT, "
        "read_at TIMESTAMP) "
        "COMMENT 'Guard inputs for the integrity rule; they are inputs, not the integrity state.' "
        "RETURN SELECT open_incident, post_verified_as_of, guarded_tables, read_at "
        f"FROM {gold}.v_ui_status",
    ]


def statements(n: Names) -> list[str]:
    gold = n.schema("gold")
    bodies = selects(n) | {BACKTEST_VIEW: backtest(n)}
    views = [f"CREATE OR REPLACE VIEW {gold}.{k} AS {v.strip()}" for k, v in bodies.items()]
    return views + functions(n)
