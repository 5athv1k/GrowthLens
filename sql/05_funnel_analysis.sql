-- =============================================================================
-- 05_funnel_analysis.sql
-- Purpose: Chronologically ordered e-commerce conversion funnel at BOTH
--          session-level and user-level, overall and segmented by device.
-- Steps:   visit -> view_item -> add_to_cart -> begin_checkout -> purchase
-- Dialect: DuckDB SQL
-- =============================================================================

-- 1. Session-Level Sequential Funnel (Overall)
WITH events_base AS (
    SELECT
        user_pseudo_id,
        event_name,
        event_timestamp AS ts_micros,
        COALESCE(NULLIF(TRIM(device.category), ''), 'unknown')
            AS device_category,
        user_pseudo_id || '_' || COALESCE(
            CAST(
                LIST_EXTRACT(
                    LIST_FILTER(
                        event_params, lambda x: x.key = 'ga_session_id'
                    ),
                    1
                ).value.int_value AS VARCHAR
            ),
            'nosess'
        ) AS session_key
    FROM raw_ga4_events
),

sess_steps AS (
    SELECT
        session_key,
        ARG_MIN(device_category, ts_micros) AS device_category,
        MIN(CASE WHEN event_name = 'view_item' THEN ts_micros END) AS t_view,
        MIN(CASE WHEN event_name = 'add_to_cart' THEN ts_micros END) AS t_cart,
        MIN(CASE WHEN event_name = 'begin_checkout' THEN ts_micros END)
            AS t_checkout,
        MIN(CASE WHEN event_name = 'purchase' THEN ts_micros END) AS t_purchase
    FROM events_base
    GROUP BY session_key
),

sess_flags AS (
    SELECT
        device_category,
        1 AS s1_visit,
        CASE WHEN t_view IS NOT NULL THEN 1 ELSE 0 END AS s2_view,
        CASE
            WHEN t_view IS NOT NULL AND t_cart >= t_view THEN 1
            ELSE 0
        END AS s3_cart,
        CASE
            WHEN
                t_view IS NOT NULL
                AND t_cart >= t_view
                AND t_checkout >= t_cart
                THEN 1
            ELSE 0
        END AS s4_checkout,
        CASE
            WHEN
                t_view IS NOT NULL
                AND t_cart >= t_view
                AND t_checkout >= t_cart
                AND t_purchase >= t_checkout
                THEN 1
            ELSE 0
        END AS s5_purchase
    FROM sess_steps
)

SELECT
    'overall' AS segment,
    SUM(s1_visit) AS sessions_visit,
    SUM(s2_view) AS sessions_view_item,
    SUM(s3_cart) AS sessions_add_to_cart,
    SUM(s4_checkout) AS sessions_begin_checkout,
    SUM(s5_purchase) AS sessions_purchase,
    ROUND(100.0 * SUM(s2_view) / NULLIF(SUM(s1_visit), 0), 2)
        AS visit_to_view_pct,
    ROUND(100.0 * SUM(s3_cart) / NULLIF(SUM(s2_view), 0), 2)
        AS view_to_cart_pct,
    ROUND(100.0 * SUM(s4_checkout) / NULLIF(SUM(s3_cart), 0), 2)
        AS cart_to_checkout_pct,
    ROUND(100.0 * SUM(s5_purchase) / NULLIF(SUM(s4_checkout), 0), 2)
        AS checkout_to_purchase_pct,
    ROUND(100.0 * SUM(s5_purchase) / NULLIF(SUM(s1_visit), 0), 3)
        AS overall_cvr_pct
FROM sess_flags
UNION ALL
SELECT
    device_category AS segment,
    SUM(s1_visit) AS sessions_visit,
    SUM(s2_view) AS sessions_view_item,
    SUM(s3_cart) AS sessions_add_to_cart,
    SUM(s4_checkout) AS sessions_begin_checkout,
    SUM(s5_purchase) AS sessions_purchase,
    ROUND(100.0 * SUM(s2_view) / NULLIF(SUM(s1_visit), 0), 2)
        AS visit_to_view_pct,
    ROUND(100.0 * SUM(s3_cart) / NULLIF(SUM(s2_view), 0), 2)
        AS view_to_cart_pct,
    ROUND(100.0 * SUM(s4_checkout) / NULLIF(SUM(s3_cart), 0), 2)
        AS cart_to_checkout_pct,
    ROUND(100.0 * SUM(s5_purchase) / NULLIF(SUM(s4_checkout), 0), 2)
        AS checkout_to_purchase_pct,
    ROUND(100.0 * SUM(s5_purchase) / NULLIF(SUM(s1_visit), 0), 3)
        AS overall_cvr_pct
FROM sess_flags
GROUP BY device_category
ORDER BY sessions_visit DESC;

-- 2. User-Level Journey Duration (view_item to purchase, in minutes)
WITH user_ts AS (
    SELECT
        user_pseudo_id,
        MIN(CASE WHEN event_name = 'view_item' THEN event_timestamp END)
            AS first_view,
        MIN(CASE WHEN event_name = 'purchase' THEN event_timestamp END)
            AS first_purchase
    FROM raw_ga4_events
    GROUP BY user_pseudo_id
),

durations AS (
    SELECT (first_purchase - first_view) / 60000000.0 AS minutes_to_purchase
    FROM user_ts
    WHERE
        first_view IS NOT NULL
        AND first_purchase IS NOT NULL
        AND first_purchase >= first_view
)

SELECT
    COUNT(*) AS sequential_purchasers,
    ROUND(
        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY minutes_to_purchase),
        2
    ) AS p25_minutes,
    ROUND(
        PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY minutes_to_purchase),
        2
    ) AS median_minutes,
    ROUND(
        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY minutes_to_purchase),
        2
    ) AS p75_minutes,
    ROUND(
        PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY minutes_to_purchase),
        2
    ) AS p90_minutes
FROM durations;
