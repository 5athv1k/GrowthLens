-- =============================================================================
-- 01_create_tables.sql
-- Purpose: DDL & schema documentation for GrowthLens raw tables in DuckDB.
--          Creates staging-ready raw ingestion tables from verified sources:
--          1) GA4 e-commerce Parquet files (2020-11-01 to 2021-01-31)
--          2) Cookie Cats A/B test CSV (90,189 rows, strictly independent)
-- Dialect: DuckDB SQL (BigQuery equivalent uses external/native partitioned
--          tables via `_TABLE_SUFFIX` — see sql/bigquery_reference.sql)
-- =============================================================================

-- 1. Load GA4 raw nested events table from Snappy Parquet exports
CREATE OR REPLACE TABLE raw_ga4_events AS
SELECT
    event_date,
    event_timestamp,
    event_name,
    event_params,
    event_previous_timestamp,
    event_value_in_usd,
    event_bundle_sequence_id,
    event_server_timestamp_offset,
    user_id,
    user_pseudo_id,
    privacy_info,
    user_properties,
    user_first_touch_timestamp,
    user_ltv,
    device,
    geo,
    app_info,
    traffic_source,
    stream_id,
    platform,
    event_dimensions,
    ecommerce,
    items
FROM read_parquet('data/raw/ga4/ga4_events_*.parquet');

-- 2. Load Cookie Cats A/B test table (standalone, NEVER joined to GA4)
CREATE OR REPLACE TABLE raw_cookie_cats AS
SELECT
    cast(userid AS BIGINT) AS userid,
    cast(version AS VARCHAR) AS version,  -- noqa: RF04
    cast(sum_gamerounds AS BIGINT) AS sum_gamerounds,
    cast(retention_1 AS BOOLEAN) AS retention_1,
    cast(retention_7 AS BOOLEAN) AS retention_7
FROM read_csv_auto('data/raw/experiments/cookie_cats.csv');

-- 3. Inventory check across loaded raw tables
SELECT
    'raw_ga4_events' AS table_name,
    count(*) AS row_count,
    count(DISTINCT user_pseudo_id) AS distinct_entities
FROM raw_ga4_events
UNION ALL
SELECT
    'raw_cookie_cats' AS table_name,
    count(*) AS row_count,
    count(DISTINCT userid) AS distinct_entities
FROM raw_cookie_cats;
