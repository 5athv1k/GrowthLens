-- Staging model for GA4 e-commerce events.
-- Grain: one row per raw event (4,295,584 rows).
-- Extracts scalar values from nested event_params using DuckDB list_filter
-- (avoiding row explosion from CROSS JOIN UNNEST).
-- BigQuery equivalent: scalar subquery `(SELECT value.int_value FROM UNNEST(event_params) WHERE key = 'ga_session_id')`.

WITH source AS (
    SELECT * FROM {{ source('growthlens_raw', 'raw_ga4_events') }}
),

extracted AS (
    SELECT
        {{ event_date_to_date('event_date') }} AS event_date,
        CAST(event_date AS INTEGER) AS date_key,
        event_timestamp AS event_timestamp_micros,
        TO_TIMESTAMP(event_timestamp / 1000000.0) AS event_ts_utc,
        event_previous_timestamp AS event_previous_timestamp_micros,
        event_name,
        event_bundle_sequence_id,
        event_server_timestamp_offset,
        event_value_in_usd,
        user_id,
        user_pseudo_id,
        user_first_touch_timestamp AS user_first_touch_timestamp_micros,
        CASE
            WHEN user_first_touch_timestamp IS NOT NULL
                THEN TO_TIMESTAMP(user_first_touch_timestamp / 1000000.0)
            ELSE NULL
        END AS user_first_touch_ts_utc,
        stream_id,
        platform,
        event_dimensions.hostname AS hostname,

        -- Device struct fields
        COALESCE(NULLIF(TRIM(device.category), ''), 'unknown') AS device_category,
        NULLIF(TRIM(device.mobile_brand_name), '') AS device_brand,
        NULLIF(TRIM(device.mobile_model_name), '') AS device_model,
        NULLIF(TRIM(device.operating_system), '') AS device_os,
        NULLIF(TRIM(device.operating_system_version), '') AS device_os_version,
        NULLIF(TRIM(device.language), '') AS device_language,
        NULLIF(TRIM(device.web_info.browser), '') AS browser,
        NULLIF(TRIM(device.web_info.browser_version), '') AS browser_version,

        -- Geo struct fields
        NULLIF(TRIM(geo.continent), '') AS geo_continent,
        NULLIF(TRIM(geo.sub_continent), '') AS geo_sub_continent,
        COALESCE(NULLIF(TRIM(geo.country), ''), 'Unknown') AS geo_country,
        NULLIF(TRIM(geo.region), '') AS geo_region,
        NULLIF(TRIM(geo.city), '') AS geo_city,
        NULLIF(TRIM(geo.metro), '') AS geo_metro,

        -- First-touch traffic_source struct fields
        COALESCE(NULLIF(TRIM(traffic_source.source), ''), '(direct)') AS first_touch_source,
        COALESCE(NULLIF(TRIM(traffic_source.medium), ''), '(none)') AS first_touch_medium,
        COALESCE(NULLIF(TRIM(traffic_source.name), ''), '(not set)') AS first_touch_campaign,

        -- User LTV struct fields
        user_ltv.revenue AS user_ltv_revenue,
        user_ltv.currency AS user_ltv_currency,

        -- Ecommerce struct fields
        ecommerce.transaction_id AS transaction_id,
        ecommerce.total_item_quantity AS total_item_quantity,
        ecommerce.unique_items AS unique_items,
        ecommerce.purchase_revenue_in_usd AS purchase_revenue_usd,
        ecommerce.purchase_revenue AS purchase_revenue_local,
        ecommerce.refund_value_in_usd AS refund_value_usd,
        ecommerce.shipping_value_in_usd AS shipping_value_usd,
        ecommerce.tax_value_in_usd AS tax_value_usd,

        -- Extracted event_params (zero row explosion)
        list_extract(list_filter(event_params, lambda x: x.key = 'ga_session_id'), 1).value.int_value AS ga_session_id,
        list_extract(list_filter(event_params, lambda x: x.key = 'ga_session_number'), 1).value.int_value AS ga_session_number,
        list_extract(list_filter(event_params, lambda x: x.key = 'page_location'), 1).value.string_value AS page_location,
        list_extract(list_filter(event_params, lambda x: x.key = 'page_title'), 1).value.string_value AS page_title,
        list_extract(list_filter(event_params, lambda x: x.key = 'page_referrer'), 1).value.string_value AS page_referrer,
        COALESCE(
            list_extract(list_filter(event_params, lambda x: x.key = 'session_engaged'), 1).value.string_value,
            CAST(list_extract(list_filter(event_params, lambda x: x.key = 'session_engaged'), 1).value.int_value AS VARCHAR)
        ) AS session_engaged_flag,
        list_extract(list_filter(event_params, lambda x: x.key = 'engagement_time_msec'), 1).value.int_value AS engagement_time_msec,
        list_extract(list_filter(event_params, lambda x: x.key = 'search_term'), 1).value.string_value AS search_term,
        list_extract(list_filter(event_params, lambda x: x.key = 'percent_scrolled'), 1).value.int_value AS percent_scrolled,
        list_extract(list_filter(event_params, lambda x: x.key = 'currency'), 1).value.string_value AS ep_currency,
        list_extract(list_filter(event_params, lambda x: x.key = 'value'), 1).value.double_value AS ep_value_double,
        list_extract(list_filter(event_params, lambda x: x.key = 'value'), 1).value.int_value AS ep_value_int,
        list_extract(list_filter(event_params, lambda x: x.key = 'source'), 1).value.string_value AS ep_source,
        list_extract(list_filter(event_params, lambda x: x.key = 'medium'), 1).value.string_value AS ep_medium,
        list_extract(list_filter(event_params, lambda x: x.key = 'campaign'), 1).value.string_value AS ep_campaign,
        len(items) AS items_count
    FROM source
)

SELECT
    ROW_NUMBER() OVER (
        ORDER BY event_date, event_timestamp_micros, user_pseudo_id, event_name
    ) AS event_sk,
    user_pseudo_id || '_' || COALESCE(CAST(ga_session_id AS VARCHAR), 'nosess') AS session_key,
    {{ channel_grouping('first_touch_source', 'first_touch_medium') }} AS channel_group,
    {{ surrogate_key(["first_touch_source", "first_touch_medium"]) }} AS channel_key,
    *,
    CASE
        WHEN session_engaged_flag = '1' THEN TRUE
        ELSE FALSE
    END AS is_session_engaged,
    CASE
        WHEN transaction_id IS NOT NULL
            AND TRIM(transaction_id) NOT IN ('', '(not set)')
            THEN TRUE
        ELSE FALSE
    END AS has_valid_transaction_id
FROM extracted
