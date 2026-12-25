-- Singular test: sequential funnel counts must be monotonically non-increasing
-- from step 1 (visit) through step 5 (purchase) for overall user funnel.
WITH overall AS (
    SELECT
        step_order,
        entities,
        LAG(entities) OVER (ORDER BY step_order) AS prev_step_entities
    FROM {{ ref('mart_funnel') }}
    WHERE grain = 'user'
      AND segment_type = 'overall'
)

SELECT *
FROM overall
WHERE prev_step_entities IS NOT NULL
  AND entities > prev_step_entities
