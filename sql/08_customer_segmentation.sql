-- =============================================================================
-- 08_customer_segmentation.sql
-- Purpose: RFM scoring & segmentation (snapshot date: 2021-01-31) plus
--          Pareto revenue concentration analysis using window functions.
-- Note:    Explicitly separates Non-Purchasers from Purchaser segments.
-- Dialect: DuckDB SQL
-- =============================================================================

-- 1. RFM Segmentation Summary across all 270,154 users
WITH user_metrics AS (
    SELECT
        user_pseudo_id,
        DATEDIFF(
            'day',
            MAX(CAST(STRPTIME(event_date, '%Y%m%d') AS DATE)),
            DATE '2021-01-31'
        ) AS recency_days,
        SUM(CASE WHEN event_name = 'purchase' THEN 1 ELSE 0 END) AS frequency,
        ROUND(
            SUM(
                CASE
                    WHEN event_name = 'purchase'
                        THEN COALESCE(ecommerce.purchase_revenue_in_usd, 0.0)
                    ELSE 0.0
                END
            ),
            2
        ) AS monetary_usd
    FROM raw_ga4_events
    GROUP BY user_pseudo_id
),

scored AS (
    SELECT
        user_pseudo_id,
        recency_days,
        frequency,
        monetary_usd,
        NTILE(4) OVER (ORDER BY recency_days DESC) AS r_score,
        CASE
            WHEN frequency >= 3 THEN 4
            WHEN frequency = 2 THEN 3
            ELSE 2
        END AS f_score,
        NTILE(4) OVER (ORDER BY monetary_usd ASC) AS m_score
    FROM user_metrics
    WHERE frequency > 0
),

segmented AS (
    SELECT
        u.recency_days,
        u.frequency,
        u.monetary_usd,
        CASE
            WHEN u.frequency = 0 THEN 'Non-Purchaser'
            WHEN s.r_score >= 3 AND (s.f_score >= 3 OR s.m_score = 4)
                THEN 'Champions / High-Value'
            WHEN s.r_score >= 3 AND s.m_score >= 3 THEN 'Loyal Customers'
            WHEN s.r_score = 4 THEN 'Recent Purchasers'
            WHEN s.r_score = 2 THEN 'At-Risk'
            WHEN s.r_score = 1 THEN 'Hibernating / Lost'
            ELSE 'Occasional Purchasers'
        END AS rfm_segment
    FROM user_metrics AS u
    LEFT JOIN scored AS s
        ON u.user_pseudo_id = s.user_pseudo_id
)

SELECT
    rfm_segment,
    COUNT(*) AS user_count,
    ROUND(
        100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0),
        3
    ) AS user_share_pct,
    ROUND(SUM(monetary_usd), 2) AS total_revenue_usd,
    ROUND(
        100.0 * SUM(monetary_usd)
        / NULLIF(SUM(SUM(monetary_usd)) OVER (), 0),
        2
    ) AS revenue_share_pct,
    ROUND(AVG(recency_days), 1) AS avg_recency_days,
    ROUND(AVG(monetary_usd), 2) AS avg_monetary_usd
FROM segmented
GROUP BY rfm_segment
ORDER BY total_revenue_usd DESC, user_count DESC;
