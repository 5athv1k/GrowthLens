-- =============================================================================
-- 07_retention_analysis.sql
-- Purpose: Repeat-visit behavior, repeat-purchase frequency, and
--          inter-purchase time distribution (using LAG window functions).
-- Dialect: DuckDB SQL
-- =============================================================================

-- 1. User Purchase Frequency & Revenue Concentration
WITH user_orders AS (
    SELECT
        user_pseudo_id,
        COUNT(*) AS purchase_count,
        ROUND(
            SUM(COALESCE(ecommerce.purchase_revenue_in_usd, 0.0)),
            2
        ) AS total_revenue_usd
    FROM raw_ga4_events
    WHERE event_name = 'purchase'
    GROUP BY user_pseudo_id
),

freq_buckets AS (
    SELECT
        total_revenue_usd,
        CASE
            WHEN purchase_count = 1 THEN '1_order'
            WHEN purchase_count = 2 THEN '2_orders'
            WHEN purchase_count = 3 THEN '3_orders'
            ELSE '4_plus_orders'
        END AS order_bucket
    FROM user_orders
)

SELECT
    order_bucket,
    COUNT(*) AS purchaser_count,
    ROUND(
        100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0),
        2
    ) AS purchaser_share_pct,
    ROUND(SUM(total_revenue_usd), 2) AS bucket_revenue_usd,
    ROUND(
        100.0 * SUM(total_revenue_usd)
        / NULLIF(SUM(SUM(total_revenue_usd)) OVER (), 0),
        2
    ) AS revenue_share_pct
FROM freq_buckets
GROUP BY order_bucket
ORDER BY order_bucket;

-- 2. Inter-Purchase Time Distribution (days between consecutive orders)
WITH ordered_purchases AS (
    SELECT
        user_pseudo_id,
        event_timestamp,
        LAG(event_timestamp) OVER (
            PARTITION BY user_pseudo_id
            ORDER BY event_timestamp ASC
        ) AS prev_purchase_ts
    FROM raw_ga4_events
    WHERE event_name = 'purchase'
),

gaps AS (
    SELECT (event_timestamp - prev_purchase_ts) / 86400000000.0 AS days_between
    FROM ordered_purchases
    WHERE prev_purchase_ts IS NOT NULL
)

SELECT
    COUNT(*) AS repeat_order_intervals,
    ROUND(AVG(days_between), 2) AS avg_days_between_orders,
    ROUND(
        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY days_between),
        2
    ) AS p25_days,
    ROUND(
        PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY days_between),
        2
    ) AS median_days,
    ROUND(
        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY days_between),
        2
    ) AS p75_days,
    ROUND(
        PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY days_between),
        2
    ) AS p90_days
FROM gaps;
