-- Acquisition channel dimension.
-- Grain: one row per unique channel_key (first_touch_source x first_touch_medium).

WITH sessions AS (
    SELECT
        channel_key,
        channel_group,
        first_touch_source,
        first_touch_medium,
        user_pseudo_id,
        session_key,
        has_purchase,
        session_revenue_usd
    FROM {{ ref('int_ga4_sessions') }}
)

SELECT
    channel_key,
    channel_group,
    first_touch_source,
    first_touch_medium,
    COUNT(DISTINCT user_pseudo_id) AS total_users,
    COUNT(*) AS total_sessions,
    SUM(CASE WHEN has_purchase THEN 1 ELSE 0 END) AS converting_sessions,
    ROUND(SUM(session_revenue_usd), 2) AS total_revenue_usd
FROM sessions
GROUP BY
    channel_key,
    channel_group,
    first_touch_source,
    first_touch_medium
ORDER BY total_sessions DESC
