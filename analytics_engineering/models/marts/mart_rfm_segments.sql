-- RFM Customer Segmentation mart (snapshot date: 2021-01-31).
-- Grain: one row per rfm_segment (summary across all 270,154 users, clearly
-- separating non-purchasers from purchasers).

WITH users AS (
    SELECT * FROM {{ ref('dim_users') }}
),

purchaser_scored AS (
    SELECT
        user_pseudo_id,
        recency_days,
        total_purchase_events AS frequency,
        total_observed_revenue_usd AS monetary,
        NTILE(4) OVER (ORDER BY recency_days DESC) AS r_score,
        CASE
            WHEN total_purchase_events >= 3 THEN 4
            WHEN total_purchase_events = 2 THEN 3
            ELSE 2
        END AS f_score,
        NTILE(4) OVER (ORDER BY total_observed_revenue_usd ASC) AS m_score
    FROM users
    WHERE is_purchaser
),

segmented_users AS (
    SELECT
        u.user_pseudo_id,
        u.is_purchaser,
        u.recency_days,
        u.total_purchase_events AS frequency,
        u.total_observed_revenue_usd AS monetary,
        u.total_sessions,
        p.r_score,
        p.f_score,
        p.m_score,
        CASE
            WHEN NOT u.is_purchaser THEN 'Non-Purchaser'
            WHEN p.r_score >= 3 AND (p.f_score >= 3 OR p.m_score = 4) THEN 'Champions / High-Value'
            WHEN p.r_score >= 3 AND p.m_score >= 3 THEN 'Loyal Customers'
            WHEN p.r_score = 4 THEN 'Recent Purchasers'
            WHEN p.r_score = 2 THEN 'At-Risk'
            WHEN p.r_score = 1 THEN 'Hibernating / Lost'
            ELSE 'Occasional Purchasers'
        END AS rfm_segment
    FROM users AS u
    LEFT JOIN purchaser_scored AS p
        ON u.user_pseudo_id = p.user_pseudo_id
)

SELECT
    rfm_segment,
    BOOL_OR(is_purchaser) AS is_purchaser_segment,
    COUNT(*) AS user_count,
    {{ safe_divide('COUNT(*)', 'SUM(COUNT(*)) OVER ()', 6) }} AS user_share,
    ROUND(SUM(monetary), 2) AS total_revenue_usd,
    {{ safe_divide('SUM(monetary)', 'SUM(SUM(monetary)) OVER ()', 6) }} AS revenue_share,
    ROUND(AVG(recency_days), 1) AS avg_recency_days,
    ROUND(AVG(frequency), 3) AS avg_frequency,
    ROUND(AVG(monetary), 2) AS avg_monetary_usd,
    ROUND(AVG(total_sessions), 2) AS avg_sessions,
    ROUND(AVG(r_score), 2) AS avg_r_score,
    ROUND(AVG(f_score), 2) AS avg_f_score,
    ROUND(AVG(m_score), 2) AS avg_m_score
FROM segmented_users
GROUP BY rfm_segment
ORDER BY total_revenue_usd DESC, user_count DESC
