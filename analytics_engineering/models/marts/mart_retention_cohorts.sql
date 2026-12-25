-- Acquisition / first-observed-activity cohort retention mart.
-- Grain: one row per cohort_type (weekly/monthly) x cohort_period x period_number.
-- Includes explicit censoring flag relative to observation end date 2021-01-31.

WITH users AS (
    SELECT
        user_pseudo_id,
        first_observed_date,
        cohort_week,
        cohort_month
    FROM {{ ref('dim_users') }}
),

activity_dates AS (
    SELECT DISTINCT
        user_pseudo_id,
        session_date
    FROM {{ ref('fct_sessions') }}
),

weekly_sizes AS (
    SELECT
        cohort_week AS cohort_period,
        COUNT(*) AS cohort_size
    FROM users
    GROUP BY cohort_week
),

weekly_ret AS (
    SELECT
        u.cohort_week AS cohort_period,
        DATEDIFF('day', u.cohort_week, DATE_TRUNC('week', a.session_date)::DATE) / 7 AS period_number,
        COUNT(DISTINCT a.user_pseudo_id) AS active_users
    FROM users AS u
    INNER JOIN activity_dates AS a
        ON u.user_pseudo_id = a.user_pseudo_id
    WHERE a.session_date >= u.cohort_week
    GROUP BY 1, 2
),

monthly_sizes AS (
    SELECT
        cohort_month AS cohort_period,
        COUNT(*) AS cohort_size
    FROM users
    GROUP BY cohort_month
),

monthly_ret AS (
    SELECT
        u.cohort_month AS cohort_period,
        (EXTRACT(YEAR FROM a.session_date) - EXTRACT(YEAR FROM u.cohort_month)) * 12
        + (EXTRACT(MONTH FROM a.session_date) - EXTRACT(MONTH FROM u.cohort_month)) AS period_number,
        COUNT(DISTINCT a.user_pseudo_id) AS active_users
    FROM users AS u
    INNER JOIN activity_dates AS a
        ON u.user_pseudo_id = a.user_pseudo_id
    WHERE a.session_date >= u.cohort_month
    GROUP BY 1, 2
)

SELECT
    'weekly' AS cohort_type,
    w.cohort_period,
    CAST(w.period_number AS INTEGER) AS period_number,
    s.cohort_size,
    w.active_users,
    {{ safe_divide('w.active_users', 's.cohort_size', 6) }} AS retention_rate,
    CASE
        WHEN w.cohort_period + CAST((w.period_number + 1) * 7 AS INTEGER) > CAST('{{ var("ga4_end_date") }}' AS DATE)
            THEN TRUE
        ELSE FALSE
    END AS is_censored
FROM weekly_ret AS w
INNER JOIN weekly_sizes AS s
    ON w.cohort_period = s.cohort_period

UNION ALL

SELECT
    'monthly' AS cohort_type,
    m.cohort_period,
    CAST(m.period_number AS INTEGER) AS period_number,
    s.cohort_size,
    m.active_users,
    {{ safe_divide('m.active_users', 's.cohort_size', 6) }} AS retention_rate,
    CASE
        WHEN (m.cohort_period + INTERVAL (CAST(m.period_number + 1 AS INTEGER)) MONTH)::DATE > CAST('{{ var("ga4_end_date") }}' AS DATE)
            THEN TRUE
        ELSE FALSE
    END AS is_censored
FROM monthly_ret AS m
INNER JOIN monthly_sizes AS s
    ON m.cohort_period = s.cohort_period
ORDER BY cohort_type, cohort_period, period_number
