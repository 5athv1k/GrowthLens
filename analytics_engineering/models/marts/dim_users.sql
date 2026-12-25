-- User dimension (pseudonymous visitors).
-- Grain: one row per user_pseudo_id (270,154 rows).

WITH users AS (
    SELECT * FROM {{ ref('int_ga4_user_summary') }}
)

SELECT
    user_pseudo_id,
    first_observed_date,
    last_observed_date,
    cohort_week,
    cohort_month,
    first_observed_ts_utc,
    last_observed_ts_utc,
    device_category,
    device_os,
    geo_country,
    geo_continent,
    first_touch_source,
    first_touch_medium,
    first_touch_campaign,
    channel_group,
    channel_key,
    platform,
    total_sessions,
    engaged_sessions,
    total_events,
    total_page_views,
    total_view_item_events,
    total_add_to_cart_events,
    total_begin_checkout_events,
    total_purchase_events,
    total_transactions,
    total_observed_revenue_usd,
    total_engagement_time_msec,
    active_days,
    recency_days,
    observed_lifespan_days,
    is_purchaser,
    is_repeat_purchaser,
    minutes_view_to_purchase
FROM users
