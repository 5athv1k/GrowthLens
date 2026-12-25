-- =============================================================================
-- 04_exploratory_analysis.sql
-- Purpose: Exploratory SQL queries across event mix, device, geography,
--          acquisition channels, and UNNESTed product categories.
-- Dialect: DuckDB SQL (BigQuery uses CROSS JOIN UNNEST(items) AS item)
-- =============================================================================

-- 1. Event Frequency & User Reach Distribution
SELECT
    event_name,
    COUNT(*) AS event_count,
    COUNT(DISTINCT user_pseudo_id) AS distinct_users,
    ROUND(
        100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0),
        3
    ) AS event_share_pct,
    ROUND(
        CAST(COUNT(*) AS DOUBLE)
        / NULLIF(COUNT(DISTINCT user_pseudo_id), 0),
        2
    ) AS events_per_user
FROM raw_ga4_events
GROUP BY event_name
ORDER BY event_count DESC;

-- 2. Device Category Breakdown (Sessions, Purchasers, Revenue)
WITH sess_dev AS (
    SELECT
        user_pseudo_id,
        event_name,
        COALESCE(NULLIF(TRIM(device.category), ''), 'unknown')
            AS device_category,
        COALESCE(ecommerce.purchase_revenue_in_usd, 0.0) AS rev_usd,
        LIST_EXTRACT(
            LIST_FILTER(event_params, lambda x: x.key = 'ga_session_id'), 1
        ).value.int_value AS ga_session_id
    FROM raw_ga4_events
)

SELECT
    device_category,
    COUNT(DISTINCT user_pseudo_id) AS users,
    COUNT(DISTINCT user_pseudo_id || '_' || CAST(ga_session_id AS VARCHAR))
        AS sessions,
    SUM(CASE WHEN event_name = 'purchase' THEN 1 ELSE 0 END) AS orders,
    ROUND(
        SUM(CASE WHEN event_name = 'purchase' THEN rev_usd ELSE 0.0 END),
        2
    ) AS revenue_usd
FROM sess_dev
GROUP BY device_category
ORDER BY revenue_usd DESC;

-- 3. Top 15 Countries by Users & Revenue
SELECT
    COALESCE(NULLIF(TRIM(geo.country), ''), 'Unknown') AS country,
    COUNT(DISTINCT user_pseudo_id) AS users,
    SUM(CASE WHEN event_name = 'purchase' THEN 1 ELSE 0 END) AS orders,
    ROUND(
        SUM(
            CASE
                WHEN event_name = 'purchase'
                    THEN COALESCE(ecommerce.purchase_revenue_in_usd, 0.0)
                ELSE 0.0
            END
        ),
        2
    ) AS revenue_usd
FROM raw_ga4_events
GROUP BY geo.country
ORDER BY users DESC
LIMIT 15;

-- 4. Top 15 Product Categories via native UNNEST(items)
WITH unnested_items AS (
    SELECT
        event_name,
        UNNEST(items) AS item
    FROM raw_ga4_events
    WHERE LEN(items) > 0
)

SELECT
    COALESCE(NULLIF(TRIM(item.item_category), ''), '(not set)')
        AS item_category,
    SUM(CASE WHEN event_name = 'view_item' THEN 1 ELSE 0 END) AS item_views,
    SUM(CASE WHEN event_name = 'add_to_cart' THEN 1 ELSE 0 END)
        AS add_to_carts,
    SUM(CASE WHEN event_name = 'purchase' THEN COALESCE(item.quantity, 0) END)
        AS units_sold,
    ROUND(
        SUM(
            CASE
                WHEN event_name = 'purchase'
                    THEN COALESCE(item.item_revenue_in_usd, 0.0)
                ELSE 0.0
            END
        ),
        2
    ) AS item_revenue_usd
FROM unnested_items
GROUP BY item.item_category
ORDER BY item_revenue_usd DESC
LIMIT 15;
