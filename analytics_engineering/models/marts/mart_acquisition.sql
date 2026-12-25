-- Acquisition Channel & Device Performance mart.
-- Grain: one row per channel_group x device_category.

WITH sessions AS (
    SELECT * FROM {{ ref('fct_sessions') }}
)

SELECT
    channel_group,
    device_category,
    COUNT(DISTINCT user_pseudo_id) AS users,
    COUNT(*) AS sessions,
    SUM(CASE WHEN is_engaged_session THEN 1 ELSE 0 END) AS engaged_sessions,
    SUM(CASE WHEN has_view_item THEN 1 ELSE 0 END) AS view_item_sessions,
    SUM(CASE WHEN has_add_to_cart THEN 1 ELSE 0 END) AS add_to_cart_sessions,
    SUM(CASE WHEN has_begin_checkout THEN 1 ELSE 0 END) AS begin_checkout_sessions,
    SUM(CASE WHEN has_purchase THEN 1 ELSE 0 END) AS converting_sessions,
    SUM(purchase_events) AS orders,
    ROUND(SUM(session_revenue_usd), 2) AS revenue_usd,
    {{ safe_divide('SUM(CASE WHEN is_engaged_session THEN 1 ELSE 0 END)', 'COUNT(*)', 6) }} AS engagement_rate,
    {{ safe_divide('SUM(CASE WHEN has_purchase THEN 1 ELSE 0 END)', 'COUNT(*)', 6) }} AS session_conversion_rate,
    {{ safe_divide('SUM(session_revenue_usd)', 'SUM(purchase_events)', 2) }} AS aov_usd,
    {{ safe_divide('SUM(session_revenue_usd)', 'COUNT(DISTINCT user_pseudo_id)', 4) }} AS revenue_per_user_usd,
    {{ safe_divide('SUM(session_revenue_usd)', 'SUM(SUM(session_revenue_usd)) OVER ()', 6) }} AS revenue_share
FROM sessions
GROUP BY channel_group, device_category
ORDER BY revenue_usd DESC, sessions DESC
