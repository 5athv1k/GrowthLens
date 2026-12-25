-- Singular reconciliation test: Cookie Cats player count in mart_experiment_summary
-- (all_players scope) must exactly match raw_cookie_cats.
WITH raw_cnt AS (
    SELECT COUNT(*) AS n FROM {{ source('growthlens_raw', 'raw_cookie_cats') }}
),

mart_cnt AS (
    SELECT SUM(player_count) AS n
    FROM {{ ref('mart_experiment_summary') }}
    WHERE cohort_scope = 'all_players'
)

SELECT
    raw_cnt.n AS raw_players,
    mart_cnt.n AS mart_players
FROM raw_cnt
CROSS JOIN mart_cnt
WHERE raw_cnt.n != mart_cnt.n
