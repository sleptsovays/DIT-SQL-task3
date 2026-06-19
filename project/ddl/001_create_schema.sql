CREATE SCHEMA IF NOT EXISTS dwh;

CREATE TABLE IF NOT EXISTS dwh.dim_customers (
    customer_id BIGINT PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    city TEXT,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS dwh.dim_products (
    product_id BIGINT PRIMARY KEY,
    product_name TEXT NOT NULL,
    category TEXT NOT NULL,
    price NUMERIC(12, 2) NOT NULL,
    currency TEXT NOT NULL CHECK (currency IN ('RUB', 'USD', 'EUR')),
    is_active BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS dwh.fact_orders (
    order_id BIGINT PRIMARY KEY,
    customer_id BIGINT NOT NULL REFERENCES dwh.dim_customers(customer_id),
    product_id BIGINT NOT NULL REFERENCES dwh.dim_products(product_id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(12, 2) NOT NULL CHECK (unit_price >= 0),
    order_amount NUMERIC(14, 2) NOT NULL CHECK (order_amount >= 0),
    currency TEXT NOT NULL CHECK (currency IN ('RUB', 'USD', 'EUR')),
    order_timestamp TIMESTAMP NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('completed', 'processing', 'cancelled'))
);

CREATE TABLE IF NOT EXISTS dwh.fact_payments (
    payment_id BIGINT PRIMARY KEY,
    order_id BIGINT NOT NULL REFERENCES dwh.fact_orders(order_id),
    payment_method TEXT NOT NULL CHECK (payment_method IN ('card', 'paypal', 'bank_transfer')),
    amount NUMERIC(14, 2) NOT NULL CHECK (amount >= 0),
    currency TEXT NOT NULL CHECK (currency IN ('RUB', 'USD', 'EUR')),
    payment_timestamp TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS dwh.fact_events (
    event_id BIGINT PRIMARY KEY,
    customer_id BIGINT NOT NULL REFERENCES dwh.dim_customers(customer_id),
    product_id BIGINT NOT NULL REFERENCES dwh.dim_products(product_id),
    event_type TEXT NOT NULL CHECK (event_type IN ('view', 'click', 'purchase', 'login', 'logout')),
    event_timestamp TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS dwh.etl_quality_checks (
    id BIGSERIAL PRIMARY KEY,
    source_name TEXT NOT NULL,
    check_name TEXT NOT NULL,
    total_rows INTEGER NOT NULL,
    failed_rows INTEGER NOT NULL,
    passed_rows INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS dwh.etl_rejected_rows (
    id BIGSERIAL PRIMARY KEY,
    source_name TEXT NOT NULL,
    reason TEXT NOT NULL,
    record_key TEXT,
    raw_record TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL
);
