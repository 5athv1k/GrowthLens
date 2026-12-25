-- Intermediate sequential funnel flags at both session and user grain.
-- Enforces strict chronological ordering: view_item <= add_to_cart <= begin_checkout <= purchase.

WITH sessions AS (
    SELECT
        session_key,
        user_pseudo_id,
        session_date,
        device_category,
        channel_group,
        first_view_item_micros,
        first_add_to_cart_micros,
        first_begin_checkout_micros,
        first_purchase_micros
    FROM {{ ref('int_ga4_sessions') }}
),

users AS (
    SELECT
        user_pseudo_id,
        first_observed_date,
        device_category,
        channel_group,
        first_view_item_micros,
        first_add_to_cart_micros,
        first_begin_checkout_micros,
        first_purchase_micros
    FROM {{ ref('int_ga4_user_summary') }}
)

SELECT
    'session' AS grain,
    session_key AS entity_id,
    device_category,
    channel_group,
    TRUE AS step_1_visit,
    first_view_item_micros IS NOT NULL AS step_2_view_item,
    (
        first_view_item_micros IS NOT NULL
        AND first_add_to_cart_micros IS NOT NULL
        AND first_add_to_cart_micros >= first_view_item_micros
    ) AS step_3_add_to_cart,
    (
        first_view_item_micros IS NOT NULL
        AND first_add_to_cart_micros IS NOT NULL
        AND first_begin_checkout_micros IS NOT NULL
        AND first_add_to_cart_micros >= first_view_item_micros
        AND first_begin_checkout_micros >= first_add_to_cart_micros
    ) AS step_4_begin_checkout,
    (
        first_view_item_micros IS NOT NULL
        AND first_add_to_cart_micros IS NOT NULL
        AND first_begin_checkout_micros IS NOT NULL
        AND first_purchase_micros IS NOT NULL
        AND first_add_to_cart_micros >= first_view_item_micros
        AND first_begin_checkout_micros >= first_add_to_cart_micros
        AND first_purchase_micros >= first_begin_checkout_micros
    ) AS step_5_purchase
FROM sessions

UNION ALL

SELECT
    'user' AS grain,
    user_pseudo_id AS entity_id,
    device_category,
    channel_group,
    TRUE AS step_1_visit,
    first_view_item_micros IS NOT NULL AS step_2_view_item,
    (
        first_view_item_micros IS NOT NULL
        AND first_add_to_cart_micros IS NOT NULL
        AND first_add_to_cart_micros >= first_view_item_micros
    ) AS step_3_add_to_cart,
    (
        first_view_item_micros IS NOT NULL
        AND first_add_to_cart_micros IS NOT NULL
        AND first_begin_checkout_micros IS NOT NULL
        AND first_add_to_cart_micros >= first_view_item_micros
        AND first_begin_checkout_micros >= first_add_to_cart_micros
    ) AS step_4_begin_checkout,
    (
        first_view_item_micros IS NOT NULL
        AND first_add_to_cart_micros IS NOT NULL
        AND first_begin_checkout_micros IS NOT NULL
        AND first_purchase_micros IS NOT NULL
        AND first_add_to_cart_micros >= first_view_item_micros
        AND first_begin_checkout_micros >= first_add_to_cart_micros
        AND first_purchase_micros >= first_begin_checkout_micros
    ) AS step_5_purchase
FROM users
