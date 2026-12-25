-- sqlfluff:dialect:bigquery
-- =============================================================================
-- bigquery_reference.sql
-- Purpose: Reference BigQuery Standard SQL equivalents for GA4 BigQuery Export
--          extraction (bigquery-public-data.ga4_obfuscated_sample_ecommerce).
--          Documents nested RECORD/UNNEST patterns corresponding to the local
--          DuckDB analytical scripts (01_create_tables.sql - 10_business_kpis.sql).
-- Note:    READ-ONLY reference queries (do NOT run without dry-run estimation).
--          Date range: 2020-11-01 to 2021-01-31 (_TABLE_SUFFIX partitioning).
-- sqlfluff:dialect:bigquery
-- =============================================================================

-- 1. Extract flattened event-level grain with scalar UNNEST subqueries
--    Avoids row explosion from CROSS JOIN UNNEST(event_params).
SELECT
    PARSE_DATE('%Y%m%d', event_date) AS event_date,
    TIMESTAMP_MICROS(event_timestamp) AS event_ts_utc,
    event_timestamp,
    event_name,
    user_pseudo_id,
    TIMESTAMP_MICROS(user_first_touch_timestamp) AS first_touch_ts_utc,
    platform,
    device.category AS device_category,
    device.operating_system AS device_os,
    device.web_info.browser AS browser,
    geo.continent AS geo_continent,
    geo.country AS geo_country,
    geo.region AS geo_region,
    geo.city AS geo_city,
    traffic_source.source AS first_touch_source,
    traffic_source.medium AS first_touch_medium,
    traffic_source.name AS first_touch_campaign,
    ecommerce.transaction_id AS transaction_id,
    ecommerce.purchase_revenue_in_usd AS purchase_revenue_usd,
    ecommerce.total_item_quantity AS total_item_quantity,
    ecommerce.unique_items AS unique_items,
    (
        SELECT ep.value.int_value
        FROM UNNEST(event_params) AS ep
        WHERE ep.key = 'ga_session_id'
    ) AS ga_session_id,
    (
        SELECT ep.value.int_value
        FROM UNNEST(event_params) AS ep
        WHERE ep.key = 'ga_session_number'
    ) AS ga_session_number,
    (
        SELECT ep.value.string_value
        FROM UNNEST(event_params) AS ep
        WHERE ep.key = 'page_location'
    ) AS page_location,
    (
        SELECT ep.value.string_value
        FROM UNNEST(event_params) AS ep
        WHERE ep.key = 'page_title'
    ) AS page_title,
    (
        SELECT ep.value.int_value
        FROM UNNEST(event_params) AS ep
        WHERE ep.key = 'engagement_time_msec'
    ) AS engagement_time_msec,
    (
        SELECT ep.value.string_value
        FROM UNNEST(event_params) AS ep
        WHERE ep.key = 'session_engaged'
    ) AS session_engaged
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
WHERE _table_suffix BETWEEN '20201101' AND '20210131';

-- 2. Extract item-level grain via CROSS JOIN UNNEST(items)
--    Used for product performance and category funnel breakdowns.
SELECT
    event_name,
    user_pseudo_id,
    PARSE_DATE('%Y%m%d', event_date) AS event_date,
    TIMESTAMP_MICROS(event_timestamp) AS event_ts_utc,
    ecommerce.transaction_id,
    item.item_id,
    item.item_name,
    item.item_brand,
    item.item_variant,
    item.item_category,
    item.price_in_usd AS item_price_usd,
    item.quantity AS item_quantity,
    item.item_revenue_in_usd AS item_revenue_usd
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
CROSS JOIN UNNEST(items) AS item
WHERE
    _table_suffix BETWEEN '20201101' AND '20210131'
    AND event_name IN (
        'view_item',
        'add_to_cart',
        'begin_checkout',
        'purchase'
    );
