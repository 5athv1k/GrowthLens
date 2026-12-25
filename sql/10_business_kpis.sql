-- =============================================================================
-- 10_business_kpis.sql
-- Purpose: Executive KPI summary, daily rolling 7-day metrics, and
--          acquisition channel contribution (GA4 e-commerce).
-- Dialect: DuckDB SQL
-- =============================================================================

-- 1. Overall 92-Day Executive KPI Scorecard
WITH base AS (
    SELECT
        user_pseudo_id,
        event_date,
        event_name,
        COALESCE(ecommerce.purchase_revenue_in_usd, 0.0) AS rev_usd
    FROM raw_ga4_events
)

SELECT
    COUNT(*) AS total_events,
    COUNT(DISTINCT event_date) AS days_observed,
    COUNT(DISTINCT user_pseudo_id) AS total_users,
    SUM(CASE WHEN event_name = 'session_start' THEN 1 ELSE 0 END)
        AS session_start_events,
    SUM(CASE WHEN event_name = 'page_view' THEN 1 ELSE 0 END) AS page_views,
    SUM(CASE WHEN event_name = 'purchase' THEN 1 ELSE 0 END) AS orders,
    COUNT(DISTINCT CASE WHEN event_name = 'purchase' THEN user_pseudo_id END)
        AS purchasers,
    ROUND(SUM(CASE WHEN event_name = 'purchase' THEN rev_usd ELSE 0.0 END), 2)
        AS total_revenue_usd,
    ROUND(
        SUM(CASE WHEN event_name = 'purchase' THEN rev_usd ELSE 0.0 END)
        / NULLIF(SUM(CASE WHEN event_name = 'purchase' THEN 1 ELSE 0 END), 0),
        2
    ) AS aov_usd,
    ROUND(
        SUM(CASE WHEN event_name = 'purchase' THEN rev_usd ELSE 0.0 END)
        / NULLIF(COUNT(DISTINCT user_pseudo_id), 0),
        4
    ) AS revenue_per_user_usd,
    ROUND(
        100.0 * COUNT(
            DISTINCT CASE WHEN event_name = 'purchase' THEN user_pseudo_id END
        ) / NULLIF(COUNT(DISTINCT user_pseudo_id), 0),
        3
    ) AS user_cvr_pct
FROM base;

-- 2. Daily Revenue & Rolling 7-Day Moving Average
WITH daily AS (
    SELECT
        CAST(STRPTIME(event_date, '%Y%m%d') AS DATE) AS date_day,
        COUNT(DISTINCT user_pseudo_id) AS active_users,
        SUM(CASE WHEN event_name = 'purchase' THEN 1 ELSE 0 END) AS orders,
        ROUND(
            SUM(
                CASE
                    WHEN event_name = 'purchase'
                        THEN COALESCE(ecommerce.purchase_revenue_in_usd, 0.0)
                    ELSE 0.0
                END
            ),
            2
        ) AS revenue_usd
    FROM raw_ga4_events
    GROUP BY event_date
)

SELECT
    date_day,
    active_users,
    orders,
    revenue_usd,
    ROUND(
        AVG(revenue_usd) OVER (
            ORDER BY date_day
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ),
        2
    ) AS revenue_7d_ma,
    ROUND(
        SUM(revenue_usd) OVER (
            ORDER BY date_day
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ),
        2
    ) AS cumulative_revenue_usd
FROM daily
ORDER BY date_day;
