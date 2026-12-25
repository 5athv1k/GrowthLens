-- Singular test: ensure mart_executive_kpis total revenue reconciles to raw_ga4_events purchase revenue.
WITH raw_rev AS (
    SELECT ROUND(SUM(COALESCE(ecommerce.purchase_revenue_in_usd, 0.0)), 2) AS total_rev
    FROM {{ source('growthlens_raw', 'raw_ga4_events') }}
    WHERE event_name = 'purchase'
),
mart_rev AS (
    SELECT ROUND(SUM(revenue_usd), 2) AS total_rev
    FROM {{ ref('mart_executive_kpis') }}
)
SELECT
    r.total_rev AS raw_revenue,
    m.total_rev AS mart_revenue,
    ABS(r.total_rev - m.total_rev) AS abs_diff
FROM raw_rev AS r
CROSS JOIN mart_rev AS m
WHERE ABS(r.total_rev - m.total_rev) > 0.05
