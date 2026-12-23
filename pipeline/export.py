"""Export cleaned user-event and purchased-item facts, preserving independent grains."""

from __future__ import annotations

from pathlib import Path


def export_marts(con, out: Path):
    con.execute(
        """COPY (WITH session_events AS (
        SELECT event_date::DATE AS event_date, user_id, session_id,
               coalesce(marketing_channel,'Unknown') AS channel, coalesce(device,'Unknown') AS device,
               coalesce(country,'Unknown') AS country, count(*) AS events,
               max(is_purchase::INTEGER) AS purchased, count(DISTINCT transaction_id) FILTER(WHERE is_purchase) AS purchases
        FROM events GROUP BY 1,2,3,4,5,6
      ), session_revenue AS (
        SELECT event_date::DATE AS event_date,user_id,session_id,
               coalesce(marketing_channel,'Unknown') AS channel,coalesce(device,'Unknown') AS device,
               coalesce(country,'Unknown') AS country,sum(item_revenue) FILTER(WHERE is_purchase) AS revenue
        FROM products GROUP BY 1,2,3,4,5,6
      ) SELECT s.*, coalesce(r.revenue,0) AS revenue FROM session_events s LEFT JOIN session_revenue r USING(event_date,user_id,session_id,channel,device,country)
    ) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)""",
        [str(out / "mart_growth_sessions.parquet")],
    )
    con.execute(
        """COPY (
        SELECT event_date::DATE AS event_date,
               coalesce(product_type,'Unknown') AS product_type,
               coalesce(item_name,'Unknown') AS item_name,
               coalesce(marketing_channel,'Unknown') AS channel,
               coalesce(device,'Unknown') AS device,
               coalesce(country,'Unknown') AS country,
               round(sum(item_revenue),2) AS revenue,
               sum(quantity)::DOUBLE AS units,
               count(DISTINCT transaction_id)::DOUBLE AS orders
        FROM products WHERE is_purchase
        GROUP BY 1,2,3,4,5,6
    ) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)""",
        [str(out / "mart_growth_products.parquet")],
    )
