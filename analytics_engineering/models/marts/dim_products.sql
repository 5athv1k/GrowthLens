-- Product dimension aggregated from GA4 item-level UNNEST(items).
-- Grain: one row per non-null item_id.

WITH items AS (
    SELECT * FROM {{ ref('stg_ga4_items') }}
    WHERE item_id IS NOT NULL
),

product_agg AS (
    SELECT
        item_id,
        MODE(item_name) AS item_name,
        MODE(item_brand) AS item_brand,
        MODE(item_category) AS item_category,
        MODE(item_category2) AS item_category2,
        SUM(CASE WHEN event_name = 'view_item' THEN 1 ELSE 0 END) AS item_views,
        SUM(CASE WHEN event_name = 'add_to_cart' THEN 1 ELSE 0 END) AS add_to_cart_count,
        SUM(CASE WHEN event_name = 'begin_checkout' THEN 1 ELSE 0 END) AS begin_checkout_count,
        SUM(CASE WHEN event_name = 'purchase' THEN 1 ELSE 0 END) AS purchase_line_count,
        SUM(CASE WHEN event_name = 'purchase' THEN item_quantity ELSE 0 END) AS units_sold,
        ROUND(SUM(CASE WHEN event_name = 'purchase' THEN item_revenue_usd ELSE 0.0 END), 2) AS total_item_revenue_usd,
        ROUND(AVG(CASE WHEN item_price_usd > 0 THEN item_price_usd END), 2) AS avg_item_price_usd,
        MIN(CASE WHEN item_price_usd > 0 THEN item_price_usd END) AS min_item_price_usd,
        MAX(CASE WHEN item_price_usd > 0 THEN item_price_usd END) AS max_item_price_usd
    FROM items
    GROUP BY item_id
)

SELECT
    item_id,
    COALESCE(item_name, '(unnamed item)') AS item_name,
    COALESCE(item_brand, '(not set)') AS item_brand,
    COALESCE(item_category, '(not set)') AS item_category,
    item_category2,
    item_views,
    add_to_cart_count,
    begin_checkout_count,
    purchase_line_count,
    units_sold,
    total_item_revenue_usd,
    avg_item_price_usd,
    min_item_price_usd,
    max_item_price_usd,
    {{ safe_divide('add_to_cart_count', 'item_views', 6) }} AS view_to_cart_rate,
    {{ safe_divide('purchase_line_count', 'item_views', 6) }} AS view_to_purchase_rate
FROM product_agg
ORDER BY total_item_revenue_usd DESC, item_views DESC
