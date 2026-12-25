-- Singular reconciliation test: total users across mart_rfm_segments must equal dim_users.
WITH dim_cnt AS (
    SELECT COUNT(*) AS n FROM {{ ref('dim_users') }}
),

rfm_cnt AS (
    SELECT SUM(user_count) AS n FROM {{ ref('mart_rfm_segments') }}
)

SELECT
    dim_cnt.n AS dim_users_count,
    rfm_cnt.n AS rfm_users_count
FROM dim_cnt
CROSS JOIN rfm_cnt
WHERE dim_cnt.n != rfm_cnt.n
