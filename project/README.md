# End-to-end ETL pipeline

Проект загружает сырые данные из разных форматов (`CSV`, `JSON`, `XLSX`, `XML`), очищает их, приводит к единой структуре и загружает в PostgreSQL. Дополнительно сохраняются обработанные CSV-файлы и журнал качества данных.

## Структура проекта

```text
project/
|-- src/
|   |-- config.py
|   |-- extract.py
|   |-- transform.py
|   |-- load.py
|   |-- main.py
|-- sql/
|   |-- ddl/
|   |   |-- 001_create_schema.sql
|   |   |-- 002_create_views.sql
|   |-- analytics/
|   |   |-- queries.sql
|-- data/
|   |-- raw/
|   |-- processed/
|-- requirements.txt
|-- README.md
|-- Dockerfile
|-- docker-compose.yml
```

## Что делает ETL

1. **Extract**
   - `customers.csv` - клиенты
   - `orders.json` - заказы
   - `products.xlsx` - товары
   - `payments.csv` - платежи, разделитель ^
   - `events.xml` - события пользовательской активности

2. **Transform**
   - удаляет дубли по первичным ключам
   - нормализует текстовые поля, email и телефоны
   - приводит даты, суммы и идентификаторы к нужным типам
   - отбраковывает строки с невалидными датами, суммами, валютами, статусами и нарушениями внешних ключей
   - считает order_amount = quantity * unit_price
   - сохраняет агрегированный журнал проверок и детальный список отбракованных строк

3. **Load**
   - создает схему dwh в PostgreSQL
   - загружает таблицы измерений и фактов
   - создает аналитические представления
   - SQL-запросы для анализа лежат в sql/analytics/queries.sql: топ-10 клиентов по сумме покупок, выручка по месяцам, самые популярные товары, последняя активность топ-5 покупателей, пользователи без заказов

## Быстрый запуск через Docker

```bash
docker compose up --build
```

После выполнения ETL база будет доступна на localhost:5432:

```text
POSTGRES_DB=etl_db
POSTGRES_USER=etl_user
POSTGRES_PASSWORD=etl_password
```

Пример подключения:

```bash
psql -h localhost -U etl_user -d etl_db
```

## Итоговые таблицы

- `dwh.dim_customers` - очищенный справочник клиентов
- `dwh.dim_products` - очищенный справочник товаров
- `dwh.fact_orders` - факты заказов
- `dwh.fact_payments`- факты платежей
- `dwh.fact_events` - события пользовательской активности

Модель реализована в формате Star Schema: dim_customers и dim_products как измерения, fact_orders, fact_payments, fact_events как факт-таблицы.
- `dwh.etl_quality_checks` - агрегированные проверки качества
- `dwh.etl_rejected_rows` - отбракованные строки с причиной

## Аналитические витрины

- `dwh.v_monthly_revenue`  выручка по месяцам и валютам
- `dwh.v_category_revenue`  выручка по категориям
- `dwh.v_customer_ltv` - LTV клиентов
- `dwh.v_event_funnel` - воронка событий view -> click -> purchase

## Краткий результат проверки данных

При локальном прогоне на текущем наборе данных ETL формирует такие очищенные таблицы:

| Таблица | Строк |
|---|---:|
| `dim_customers` | 684 |
| `dim_products` | 581 |
| `fact_orders` | 912 |
| `fact_payments` | 486 |
| `fact_events` | 1149 |

Основные проблемы сырья: дубли первичных ключей, невалидные даты (2025-99-99, broken-date, 32.13.2024), нечисловые суммы платежей (error_amount) и ссылки на отсутствующих клиентов/товары/заказы.
