-- ============================================================
-- SQL-аналитика для Блока 3
-- Все запросы рассчитаны на схему dwh после выполнения ETL.
-- Для расчета покупок используется статус completed.
-- ============================================================

-- 1. Топ-10 клиентов по сумме покупок
SELECT
    c.customer_id,
    c.full_name,
    c.email,
    c.city,
    o.currency,
    COUNT(o.order_id) AS completed_orders,
    SUM(o.order_amount) AS total_purchase_amount,
    AVG(o.order_amount) AS avg_order_amount,
    MIN(o.order_timestamp) AS first_purchase_at,
    MAX(o.order_timestamp) AS last_purchase_at
FROM dwh.fact_orders o
JOIN dwh.dim_customers c ON c.customer_id = o.customer_id
WHERE o.status = 'completed'
GROUP BY
    c.customer_id,
    c.full_name,
    c.email,
    c.city,
    o.currency
ORDER BY total_purchase_amount DESC
LIMIT 10;

-- 2. Выручка по месяцам
SELECT
    DATE_TRUNC('month', order_timestamp)::date AS month,
    currency,
    COUNT(order_id) AS completed_orders,
    SUM(order_amount) AS revenue,
    AVG(order_amount) AS avg_order_amount
FROM dwh.fact_orders
WHERE status = 'completed'
GROUP BY 1, 2
ORDER BY month, currency;

-- 3. Самые популярные товары
SELECT
    p.product_id,
    p.product_name,
    p.category,
    o.currency,
    COUNT(o.order_id) AS orders_count,
    SUM(o.quantity) AS sold_quantity,
    SUM(o.order_amount) AS revenue
FROM dwh.fact_orders o
JOIN dwh.dim_products p ON p.product_id = o.product_id
WHERE o.status = 'completed'
GROUP BY
    p.product_id,
    p.product_name,
    p.category,
    o.currency
ORDER BY sold_quantity DESC, orders_count DESC, revenue DESC
LIMIT 10;

-- 4. Последняя активность: топ-5 пользователей, которые совершили больше всего покупок
WITH purchases AS (
    SELECT
        customer_id,
        COUNT(order_id) AS completed_orders,
        SUM(order_amount) AS total_purchase_amount,
        MAX(order_timestamp) AS last_purchase_at
    FROM dwh.fact_orders
    WHERE status = 'completed'
    GROUP BY customer_id
),
last_events AS (
    SELECT
        customer_id,
        MAX(event_timestamp) AS last_event_at
    FROM dwh.fact_events
    GROUP BY customer_id
)
SELECT
    c.customer_id,
    c.full_name,
    c.email,
    p.completed_orders,
    p.total_purchase_amount,
    GREATEST(
        p.last_purchase_at,
        COALESCE(le.last_event_at, p.last_purchase_at)
    ) AS last_activity_at
FROM purchases p
JOIN dwh.dim_customers c ON c.customer_id = p.customer_id
LEFT JOIN last_events le ON le.customer_id = p.customer_id
ORDER BY p.completed_orders DESC, p.total_purchase_amount DESC
LIMIT 5;

-- 5. Пользователи без заказов
SELECT
    c.customer_id,
    c.full_name,
    c.email,
    c.phone,
    c.city,
    c.created_at
FROM dwh.dim_customers c
LEFT JOIN dwh.fact_orders o ON o.customer_id = c.customer_id
WHERE o.order_id IS NULL
ORDER BY c.created_at;

-- Дополнительно: контроль качества загрузки по причинам отбраковки
SELECT
    source_name,
    reason,
    COUNT(*) AS rejected_rows
FROM dwh.etl_rejected_rows
GROUP BY 1, 2
ORDER BY source_name, rejected_rows DESC;
