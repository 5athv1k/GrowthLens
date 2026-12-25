-- Singular test: ensure dim_users total matches distinct user_pseudo_id in raw_ga4_events.
WITH raw_cnt AS (
    SELECT COUNT(DISTINCT user_pseudo_id) AS cnt FROM {{ source('growthlens_raw', 'raw_ga4_events') }}
),
dim_cnt AS (
    SELECT COUNT(*) AS cnt FROM {{ ref('dim_users') }}
)
SELECT
    r.cnt AS raw_users,
    d.cnt AS dim_users
FROM raw_cnt AS r
CROSS JOIN dim_cnt AS d
WHERE r.cnt != d.cnt
