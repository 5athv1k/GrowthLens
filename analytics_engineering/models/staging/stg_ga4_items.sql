-- Staging model for GA4 e-commerce item-level events via native UNNEST(items).
-- Grain: one row per (event, item) pair where items array is non-empty.
-- BigQuery equivalent: `FROM events_* CROSS JOIN UNNEST(items) AS item`.

WITH source AS (
    SELECT
        event_date,
        event_timestamp,
        event_name,
        user_pseudo_id,
        ecommerce.transaction_id AS transaction_id,
        device.category AS device_category,
        traffic_source.source AS first_touch_source,
        traffic_source.medium AS first_touch_medium,
        list_extract(list_filter(event_params, lambda x: x.key = 'ga_session_id'), 1).value.int_value AS ga_session_id,
        UNNEST(items) AS item
    FROM {{ source('growthlens_raw', 'raw_ga4_events') }}
    WHERE len(items) > 0
)

SELECT
    {{ event_date_to_date('event_date') }} AS event_date,
    CAST(event_date AS INTEGER) AS date_key,
    event_timestamp AS event_timestamp_micros,
    TO_TIMESTAMP(event_timestamp / 1000000.0) AS event_ts_utc,
    event_name,
    user_pseudo_id,
    user_pseudo_id || '_' || COALESCE(CAST(ga_session_id AS VARCHAR), 'nosess') AS session_key,
    transaction_id,
    COALESCE(NULLIF(TRIM(device_category), ''), 'unknown') AS device_category,
    {{ channel_grouping("COALESCE(NULLIF(TRIM(first_touch_source), ''), '(direct)')", "COALESCE(NULLIF(TRIM(first_touch_medium), ''), '(none)')") }} AS channel_group,
    NULLIF(TRIM(item.item_id), '') AS item_id,
    NULLIF(TRIM(item.item_name), '') AS item_name,
    NULLIF(TRIM(item.item_brand), '') AS item_brand,
    NULLIF(TRIM(item.item_variant), '') AS item_variant,
    COALESCE(NULLIF(TRIM(item.item_category), ''), '(not set)') AS item_category,
    NULLIF(TRIM(item.item_category2), '') AS item_category2,
    item.price_in_usd AS item_price_usd,
    COALESCE(item.quantity, 0) AS item_quantity,
    COALESCE(item.item_revenue_in_usd, 0.0) AS item_revenue_usd,
    NULLIF(TRIM(item.coupon), '') AS item_coupon,
    NULLIF(TRIM(item.promotion_name), '') AS promotion_name
FROM source
