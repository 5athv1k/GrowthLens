-- Sequential Conversion Funnel mart.
-- Grain: one row per grain (user/session) x segment_type x segment_value x step_order.
-- Enforces chronological ordering from int_ga4_funnel_events.

WITH funnel_flags AS (
    SELECT * FROM {{ ref('int_ga4_funnel_events') }}
),

segmented AS (
    SELECT
        grain,
        'overall' AS segment_type,
        'All' AS segment_value,
        step_1_visit,
        step_2_view_item,
        step_3_add_to_cart,
        step_4_begin_checkout,
        step_5_purchase
    FROM funnel_flags

    UNION ALL

    SELECT
        grain,
        'device_category' AS segment_type,
        device_category AS segment_value,
        step_1_visit,
        step_2_view_item,
        step_3_add_to_cart,
        step_4_begin_checkout,
        step_5_purchase
    FROM funnel_flags

    UNION ALL

    SELECT
        grain,
        'channel_group' AS segment_type,
        channel_group AS segment_value,
        step_1_visit,
        step_2_view_item,
        step_3_add_to_cart,
        step_4_begin_checkout,
        step_5_purchase
    FROM funnel_flags
),

counts AS (
    SELECT
        grain,
        segment_type,
        segment_value,
        SUM(CASE WHEN step_1_visit THEN 1 ELSE 0 END) AS s1_visit,
        SUM(CASE WHEN step_2_view_item THEN 1 ELSE 0 END) AS s2_view_item,
        SUM(CASE WHEN step_3_add_to_cart THEN 1 ELSE 0 END) AS s3_add_to_cart,
        SUM(CASE WHEN step_4_begin_checkout THEN 1 ELSE 0 END) AS s4_begin_checkout,
        SUM(CASE WHEN step_5_purchase THEN 1 ELSE 0 END) AS s5_purchase
    FROM segmented
    GROUP BY grain, segment_type, segment_value
),

unpivoted AS (
    SELECT grain, segment_type, segment_value, 1 AS step_order, 'visit' AS step_name, s1_visit AS entities, s1_visit AS top_entities, s1_visit AS prev_entities FROM counts
    UNION ALL
    SELECT grain, segment_type, segment_value, 2 AS step_order, 'view_item' AS step_name, s2_view_item AS entities, s1_visit AS top_entities, s1_visit AS prev_entities FROM counts
    UNION ALL
    SELECT grain, segment_type, segment_value, 3 AS step_order, 'add_to_cart' AS step_name, s3_add_to_cart AS entities, s1_visit AS top_entities, s2_view_item AS prev_entities FROM counts
    UNION ALL
    SELECT grain, segment_type, segment_value, 4 AS step_order, 'begin_checkout' AS step_name, s4_begin_checkout AS entities, s1_visit AS top_entities, s3_add_to_cart AS prev_entities FROM counts
    UNION ALL
    SELECT grain, segment_type, segment_value, 5 AS step_order, 'purchase' AS step_name, s5_purchase AS entities, s1_visit AS top_entities, s4_begin_checkout AS prev_entities FROM counts
)

SELECT
    grain,
    segment_type,
    segment_value,
    step_order,
    step_name,
    entities,
    {{ safe_divide('entities', 'prev_entities', 6) }} AS step_conversion_rate,
    {{ safe_divide('prev_entities - entities', 'prev_entities', 6) }} AS step_dropoff_rate,
    {{ safe_divide('entities', 'top_entities', 6) }} AS cumulative_conversion_rate
FROM unpivoted
ORDER BY grain, segment_type, segment_value, step_order
