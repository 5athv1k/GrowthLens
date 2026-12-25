-- Deduplicated transaction-level fact table for GA4 purchase events.
-- Grain: one row per unique transaction_id (falls back to synthetic key if missing).

WITH purchases AS (
    SELECT
        COALESCE(
            NULLIF(TRIM(transaction_id), ''),
            'missing_txn_' || CAST(event_sk AS VARCHAR)
        ) AS transaction_key,
        transaction_id,
        has_valid_transaction_id,
        date_key,
        event_date AS transaction_date,
        event_ts_utc AS transaction_ts_utc,
        event_timestamp_micros,
        user_pseudo_id,
        session_key,
        channel_key,
        channel_group,
        first_touch_source,
        first_touch_medium,
        device_category,
        geo_country,
        platform,
        COALESCE(purchase_revenue_usd, 0.0) AS purchase_revenue_usd,
        COALESCE(total_item_quantity, 0) AS total_item_quantity,
        COALESCE(unique_items, 0) AS unique_items,
        COALESCE(shipping_value_usd, 0.0) AS shipping_value_usd,
        COALESCE(tax_value_usd, 0.0) AS tax_value_usd,
        COALESCE(refund_value_usd, 0.0) AS refund_value_usd,
        ROW_NUMBER() OVER (
            PARTITION BY COALESCE(
                NULLIF(TRIM(transaction_id), ''),
                'missing_txn_' || CAST(event_sk AS VARCHAR)
            )
            ORDER BY event_timestamp_micros ASC
        ) AS txn_row_num
    FROM {{ ref('stg_ga4_events') }}
    WHERE event_name = 'purchase'
)

SELECT
    transaction_key,
    transaction_id,
    has_valid_transaction_id,
    date_key,
    transaction_date,
    transaction_ts_utc,
    user_pseudo_id,
    session_key,
    channel_key,
    channel_group,
    first_touch_source,
    first_touch_medium,
    device_category,
    geo_country,
    platform,
    ROUND(purchase_revenue_usd, 2) AS purchase_revenue_usd,
    total_item_quantity,
    unique_items,
    ROUND(shipping_value_usd, 2) AS shipping_value_usd,
    ROUND(tax_value_usd, 2) AS tax_value_usd,
    ROUND(refund_value_usd, 2) AS refund_value_usd
FROM purchases
WHERE txn_row_num = 1
