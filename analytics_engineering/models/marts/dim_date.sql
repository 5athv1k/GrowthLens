-- Calendar date dimension covering the full GA4 observation window.
-- Grain: one row per calendar date (2020-11-01 to 2021-01-31, 92 days).

WITH date_spine AS (
    SELECT CAST(unnest(generate_series(
        CAST('{{ var("ga4_start_date") }}' AS DATE),
        CAST('{{ var("ga4_end_date") }}' AS DATE),
        INTERVAL 1 DAY
    )) AS DATE) AS date_day
)

SELECT
    date_day,
    CAST(STRFTIME(date_day, '%Y%m%d') AS INTEGER) AS date_key,
    EXTRACT(YEAR FROM date_day) AS year_num,
    EXTRACT(QUARTER FROM date_day) AS quarter_num,
    EXTRACT(MONTH FROM date_day) AS month_num,
    STRFTIME(date_day, '%Y-%m') AS year_month,
    STRFTIME(date_day, '%B') AS month_name,
    STRFTIME(date_day, '%b') AS month_short,
    EXTRACT(WEEK FROM date_day) AS iso_week_num,
    DATE_TRUNC('week', date_day)::DATE AS week_start_date,
    EXTRACT(DAY FROM date_day) AS day_of_month,
    EXTRACT(ISODOW FROM date_day) AS iso_day_of_week,
    STRFTIME(date_day, '%A') AS day_name,
    STRFTIME(date_day, '%a') AS day_short,
    CASE WHEN EXTRACT(ISODOW FROM date_day) IN (6, 7) THEN TRUE ELSE FALSE END AS is_weekend,
    CASE
        WHEN date_day BETWEEN DATE '2020-11-26' AND DATE '2020-11-30' THEN TRUE
        ELSE FALSE
    END AS is_bfcm_window,
    CASE
        WHEN date_day BETWEEN DATE '2020-12-15' AND DATE '2020-12-26' THEN TRUE
        ELSE FALSE
    END AS is_holiday_peak_window
FROM date_spine
ORDER BY date_day
