-- Experiment summary mart for Cookie Cats A/B test (gate_30 vs gate_40).
-- Grain: one row per cohort_scope x experiment_arm.
-- Includes both intent-to-treat ('all_players') and sensitivity views ('excl_extreme_outlier', 'excl_zero_rounds').
-- STRICT INDEPENDENCE: Completely isolated from GA4 e-commerce marts.

WITH base AS (
    SELECT * FROM {{ ref('stg_cookie_cats') }}
),

scoped AS (
    SELECT 'all_players' AS cohort_scope, * FROM base
    UNION ALL
    SELECT 'excl_extreme_outlier' AS cohort_scope, * FROM base WHERE NOT is_extreme_outlier
    UNION ALL
    SELECT 'excl_zero_rounds' AS cohort_scope, * FROM base WHERE NOT is_zero_rounds_player
),

arm_stats AS (
    SELECT
        experiment_name,
        cohort_scope,
        experiment_arm,
        arm_label,
        is_treatment,
        COUNT(*) AS player_count,
        SUM(COUNT(*)) OVER (PARTITION BY cohort_scope) AS total_scope_players,
        SUM(retention_1_int) AS retention_1_count,
        SUM(retention_7_int) AS retention_7_count,
        AVG(CAST(retention_1_int AS DOUBLE)) AS retention_1_rate,
        AVG(CAST(retention_7_int AS DOUBLE)) AS retention_7_rate,
        AVG(CAST(sum_gamerounds AS DOUBLE)) AS avg_gamerounds,
        STDDEV_SAMP(CAST(sum_gamerounds AS DOUBLE)) AS stddev_gamerounds,
        MIN(sum_gamerounds) AS min_gamerounds,
        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY sum_gamerounds) AS p25_gamerounds,
        PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY sum_gamerounds) AS median_gamerounds,
        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY sum_gamerounds) AS p75_gamerounds,
        PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY sum_gamerounds) AS p90_gamerounds,
        PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY sum_gamerounds) AS p99_gamerounds,
        MAX(sum_gamerounds) AS max_gamerounds,
        SUM(CASE WHEN is_zero_rounds_player THEN 1 ELSE 0 END) AS zero_rounds_players,
        SUM(CASE WHEN is_extreme_outlier THEN 1 ELSE 0 END) AS extreme_outlier_players
    FROM scoped
    GROUP BY
        experiment_name,
        cohort_scope,
        experiment_arm,
        arm_label,
        is_treatment
),

control_ref AS (
    SELECT
        cohort_scope,
        retention_1_rate AS ctrl_retention_1_rate,
        retention_7_rate AS ctrl_retention_7_rate,
        avg_gamerounds AS ctrl_avg_gamerounds,
        median_gamerounds AS ctrl_median_gamerounds
    FROM arm_stats
    WHERE arm_label = 'control'
)

SELECT
    a.experiment_name,
    a.cohort_scope,
    a.experiment_arm,
    a.arm_label,
    a.is_treatment,
    a.player_count,
    {{ safe_divide('a.player_count', 'a.total_scope_players', 6) }} AS arm_share,
    a.retention_1_count,
    ROUND(a.retention_1_rate, 6) AS retention_1_rate,
    ROUND(a.retention_1_rate - c.ctrl_retention_1_rate, 6) AS retention_1_abs_lift_vs_ctrl,
    {{ percent_change('a.retention_1_rate', 'c.ctrl_retention_1_rate', 6) }} AS retention_1_rel_lift_vs_ctrl,
    a.retention_7_count,
    ROUND(a.retention_7_rate, 6) AS retention_7_rate,
    ROUND(a.retention_7_rate - c.ctrl_retention_7_rate, 6) AS retention_7_abs_lift_vs_ctrl,
    {{ percent_change('a.retention_7_rate', 'c.ctrl_retention_7_rate', 6) }} AS retention_7_rel_lift_vs_ctrl,
    ROUND(a.avg_gamerounds, 4) AS avg_gamerounds,
    ROUND(a.avg_gamerounds - c.ctrl_avg_gamerounds, 4) AS avg_gamerounds_diff_vs_ctrl,
    ROUND(a.stddev_gamerounds, 4) AS stddev_gamerounds,
    a.min_gamerounds,
    ROUND(a.p25_gamerounds, 2) AS p25_gamerounds,
    ROUND(a.median_gamerounds, 2) AS median_gamerounds,
    ROUND(a.median_gamerounds - c.ctrl_median_gamerounds, 2) AS median_gamerounds_diff_vs_ctrl,
    ROUND(a.p75_gamerounds, 2) AS p75_gamerounds,
    ROUND(a.p90_gamerounds, 2) AS p90_gamerounds,
    ROUND(a.p99_gamerounds, 2) AS p99_gamerounds,
    a.max_gamerounds,
    a.zero_rounds_players,
    {{ safe_divide('a.zero_rounds_players', 'a.player_count', 6) }} AS zero_rounds_share,
    a.extreme_outlier_players
FROM arm_stats AS a
LEFT JOIN control_ref AS c
    ON a.cohort_scope = c.cohort_scope
ORDER BY
    CASE a.cohort_scope
        WHEN 'all_players' THEN 1
        WHEN 'excl_extreme_outlier' THEN 2
        ELSE 3
    END,
    a.experiment_arm
