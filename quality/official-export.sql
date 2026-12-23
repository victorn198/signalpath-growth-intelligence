-- Read-only projection of Google GA4 source events, one output row per original event.
-- Do not unnest items at the outer level. Export this result to private Parquet.
-- Review the BigQuery dry run and explicit bytes limit before any remote execution.
SELECT PARSE_DATE('%Y%m%d',event_date) AS day,
       user_pseudo_id AS uid,
       (SELECT MAX(IF(key='ga_session_id',value.int_value,NULL)) FROM UNNEST(event_params)) AS sid,
       device.category AS device, geo.country AS country, event_name,
       ecommerce.transaction_id AS txn,
       ARRAY(SELECT AS STRUCT i.item_name AS name,i.item_category AS category,
                    i.quantity AS qty,i.item_revenue_in_usd AS usd FROM UNNEST(items) i) AS items
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
