-- =============================================================================
-- 02_data_cleaning.sql
-- Purpose: Demonstrate reproducible SQL cleaning, type standardization,
--          nested struct/array extraction, and deduplication patterns on GA4.
-- Dialect: DuckDB SQL (BigQuery equivalent uses PARSE_DATE, TIMESTAMP_MICROS,
--          and scalar UNNEST subqueries — see sql/bigquery_reference.sql)
-- Note:    Productionized in dbt as stg_ga4_events / fct_transactions.
-- =============================================================================

-- 1. Extract flattened event-level fields without row explosion
--    Performance note: list_filter avoids multiplying rows by ~15-20x
--    compared to CROSS JOIN UNNEST(event_params).
WITH extracted AS (
    SELECT
        event_name,
        user_pseudo_id,
        ecommerce.transaction_id,
        event_timestamp AS event_ts_micros,
        CAST(STRPTIME(event_date, '%Y%m%d') AS DATE) AS event_date,
        TO_TIMESTAMP(event_timestamp / 1000000.0) AS event_ts_utc,
        COALESCE(NULLIF(TRIM(device.category), ''), 'unknown')
            AS device_category,
        COALESCE(NULLIF(TRIM(geo.country), ''), 'Unknown') AS geo_country,
        COALESCE(NULLIF(TRIM(traffic_source.source), ''), '(direct)')
            AS first_touch_source,
        COALESCE(NULLIF(TRIM(traffic_source.medium), ''), '(none)')
            AS first_touch_medium,
        COALESCE(ecommerce.purchase_revenue_in_usd, 0.0)
            AS purchase_revenue_usd,
        LIST_EXTRACT(
            LIST_FILTER(event_params, lambda x: x.key = 'ga_session_id'), 1
        ).value.int_value AS ga_session_id,
        LIST_EXTRACT(
            LIST_FILTER(event_params, lambda x: x.key = 'ga_session_number'), 1
        ).value.int_value AS ga_session_number
    FROM raw_ga4_events
),

-- 2. Deduplicate purchase events on transaction_id keeping earliest event
deduped_purchases AS (
    SELECT
        transaction_id,
        event_date,
        event_ts_utc,
        user_pseudo_id,
        ga_session_id,
        device_category,
        geo_country,
        first_touch_source,
        first_touch_medium,
        purchase_revenue_usd,
        ROW_NUMBER() OVER (
            PARTITION BY transaction_id
            ORDER BY event_ts_micros ASC
        ) AS rn
    FROM extracted
    WHERE
        event_name = 'purchase'
        AND transaction_id IS NOT NULL
        AND TRIM(transaction_id) NOT IN ('', '(not set)')
)

SELECT
    COUNT(*) AS total_purchase_rows,
    SUM(CASE WHEN rn = 1 THEN 1 ELSE 0 END) AS unique_transactions,
    SUM(CASE WHEN rn > 1 THEN 1 ELSE 0 END) AS duplicate_txn_rows,
    ROUND(SUM(CASE WHEN rn = 1 THEN purchase_revenue_usd ELSE 0 END), 2)
        AS deduped_revenue_usd
FROM deduped_purchases;
