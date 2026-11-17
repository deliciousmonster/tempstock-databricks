WITH s AS (SELECT timestamp'2026-11-18 14:30:00' AS as_of, date'2026-11-18' AS target_date, 'buy' AS action),
     r AS (SELECT timestamp'2026-11-18 14:30:00' AS as_of, date'2026-11-18' AS target_date, 'hold' AS action WHERE 1 = 0)
SELECT coalesce(s.as_of, r.as_of) AS as_of, CASE WHEN r.as_of IS NULL THEN 'signal_only' ELSE 'agent' END AS source, coalesce(r.action, s.action) AS shown_action
FROM s FULL OUTER JOIN r ON r.as_of = s.as_of AND r.target_date = s.target_date
