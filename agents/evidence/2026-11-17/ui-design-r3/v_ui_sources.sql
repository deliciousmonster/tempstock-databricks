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
  SELECT max_by(details:update_progress.state::string, timestamp) AS state, max(timestamp) AS at
  FROM {ops}.pipeline_events
  WHERE event_type = 'update_progress' AND origin.update_id = (SELECT update_id FROM upd)),
per_exp AS (
  SELECT element_at(split(e.dataset, '[.]'), -1) AS dataset, e.name,
         sum(e.passed_records) AS passed, sum(e.failed_records) AS failed
  FROM {ops}.pipeline_events p,
       LATERAL explode(from_json(p.details:flow_progress.data_quality.expectations::string,
         'array<struct<name:string,dataset:string,passed_records:bigint,failed_records:bigint>>')) AS t(e)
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
FROM per_ds d CROSS JOIN upd_state u
