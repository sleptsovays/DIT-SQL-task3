from __future__ import annotations

import time
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from src.config import DATABASE_URL, SQL_DIR

LOAD_ORDER = [
    "dim_customers",
    "dim_products",
    "fact_orders",
    "fact_payments",
    "fact_events",
    "etl_quality_checks",
    "etl_rejected_rows",
]


def build_engine(database_url: str = DATABASE_URL) -> Engine:
    return create_engine(database_url, pool_pre_ping=True)


def wait_for_database(engine: Engine, attempts: int = 15, sleep_seconds: int = 2) -> None:
    last_error = None
    for _ in range(attempts):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return
        except Exception as exc:  # pragma: no cover - зависит от внешнего Postgres
            last_error = exc
            time.sleep(sleep_seconds)
    raise RuntimeError(f"PostgreSQL is not available: {last_error}")


def execute_sql_file(engine: Engine, path: Path) -> None:
    sql = path.read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.exec_driver_sql(sql)


def create_schema(engine: Engine, sql_dir: Path = SQL_DIR) -> None:
    ddl_files = sorted((sql_dir / "ddl").glob("*.sql"))
    for file_path in ddl_files:
        execute_sql_file(engine, file_path)


def truncate_target_tables(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.exec_driver_sql(
            """
            TRUNCATE TABLE
                dwh.fact_events,
                dwh.fact_payments,
                dwh.fact_orders,
                dwh.dim_products,
                dwh.dim_customers,
                dwh.etl_quality_checks,
                dwh.etl_rejected_rows
            RESTART IDENTITY CASCADE;
            """
        )


def load_to_postgres(tables: dict[str, pd.DataFrame], database_url: str = DATABASE_URL) -> None:
    engine = build_engine(database_url)
    wait_for_database(engine)
    create_schema(engine)
    truncate_target_tables(engine)

    for table_name in LOAD_ORDER:
        df = tables[table_name].copy()
        df.to_sql(
            table_name,
            engine,
            schema="dwh",
            if_exists="append",
            index=False,
            method="multi",
            chunksize=1000,
        )
