CREATE INDEX idx_products_category ON products(category);
CREATE INDEX idx_products_name ON products USING gin (to_tsvector('russian', name));
CREATE INDEX idx_order_items_variant ON order_items(variant_id);
CREATE INDEX idx_orders_date ON orders(order_date);

CREATE OR REPLACE VIEW v_product_catalog AS
SELECT
    p.product_id,
    p.name,
    p.category,
    p.supplier,
    p.composition,
    p.base_price,
    p.image_path,
    COALESCE(SUM(si.quantity), 0) AS total_stock,
    CASE
        WHEN NOT EXISTS (
            SELECT 1
            FROM order_items oi
            JOIN orders o ON o.order_id = oi.order_id
            JOIN product_variants pv ON pv.variant_id = oi.variant_id
            WHERE pv.product_id = p.product_id
              AND date_trunc('month', o.order_date) =
                  date_trunc('month', CURRENT_DATE - INTERVAL '1 month')
        )
        THEN p.base_price * 0.75
        ELSE p.base_price
    END AS price_with_discount
FROM products p
LEFT JOIN product_variants pv ON pv.product_id = p.product_id
LEFT JOIN stock_items si ON si.variant_id = pv.variant_id
GROUP BY p.product_id;