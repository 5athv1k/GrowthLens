-- Staging model for Cookie Cats mobile game A/B test dataset.
-- STRICT INDEPENDENCE: Never join this model to GA4 e-commerce tables.

WITH source AS (
    SELECT
        userid,
        version,
        sum_gamerounds,
        retention_1,
        retention_7
    FROM {{ source('growthlens_raw', 'raw_cookie_cats') }}
),

staged AS (
    SELECT
        CAST(userid AS BIGINT) AS user_id,
        LOWER(TRIM(CAST(version AS VARCHAR))) AS experiment_arm,
        CASE
            WHEN LOWER(TRIM(CAST(version AS VARCHAR))) = 'gate_30' THEN 'control'
            WHEN LOWER(TRIM(CAST(version AS VARCHAR))) = 'gate_40' THEN 'treatment'
            ELSE 'unknown'
        END AS arm_label,
        CASE
            WHEN LOWER(TRIM(CAST(version AS VARCHAR))) = 'gate_40' THEN TRUE
            ELSE FALSE
        END AS is_treatment,
        CAST(sum_gamerounds AS BIGINT) AS sum_gamerounds,
        CAST(retention_1 AS BOOLEAN) AS retention_1,
        CAST(retention_7 AS BOOLEAN) AS retention_7,
        CASE WHEN CAST(retention_1 AS BOOLEAN) THEN 1 ELSE 0 END AS retention_1_int,
        CASE WHEN CAST(retention_7 AS BOOLEAN) THEN 1 ELSE 0 END AS retention_7_int,
        CASE WHEN CAST(sum_gamerounds AS BIGINT) = 0 THEN TRUE ELSE FALSE END AS is_zero_rounds_player,
        CASE
            WHEN CAST(sum_gamerounds AS BIGINT) >= {{ var('cookie_cats_outlier_threshold', 10000) }}
                THEN TRUE
            ELSE FALSE
        END AS is_extreme_outlier,
        'cookie_cats_gate_move' AS experiment_name
    FROM source
)

SELECT * FROM staged
