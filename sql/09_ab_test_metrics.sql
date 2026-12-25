-- =============================================================================
-- 09_ab_test_metrics.sql
-- Purpose: Production-grade A/B test SQL metrics for the Cookie Cats experiment
--          (gate_30 control vs gate_40 treatment).
-- Dialect: DuckDB SQL (with BigQuery equivalents noted inline where relevant)
-- STRICT INDEPENDENCE: Standalone dataset — NEVER join to GA4 tables.
-- =============================================================================

-- 1. Experiment Integrity & Sample Ratio Mismatch (SRM) Check
WITH arm_counts AS (
    SELECT
        version AS experiment_arm,
        COUNT(*) AS observed_players,
        COUNT(DISTINCT userid) AS distinct_players
    FROM raw_cookie_cats
    GROUP BY version
),

srm_calc AS (
    SELECT
        experiment_arm,
        observed_players,
        distinct_players,
        SUM(observed_players) OVER () AS total_players,
        SUM(observed_players) OVER () * 0.5 AS expected_players,
        POWER(observed_players - (SUM(observed_players) OVER () * 0.5), 2)
        / NULLIF(SUM(observed_players) OVER () * 0.5, 0) AS chi_sq_component
    FROM arm_counts
)

SELECT
    experiment_arm,
    observed_players,
    distinct_players,
    ROUND(expected_players, 1) AS expected_players_50_50,
    ROUND(
        observed_players / NULLIF(CAST(total_players AS DOUBLE), 0),
        6
    ) AS observed_share,
    ROUND(chi_sq_component, 4) AS chi_sq_component,
    ROUND(SUM(chi_sq_component) OVER (), 4) AS total_chi_sq_stat
FROM srm_calc
ORDER BY experiment_arm;

-- 2. Primary & Secondary Outcome Metrics with Wilson 95% CI & Effect Sizing
-- BigQuery note: PERCENTILE_CONT in BQ is used as a window function:
--   PERCENTILE_CONT(sum_gamerounds, 0.5) OVER (PARTITION BY version)
WITH scoped AS (
    SELECT
        'all_players' AS cohort_scope,
        userid,
        version,
        sum_gamerounds,
        retention_1,
        retention_7
    FROM raw_cookie_cats
    UNION ALL
    SELECT
        'excl_extreme_outlier' AS cohort_scope,
        userid,
        version,
        sum_gamerounds,
        retention_1,
        retention_7
    FROM raw_cookie_cats
    WHERE sum_gamerounds < 10000
    UNION ALL
    SELECT
        'excl_zero_rounds' AS cohort_scope,
        userid,
        version,
        sum_gamerounds,
        retention_1,
        retention_7
    FROM raw_cookie_cats
    WHERE sum_gamerounds > 0
),

agg AS (
    SELECT
        cohort_scope,
        version AS experiment_arm,
        COUNT(*) AS n_players,
        SUM(CASE WHEN retention_1 THEN 1 ELSE 0 END) AS r1_successes,
        SUM(CASE WHEN retention_7 THEN 1 ELSE 0 END) AS r7_successes,
        AVG(CASE WHEN retention_1 THEN 1.0 ELSE 0.0 END) AS r1_rate,
        AVG(CASE WHEN retention_7 THEN 1.0 ELSE 0.0 END) AS r7_rate,
        AVG(CAST(sum_gamerounds AS DOUBLE)) AS mean_rounds,
        STDDEV_SAMP(CAST(sum_gamerounds AS DOUBLE)) AS std_rounds,
        PERCENTILE_CONT(0.50) WITHIN GROUP (
            ORDER BY sum_gamerounds
        ) AS median_rounds,
        PERCENTILE_CONT(0.95) WITHIN GROUP (
            ORDER BY sum_gamerounds
        ) AS p95_rounds,
        PERCENTILE_CONT(0.99) WITHIN GROUP (
            ORDER BY sum_gamerounds
        ) AS p99_rounds,
        MAX(sum_gamerounds) AS max_rounds,
        SUM(CASE WHEN sum_gamerounds = 0 THEN 1 ELSE 0 END)
            AS zero_round_players
    FROM scoped
    GROUP BY cohort_scope, version
),

wilson AS (
    SELECT
        cohort_scope,
        experiment_arm,
        n_players,
        r1_successes,
        r7_successes,
        r1_rate,
        r7_rate,
        mean_rounds,
        std_rounds,
        median_rounds,
        p95_rounds,
        p99_rounds,
        max_rounds,
        zero_round_players,
        (
            r7_rate + (POWER(1.959964, 2) / (2 * n_players))
            - 1.959964 * SQRT(
                (r7_rate * (1 - r7_rate) + POWER(1.959964, 2) / (4 * n_players))
                / n_players
            )
        ) / (1 + POWER(1.959964, 2) / n_players) AS r7_wilson_ci_low,
        (
            r7_rate + (POWER(1.959964, 2) / (2 * n_players))
            + 1.959964 * SQRT(
                (r7_rate * (1 - r7_rate) + POWER(1.959964, 2) / (4 * n_players))
                / n_players
            )
        ) / (1 + POWER(1.959964, 2) / n_players) AS r7_wilson_ci_high
    FROM agg
)

SELECT
    cohort_scope,
    experiment_arm,
    n_players,
    r1_successes,
    r7_successes,
    max_rounds,
    zero_round_players,
    ROUND(r1_rate, 6) AS retention_1_rate,
    ROUND(r7_rate, 6) AS retention_7_rate,
    ROUND(r7_wilson_ci_low, 6) AS r7_ci_low_95,
    ROUND(r7_wilson_ci_high, 6) AS r7_ci_high_95,
    ROUND(mean_rounds, 3) AS mean_gamerounds,
    ROUND(std_rounds, 3) AS std_gamerounds,
    ROUND(median_rounds, 1) AS median_gamerounds,
    ROUND(p95_rounds, 1) AS p95_gamerounds,
    ROUND(p99_rounds, 1) AS p99_gamerounds
FROM wilson
ORDER BY cohort_scope, experiment_arm;

-- 3. Engagement Bucket Distribution by Experiment Arm
WITH buckets AS (
    SELECT
        version AS experiment_arm,
        retention_1,
        retention_7,
        CASE
            WHEN sum_gamerounds = 0 THEN '00_zero_rounds'
            WHEN sum_gamerounds BETWEEN 1 AND 9 THEN '01_1_to_9'
            WHEN sum_gamerounds BETWEEN 10 AND 29 THEN '02_10_to_29'
            WHEN sum_gamerounds BETWEEN 30 AND 39 THEN '03_30_to_39'
            WHEN sum_gamerounds BETWEEN 40 AND 99 THEN '04_40_to_99'
            WHEN sum_gamerounds BETWEEN 100 AND 499 THEN '05_100_to_499'
            ELSE '06_500_plus'
        END AS round_bucket
    FROM raw_cookie_cats
)

SELECT
    experiment_arm,
    round_bucket,
    COUNT(*) AS player_count,
    ROUND(
        COUNT(*) / NULLIF(
            CAST(SUM(COUNT(*)) OVER (PARTITION BY experiment_arm) AS DOUBLE),
            0
        ),
        6
    ) AS arm_player_share,
    ROUND(
        AVG(CASE WHEN retention_1 THEN 1.0 ELSE 0.0 END),
        6
    ) AS retention_1_rate,
    ROUND(
        AVG(CASE WHEN retention_7 THEN 1.0 ELSE 0.0 END),
        6
    ) AS retention_7_rate
FROM buckets
GROUP BY experiment_arm, round_bucket
ORDER BY round_bucket, experiment_arm;
