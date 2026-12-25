-- Singular test: ensure Cookie Cats all_players total in mart_experiment_summary equals raw_cookie_cats (90,189).
WITH raw_cnt AS (
    SELECT COUNT(*) AS cnt FROM {{ source('growthlens_raw', 'raw_cookie_cats') }}
),
mart_cnt AS (
    SELECT SUM(player_count) AS cnt
    FROM {{ ref('mart_experiment_summary') }}
    WHERE cohort_scope = 'all_players'
)
SELECT
    r.cnt AS raw_players,
    m.cnt AS mart_players
FROM raw_cnt AS r
CROSS JOIN mart_cnt AS m
WHERE r.cnt != m.cnt
