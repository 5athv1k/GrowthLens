-- Singular reconciliation test: session revenue in fct_sessions must match mart_executive_kpis.
WITH fct AS (
    SELECT ROUND(SUM(session_revenue_usd), 2) AS total_rev
    FROM {{ ref('fct_sessions') }}
),

mart AS (
    SELECT ROUND(SUM(revenue_usd), 2) AS total_rev
    FROM {{ ref('mart_executive_kpis') }}
)

SELECT
    fct.total_rev AS fct_revenue,
    mart.total_rev AS mart_revenue,
    ABS(fct.total_rev - mart.total_rev) AS diff_usd
FROM fct
CROSS JOIN mart
WHERE ABS(fct.total_rev - mart.total_rev) > 0.05
