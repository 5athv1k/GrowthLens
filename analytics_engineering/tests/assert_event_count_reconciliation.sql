-- Singular test: ensure fct_events row count matches raw_ga4_events exactly.
WITH raw_cnt AS (
    SELECT COUNT(*) AS cnt FROM {{ source('growthlens_raw', 'raw_ga4_events') }}
),
fct_cnt AS (
    SELECT COUNT(*) AS cnt FROM {{ ref('fct_events') }}
)
SELECT
    r.cnt AS raw_count,
    f.cnt AS fct_count
FROM raw_cnt AS r
CROSS JOIN fct_cnt AS f
WHERE r.cnt != f.cnt
