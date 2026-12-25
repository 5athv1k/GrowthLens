-- =============================================================================
-- 06_cohort_analysis.sql
-- Purpose: First-observed-activity cohort sizes, monthly retention matrix,
--          and explicit observation-window censoring flags.
-- Window:  2020-11-01 to 2021-01-31 (92 days; 3-month right-censored window).
-- Dialect: DuckDB SQL
-- =============================================================================

-- 1. Monthly First-Observed-Activity Cohort Retention Matrix
WITH user_activity AS (
    SELECT DISTINCT
        user_pseudo_id,
        CAST(STRPTIME(event_date, '%Y%m%d') AS DATE) AS activity_date
    FROM raw_ga4_events
),

user_cohorts AS (
    SELECT
        user_pseudo_id,
        CAST(DATE_TRUNC('month', MIN(activity_date)) AS DATE) AS cohort_month
    FROM user_activity
    GROUP BY user_pseudo_id
),

cohort_sizes AS (
    SELECT
        cohort_month,
        COUNT(*) AS cohort_size
    FROM user_cohorts
    GROUP BY cohort_month
),

cohort_activity AS (
    SELECT
        c.cohort_month,
        COUNT(DISTINCT a.user_pseudo_id) AS active_users,
        (
            EXTRACT(YEAR FROM a.activity_date)
            - EXTRACT(YEAR FROM c.cohort_month)
        ) * 12 + (
            EXTRACT(MONTH FROM a.activity_date)
            - EXTRACT(MONTH FROM c.cohort_month)
        ) AS month_number
    FROM user_cohorts AS c
    INNER JOIN user_activity AS a
        ON c.user_pseudo_id = a.user_pseudo_id
    WHERE a.activity_date >= c.cohort_month
    GROUP BY c.cohort_month, month_number
)

SELECT
    ca.cohort_month,
    cs.cohort_size,
    ca.active_users,
    CAST(ca.month_number AS INTEGER) AS month_number,
    ROUND(
        100.0 * ca.active_users / NULLIF(cs.cohort_size, 0),
        2
    ) AS retention_rate_pct
FROM cohort_activity AS ca
INNER JOIN cohort_sizes AS cs
    ON ca.cohort_month = cs.cohort_month
ORDER BY ca.cohort_month, ca.month_number;

-- 2. Weekly Cohort Acquisition Sizes & Purchaser Conversion Share
WITH user_summary AS (
    SELECT
        user_pseudo_id,
        CAST(
            DATE_TRUNC(
                'week',
                MIN(CAST(STRPTIME(event_date, '%Y%m%d') AS DATE))
            ) AS DATE
        ) AS cohort_week,
        MAX(CASE WHEN event_name = 'purchase' THEN 1 ELSE 0 END)
            AS is_purchaser,
        ROUND(
            SUM(
                CASE
                    WHEN event_name = 'purchase'
                        THEN COALESCE(ecommerce.purchase_revenue_in_usd, 0.0)
                    ELSE 0.0
                END
            ),
            2
        ) AS user_revenue_usd
    FROM raw_ga4_events
    GROUP BY user_pseudo_id
)

SELECT
    cohort_week,
    COUNT(*) AS cohort_users,
    SUM(is_purchaser) AS cohort_purchasers,
    ROUND(
        100.0 * SUM(is_purchaser) / NULLIF(COUNT(*), 0),
        3
    ) AS cohort_cvr_pct,
    ROUND(SUM(user_revenue_usd), 2) AS cohort_revenue_usd
FROM user_summary
GROUP BY cohort_week
ORDER BY cohort_week;
