CREATE OR REPLACE VIEW dwh.v_monthly_revenue AS
SELECT
    DATE_TRUNC('month', order_timestamp)::date AS month,
    currency,
    COUNT(*) AS completed_orders,
    SUM(order_amount) AS revenue,
    AVG(order_amount) AS avg_order_value
FROM dwh.fact_orders
WHERE status = 'completed'
GROUP BY 1, 2;

CREATE OR REPLACE VIEW dwh.v_category_revenue AS
SELECT
    p.category,
    o.currency,
    COUNT(DISTINCT o.order_id) AS completed_orders,
    SUM(o.order_amount) AS revenue,
    AVG(o.order_amount) AS avg_order_value
FROM dwh.fact_orders o
JOIN dwh.dim_products p ON p.product_id = o.product_id
WHERE o.status = 'completed'
GROUP BY 1, 2;

CREATE OR REPLACE VIEW dwh.v_customer_ltv AS
SELECT
    c.customer_id,
    c.full_name,
    c.city,
    o.currency,
    COUNT(o.order_id) FILTER (WHERE o.status = 'completed') AS completed_orders,
    SUM(o.order_amount) FILTER (WHERE o.status = 'completed') AS ltv,
    MIN(o.order_timestamp) AS first_order_at,
    MAX(o.order_timestamp) AS last_order_at
FROM dwh.dim_customers c
LEFT JOIN dwh.fact_orders o ON o.customer_id = c.customer_id
GROUP BY 1, 2, 3, 4;

CREATE OR REPLACE VIEW dwh.v_event_funnel AS
SELECT
    DATE_TRUNC('month', e.event_timestamp)::date AS month,
    p.category,
    COUNT(*) FILTER (WHERE e.event_type = 'view') AS views,
    COUNT(*) FILTER (WHERE e.event_type = 'click') AS clicks,
    COUNT(*) FILTER (WHERE e.event_type = 'purchase') AS purchases,
    ROUND(
        COUNT(*) FILTER (WHERE e.event_type = 'click')::numeric
        / NULLIF(COUNT(*) FILTER (WHERE e.event_type = 'view'), 0),
        4
    ) AS click_to_view_rate,
    ROUND(
        COUNT(*) FILTER (WHERE e.event_type = 'purchase')::numeric
        / NULLIF(COUNT(*) FILTER (WHERE e.event_type = 'click'), 0),
        4
    ) AS purchase_to_click_rate
FROM dwh.fact_events e
JOIN dwh.dim_products p ON p.product_id = e.product_id
GROUP BY 1, 2;
