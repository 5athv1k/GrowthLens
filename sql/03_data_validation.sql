-- =============================================================================
-- 03_data_validation.sql
-- Purpose: Automated data quality, completeness, uniqueness, range, and
--          cross-table reconciliation checks against DuckDB raw tables.
-- Dialect: DuckDB SQL
-- =============================================================================

-- 1. GA4 Date Coverage & Completeness Check (expect 92 contiguous days)
SELECT
    MIN(event_date) AS min_event_date,
    MAX(event_date) AS max_event_date,
    COUNT(DISTINCT event_date) AS distinct_dates,
    COUNT(*) AS total_events,
    COUNT(DISTINCT user_pseudo_id) AS distinct_users,
    SUM(CASE WHEN event_date IS NULL THEN 1 ELSE 0 END) AS null_dates,
    SUM(CASE WHEN event_timestamp IS NULL THEN 1 ELSE 0 END) AS null_ts,
    SUM(CASE WHEN event_name IS NULL THEN 1 ELSE 0 END) AS null_event_names,
    SUM(CASE WHEN user_pseudo_id IS NULL THEN 1 ELSE 0 END) AS null_users
FROM raw_ga4_events;

-- 2. GA4 Revenue & Transaction Integrity Check
SELECT
    COUNT(*) AS purchase_events,
    SUM(
        CASE
            WHEN
                ecommerce.transaction_id IS NULL
                OR TRIM(ecommerce.transaction_id) IN ('', '(not set)')
                THEN 1
            ELSE 0
        END
    ) AS missing_txn_id_purchases,
    COUNT(DISTINCT ecommerce.transaction_id) AS distinct_txn_ids,
    SUM(
        CASE WHEN ecommerce.purchase_revenue_in_usd < 0 THEN 1 ELSE 0 END
    ) AS negative_revenue_rows,
    SUM(
        CASE WHEN ecommerce.purchase_revenue_in_usd IS NULL THEN 1 ELSE 0 END
    ) AS null_revenue_rows,
    ROUND(SUM(COALESCE(ecommerce.purchase_revenue_in_usd, 0.0)), 2)
        AS total_purchase_revenue_usd
FROM raw_ga4_events
WHERE event_name = 'purchase';

-- 3. Cookie Cats Integrity Check (expect 90,189 rows, 90,189 unique userid)
SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT userid) AS distinct_userids,
    COUNT(*) - COUNT(DISTINCT userid) AS duplicate_userids,
    SUM(CASE WHEN version IS NULL THEN 1 ELSE 0 END) AS null_versions,
    SUM(CASE WHEN version NOT IN ('gate_30', 'gate_40') THEN 1 ELSE 0 END)
        AS invalid_versions,
    SUM(CASE WHEN sum_gamerounds < 0 THEN 1 ELSE 0 END) AS negative_rounds,
    SUM(CASE WHEN sum_gamerounds >= 10000 THEN 1 ELSE 0 END)
        AS extreme_outliers,
    SUM(CASE WHEN retention_1 IS NULL THEN 1 ELSE 0 END) AS null_r1,
    SUM(CASE WHEN retention_7 IS NULL THEN 1 ELSE 0 END) AS null_r7
FROM raw_cookie_cats;

-- 4. Duplicate Event Signature Check (user + timestamp + event_name)
WITH dup_sig AS (
    SELECT
        user_pseudo_id,
        event_timestamp,
        event_name,
        COUNT(*) AS sig_cnt
    FROM raw_ga4_events
    GROUP BY
        user_pseudo_id,
        event_timestamp,
        event_name
    HAVING COUNT(*) > 1
)

SELECT
    COUNT(*) AS duplicate_event_signatures,
    COALESCE(SUM(sig_cnt - 1), 0) AS excess_rows_sharing_signature
FROM dup_sig;
