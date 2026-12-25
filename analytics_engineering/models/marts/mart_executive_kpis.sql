-- Daily Executive KPI mart joined to dim_date.
-- Grain: one row per calendar date (92 rows: 2020-11-01 to 2021-01-31).

WITH dates AS (
    SELECT * FROM {{ ref('dim_date') }}
),

daily_sessions AS (
    SELECT
        session_date,
        COUNT(*) AS sessions,
        COUNT(DISTINCT user_pseudo_id) AS active_users,
        COUNT(DISTINCT CASE WHEN is_new_user_session THEN user_pseudo_id END) AS new_users,
        SUM(CASE WHEN is_engaged_session THEN 1 ELSE 0 END) AS engaged_sessions,
        SUM(events_count) AS total_events,
        SUM(page_views) AS page_views,
        SUM(view_item_events) AS view_item_events,
        SUM(add_to_cart_events) AS add_to_cart_events,
        SUM(begin_checkout_events) AS begin_checkout_events,
        SUM(purchase_events) AS purchase_events,
        SUM(CASE WHEN has_purchase THEN 1 ELSE 0 END) AS converting_sessions,
        COUNT(DISTINCT CASE WHEN has_purchase THEN user_pseudo_id END) AS purchasers,
        ROUND(SUM(session_revenue_usd), 2) AS revenue_usd
    FROM {{ ref('fct_sessions') }}
    GROUP BY session_date
),

joined AS (
    SELECT
        d.date_day,
        d.date_key,
        d.year_month,
        d.iso_week_num,
        d.week_start_date,
        d.day_name,
        d.is_weekend,
        d.is_bfcm_window,
        d.is_holiday_peak_window,
        COALESCE(s.active_users, 0) AS active_users,
        COALESCE(s.new_users, 0) AS new_users,
        COALESCE(s.sessions, 0) AS sessions,
        COALESCE(s.engaged_sessions, 0) AS engaged_sessions,
        COALESCE(s.total_events, 0) AS total_events,
        COALESCE(s.page_views, 0) AS page_views,
        COALESCE(s.view_item_events, 0) AS view_item_events,
        COALESCE(s.add_to_cart_events, 0) AS add_to_cart_events,
        COALESCE(s.begin_checkout_events, 0) AS begin_checkout_events,
        COALESCE(s.purchase_events, 0) AS orders,
        COALESCE(s.converting_sessions, 0) AS converting_sessions,
        COALESCE(s.purchasers, 0) AS purchasers,
        COALESCE(s.revenue_usd, 0.0) AS revenue_usd
    FROM dates AS d
    LEFT JOIN daily_sessions AS s
        ON d.date_day = s.session_date
)

SELECT
    *,
    {{ safe_divide('engaged_sessions', 'sessions', 6) }} AS engagement_rate,
    {{ safe_divide('converting_sessions', 'sessions', 6) }} AS session_conversion_rate,
    {{ safe_divide('purchasers', 'active_users', 6) }} AS user_conversion_rate,
    {{ safe_divide('revenue_usd', 'orders', 2) }} AS aov_usd,
    {{ safe_divide('revenue_usd', 'active_users', 4) }} AS revenue_per_user_usd,
    ROUND(
        AVG(revenue_usd) OVER (
            ORDER BY date_day
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ),
        2
    ) AS revenue_7d_ma,
    ROUND(
        AVG(sessions) OVER (
            ORDER BY date_day
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ),
        1
    ) AS sessions_7d_ma,
    ROUND(
        SUM(revenue_usd) OVER (
            ORDER BY date_day
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ),
        2
    ) AS cumulative_revenue_usd
FROM joined
ORDER BY date_day
