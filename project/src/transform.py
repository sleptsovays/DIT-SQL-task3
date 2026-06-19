from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Iterable

import pandas as pd

from src.config import (
    VALID_CURRENCIES,
    VALID_EVENT_TYPES,
    VALID_ORDER_STATUSES,
    VALID_PAYMENT_METHODS,
)

EMPTY_VALUES = {"", "nan", "none", "null", "unknown", "n/a", "na"}


class QualityTracker:
    """Collects compact data-quality statistics and rejected rows."""

    def __init__(self) -> None:
        self.checks: list[dict] = []
        self.rejected_rows: list[dict] = []
        self._created_at = datetime.now(timezone.utc).replace(tzinfo=None)

    def add_check(self, source: str, check_name: str, total_rows: int, failed_rows: int) -> None:
        self.checks.append(
            {
                "source_name": source,
                "check_name": check_name,
                "total_rows": int(total_rows),
                "failed_rows": int(failed_rows),
                "passed_rows": int(total_rows - failed_rows),
                "created_at": self._created_at,
            }
        )

    def reject(self, source: str, reason: str, rows: pd.DataFrame, key_column: str | None = None) -> None:
        if rows.empty:
            return

        raw_rows = rows.astype(object).where(pd.notna(rows), None)
        for _, row in raw_rows.iterrows():
            key_value = None
            if key_column and key_column in row.index:
                key_value = row[key_column]
            self.rejected_rows.append(
                {
                    "source_name": source,
                    "reason": reason,
                    "record_key": None if key_value is None else str(key_value),
                    "raw_record": json.dumps(row.to_dict(), ensure_ascii=False, default=str),
                    "created_at": self._created_at,
                }
            )

    def checks_df(self) -> pd.DataFrame:
        return pd.DataFrame(self.checks)

    def rejected_df(self) -> pd.DataFrame:
        columns = ["source_name", "reason", "record_key", "raw_record", "created_at"]
        return pd.DataFrame(self.rejected_rows, columns=columns)


def _clean_text(value):
    if pd.isna(value):
        return None
    value = str(value).strip()
    if value.lower() in EMPTY_VALUES:
        return None
    return value


def _clean_name(value):
    value = _clean_text(value)
    return None if value is None else re.sub(r"\s+", " ", value).title()


def _clean_email(value):
    value = _clean_text(value)
    return None if value is None else value.lower()


def _clean_phone(value):
    value = _clean_text(value)
    if value is None:
        return None
    digits = re.sub(r"\D", "", value)
    if not digits:
        return None
    if len(digits) == 10:
        return "+7" + digits
    if len(digits) == 11 and digits.startswith("8"):
        return "+7" + digits[1:]
    if len(digits) == 11 and digits.startswith("7"):
        return "+" + digits
    return None


def _to_datetime(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, errors="coerce", format="mixed")


def _to_numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def _drop_duplicate_pk(df: pd.DataFrame, source: str, pk: str, quality: QualityTracker) -> pd.DataFrame:
    duplicated_mask = df[pk].duplicated(keep="first")
    quality.add_check(source, f"duplicate_{pk}", len(df), int(duplicated_mask.sum()))
    quality.reject(source, f"duplicate_{pk}", df.loc[duplicated_mask], pk)
    return df.loc[~duplicated_mask].copy()


def _reject_by_mask(
    df: pd.DataFrame,
    mask: pd.Series,
    source: str,
    reason: str,
    quality: QualityTracker,
    key_column: str,
) -> pd.DataFrame:
    mask = mask.fillna(False)
    quality.add_check(source, reason, len(df), int(mask.sum()))
    quality.reject(source, reason, df.loc[mask], key_column)
    return df.loc[~mask].copy()


def transform_customers(raw: pd.DataFrame, quality: QualityTracker) -> pd.DataFrame:
    source = "customers"
    df = raw.copy()
    df["customer_id"] = _to_numeric(df["customer_id"]).astype("Int64")
    df = _drop_duplicate_pk(df, source, "customer_id", quality)

    df["full_name"] = df["full_name"].map(_clean_name)
    df["email"] = df["email"].map(_clean_email)
    df["phone"] = df["phone"].map(_clean_phone)
    df["city"] = df["city"].map(_clean_text)
    df["created_at"] = _to_datetime(df["created_at"])

    invalid_mask = df["customer_id"].isna() | df["full_name"].isna() | df["created_at"].isna()
    df = _reject_by_mask(df, invalid_mask, source, "invalid_required_customer_fields", quality, "customer_id")

    return df[["customer_id", "full_name", "email", "phone", "city", "created_at"]]


def transform_products(raw: pd.DataFrame, quality: QualityTracker) -> pd.DataFrame:
    source = "products"
    df = raw.copy()
    df["product_id"] = _to_numeric(df["product_id"]).astype("Int64")
    df = _drop_duplicate_pk(df, source, "product_id", quality)

    df["product_name"] = df["product_name"].map(_clean_text)
    df["category"] = df["category"].map(_clean_text)
    df["currency"] = df["currency"].map(lambda x: _clean_text(x).upper() if _clean_text(x) else None)
    df["price"] = _to_numeric(df["price"])
    df["is_active"] = df["is_active"].astype(bool)

    invalid_mask = (
        df["product_id"].isna()
        | df["product_name"].isna()
        | df["category"].isna()
        | df["price"].isna()
        | (df["price"] < 0)
        | ~df["currency"].isin(VALID_CURRENCIES)
    )
    df = _reject_by_mask(df, invalid_mask, source, "invalid_product_fields", quality, "product_id")

    return df[["product_id", "product_name", "category", "price", "currency", "is_active"]]


def transform_orders(
    raw: pd.DataFrame,
    customers: pd.DataFrame,
    products: pd.DataFrame,
    quality: QualityTracker,
) -> pd.DataFrame:
    source = "orders"
    df = raw.copy()
    for col in ["order_id", "customer_id", "product_id", "quantity"]:
        df[col] = _to_numeric(df[col]).astype("Int64")
    df["unit_price"] = _to_numeric(df["unit_price"])
    df["currency"] = df["currency"].map(lambda x: _clean_text(x).upper() if _clean_text(x) else None)
    df["status"] = df["status"].map(lambda x: _clean_text(x).lower() if _clean_text(x) else None)
    df["order_timestamp"] = _to_datetime(df["order_timestamp"])

    df = _drop_duplicate_pk(df, source, "order_id", quality)

    valid_customers = set(customers["customer_id"].dropna().astype(int))
    valid_products = set(products["product_id"].dropna().astype(int))
    invalid_mask = (
        df["order_id"].isna()
        | df["customer_id"].isna()
        | df["product_id"].isna()
        | df["quantity"].isna()
        | df["unit_price"].isna()
        | df["order_timestamp"].isna()
        | (df["quantity"] <= 0)
        | (df["unit_price"] < 0)
        | ~df["currency"].isin(VALID_CURRENCIES)
        | ~df["status"].isin(VALID_ORDER_STATUSES)
        | ~df["customer_id"].isin(valid_customers)
        | ~df["product_id"].isin(valid_products)
    )
    df = _reject_by_mask(df, invalid_mask, source, "invalid_order_fields_or_fk", quality, "order_id")
    df["order_amount"] = df["quantity"].astype(float) * df["unit_price"].astype(float)

    return df[
        [
            "order_id",
            "customer_id",
            "product_id",
            "quantity",
            "unit_price",
            "order_amount",
            "currency",
            "order_timestamp",
            "status",
        ]
    ]


def transform_payments(raw: pd.DataFrame, orders: pd.DataFrame, quality: QualityTracker) -> pd.DataFrame:
    source = "payments"
    df = raw.copy()
    for col in ["payment_id", "order_id"]:
        df[col] = _to_numeric(df[col]).astype("Int64")
    df["payment_method"] = df["payment_method"].map(lambda x: _clean_text(x).lower() if _clean_text(x) else None)
    df["amount"] = _to_numeric(df["amount"])
    df["currency"] = df["currency"].map(lambda x: _clean_text(x).upper() if _clean_text(x) else None)
    df["payment_timestamp"] = _to_datetime(df["payment_timestamp"])

    df = _drop_duplicate_pk(df, source, "payment_id", quality)
    valid_orders = set(orders["order_id"].dropna().astype(int))

    invalid_mask = (
        df["payment_id"].isna()
        | df["order_id"].isna()
        | df["amount"].isna()
        | df["payment_timestamp"].isna()
        | (df["amount"] < 0)
        | ~df["currency"].isin(VALID_CURRENCIES)
        | ~df["payment_method"].isin(VALID_PAYMENT_METHODS)
        | ~df["order_id"].isin(valid_orders)
    )
    df = _reject_by_mask(df, invalid_mask, source, "invalid_payment_fields_or_fk", quality, "payment_id")

    return df[["payment_id", "order_id", "payment_method", "amount", "currency", "payment_timestamp"]]


def transform_events(
    raw: pd.DataFrame,
    customers: pd.DataFrame,
    products: pd.DataFrame,
    quality: QualityTracker,
) -> pd.DataFrame:
    source = "events"
    df = raw.copy()
    for col in ["event_id", "customer_id", "product_id"]:
        df[col] = _to_numeric(df[col]).astype("Int64")
    df["event_type"] = df["event_type"].map(lambda x: _clean_text(x).lower() if _clean_text(x) else None)
    df["event_timestamp"] = _to_datetime(df["event_timestamp"])

    df = _drop_duplicate_pk(df, source, "event_id", quality)
    valid_customers = set(customers["customer_id"].dropna().astype(int))
    valid_products = set(products["product_id"].dropna().astype(int))

    invalid_mask = (
        df["event_id"].isna()
        | df["customer_id"].isna()
        | df["product_id"].isna()
        | df["event_timestamp"].isna()
        | ~df["event_type"].isin(VALID_EVENT_TYPES)
        | ~df["customer_id"].isin(valid_customers)
        | ~df["product_id"].isin(valid_products)
    )
    df = _reject_by_mask(df, invalid_mask, source, "invalid_event_fields_or_fk", quality, "event_id")

    return df[["event_id", "customer_id", "product_id", "event_type", "event_timestamp"]]


def transform_all(raw_tables: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    quality = QualityTracker()

    customers = transform_customers(raw_tables["customers"], quality)
    products = transform_products(raw_tables["products"], quality)
    orders = transform_orders(raw_tables["orders"], customers, products, quality)
    payments = transform_payments(raw_tables["payments"], orders, quality)
    events = transform_events(raw_tables["events"], customers, products, quality)

    return {
        "dim_customers": customers,
        "dim_products": products,
        "fact_orders": orders,
        "fact_payments": payments,
        "fact_events": events,
        "etl_quality_checks": quality.checks_df(),
        "etl_rejected_rows": quality.rejected_df(),
    }
