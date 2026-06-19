from pathlib import Path
import xml.etree.ElementTree as ET
import pandas as pd


def read_customers(raw_dir: Path) -> pd.DataFrame:
    return pd.read_csv(raw_dir / "customers.csv")


def read_payments(raw_dir: Path) -> pd.DataFrame:
    # В файле используется нестандартный разделитель ^.
    return pd.read_csv(raw_dir / "payments.csv", sep="^")


def read_products(raw_dir: Path) -> pd.DataFrame:
    return pd.read_excel(raw_dir / "products.xlsx", sheet_name="products")


def read_orders(raw_dir: Path) -> pd.DataFrame:
    return pd.read_json(raw_dir / "orders.json")


def read_events(raw_dir: Path) -> pd.DataFrame:
    rows = []
    root = ET.parse(raw_dir / "events.xml").getroot()
    for event in root.findall("event"):
        rows.append({child.tag: child.text for child in event})
    return pd.DataFrame(rows)


def extract_all(raw_dir: Path) -> dict[str, pd.DataFrame]:
    return {
        "customers": read_customers(raw_dir),
        "products": read_products(raw_dir),
        "orders": read_orders(raw_dir),
        "payments": read_payments(raw_dir),
        "events": read_events(raw_dir),
    }
