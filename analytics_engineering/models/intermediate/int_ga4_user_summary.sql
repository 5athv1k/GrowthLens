-- Intermediate user-level summary built from int_ga4_sessions.
-- Grain: one row per user_pseudo_id (270,154 rows).

WITH sessions AS (
    SELECT * FROM {{ ref('int_ga4_sessions') }}
),

user_agg AS (
    SELECT
        user_pseudo_id,
        MIN(session_date) AS first_observed_date,
        MAX(session_date) AS last_observed_date,
        MIN(session_start_ts_utc) AS first_observed_ts_utc,
        MAX(session_end_ts_utc) AS last_observed_ts_utc,
        COUNT(*) AS total_sessions,
        SUM(CASE WHEN is_engaged_session THEN 1 ELSE 0 END) AS engaged_sessions,
        SUM(events_count) AS total_events,
        SUM(page_views) AS total_page_views,
        SUM(view_item_events) AS total_view_item_events,
        SUM(add_to_cart_events) AS total_add_to_cart_events,
        SUM(begin_checkout_events) AS total_begin_checkout_events,
        SUM(purchase_events) AS total_purchase_events,
        SUM(transaction_count) AS total_transactions,
        ROUND(SUM(session_revenue_usd), 2) AS total_observed_revenue_usd,
        SUM(total_engagement_time_msec) AS total_engagement_time_msec,
        COUNT(DISTINCT session_date) AS active_days,
        MIN(CASE WHEN has_view_item THEN first_view_item_micros END) AS first_view_item_micros,
        MIN(CASE WHEN has_add_to_cart THEN first_add_to_cart_micros END) AS first_add_to_cart_micros,
        MIN(CASE WHEN has_begin_checkout THEN first_begin_checkout_micros END) AS first_begin_checkout_micros,
        MIN(CASE WHEN has_purchase THEN first_purchase_micros END) AS first_purchase_micros,
        ARG_MIN(device_category, session_start_micros_proxy) AS device_category,
        ARG_MIN(device_os, session_start_micros_proxy) AS device_os,
        ARG_MIN(geo_country, session_start_micros_proxy) AS geo_country,
        ARG_MIN(geo_continent, session_start_micros_proxy) AS geo_continent,
        ARG_MIN(first_touch_source, session_start_micros_proxy) AS first_touch_source,
        ARG_MIN(first_touch_medium, session_start_micros_proxy) AS first_touch_medium,
        ARG_MIN(first_touch_campaign, session_start_micros_proxy) AS first_touch_campaign,
        ARG_MIN(channel_group, session_start_micros_proxy) AS channel_group,
        ARG_MIN(channel_key, session_start_micros_proxy) AS channel_key,
        ARG_MIN(platform, session_start_micros_proxy) AS platform
    FROM (
        SELECT
            *,
            EPOCH_US(session_start_ts_utc) AS session_start_micros_proxy
        FROM sessions
    ) AS s
    GROUP BY user_pseudo_id
)

SELECT
    *,
    DATE_TRUNC('week', first_observed_date)::DATE AS cohort_week,
    DATE_TRUNC('month', first_observed_date)::DATE AS cohort_month,
    total_purchase_events > 0 AS is_purchaser,
    total_purchase_events >= 2 AS is_repeat_purchaser,
    DATEDIFF('day', last_observed_date, CAST('{{ var("ga4_end_date") }}' AS DATE)) AS recency_days,
    DATEDIFF('day', first_observed_date, last_observed_date) AS observed_lifespan_days,
    CASE
        WHEN first_purchase_micros IS NOT NULL
            AND first_view_item_micros IS NOT NULL
            AND first_purchase_micros >= first_view_item_micros
            THEN ROUND((first_purchase_micros - first_view_item_micros) / 60000000.0, 2)
        ELSE NULL
    END AS minutes_view_to_purchase
FROM user_agg
