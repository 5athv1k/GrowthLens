-- Event-level fact table.
-- Grain: one row per raw GA4 event (4,295,584 rows).

SELECT
    event_sk,
    date_key,
    event_date,
    event_ts_utc,
    event_timestamp_micros,
    event_name,
    user_pseudo_id,
    session_key,
    channel_key,
    channel_group,
    device_category,
    geo_country,
    platform,
    page_location,
    page_title,
    engagement_time_msec,
    is_session_engaged,
    transaction_id,
    purchase_revenue_usd,
    items_count
FROM {{ ref('stg_ga4_events') }}
