# Data quality report

## Clean tables row count

| Table | Rows |
|---|---:|
| `dim_customers` | 684 |
| `dim_products` | 581 |
| `fact_orders` | 912 |
| `fact_payments` | 486 |
| `fact_events` | 1149 |
| `etl_quality_checks` | 10 |
| `etl_rejected_rows` | 1246 |

## Failed checks

| Source | Check | Failed rows |
|---|---|---:|
| customers | `duplicate_customer_id` | 15 |
| customers | `invalid_required_customer_fields` | 16 |
| products | `duplicate_product_id` | 10 |
| products | `invalid_product_fields` | 19 |
| orders | `duplicate_order_id` | 20 |
| orders | `invalid_order_fields_or_fk` | 288 |
| payments | `duplicate_payment_id` | 12 |
| payments | `invalid_payment_fields_or_fk` | 514 |
| events | `duplicate_event_id` | 0 |
| events | `invalid_event_fields_or_fk` | 352 |

## Rejected rows by reason

| Source | Reason | Rows |
|---|---|---:|
| customers | `duplicate_customer_id` | 15 |
| customers | `invalid_required_customer_fields` | 16 |
| events | `invalid_event_fields_or_fk` | 352 |
| orders | `duplicate_order_id` | 20 |
| orders | `invalid_order_fields_or_fk` | 288 |
| payments | `duplicate_payment_id` | 12 |
| payments | `invalid_payment_fields_or_fk` | 514 |
| products | `duplicate_product_id` | 10 |
| products | `invalid_product_fields` | 19 |