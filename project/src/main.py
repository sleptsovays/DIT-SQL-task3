from __future__ import annotations

import argparse
from pathlib import Path

from src.config import PROCESSED_DATA_DIR, RAW_DATA_DIR
from src.extract import extract_all
from src.load import load_to_postgres
from src.transform import transform_all


def save_processed_tables(tables: dict, output_dir: Path = PROCESSED_DATA_DIR) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for table_name, df in tables.items():
        df.to_csv(output_dir / f"{table_name}.csv", index=False)


def print_summary(tables: dict) -> None:
    print("\nETL summary")
    print("-" * 40)
    for name, df in tables.items():
        print(f"{name:22s}: {len(df):5d} rows")

    checks = tables.get("etl_quality_checks")
    if checks is not None and not checks.empty:
        print("\nData quality checks")
        print(checks[["source_name", "check_name", "failed_rows"]].to_string(index=False))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="End-to-end ETL pipeline for mixed source files")
    parser.add_argument("--raw-dir", type=Path, default=RAW_DATA_DIR, help="Path to raw data files")
    parser.add_argument("--processed-dir", type=Path, default=PROCESSED_DATA_DIR, help="Where to save processed CSV files")
    parser.add_argument("--load", action="store_true", help="Load transformed data into PostgreSQL")
    parser.add_argument("--no-save", action="store_true", help="Do not save processed CSV files")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    raw_tables = extract_all(args.raw_dir)
    transformed_tables = transform_all(raw_tables)

    if not args.no_save:
        save_processed_tables(transformed_tables, args.processed_dir)

    if args.load:
        load_to_postgres(transformed_tables)

    print_summary(transformed_tables)


if __name__ == "__main__":
    main()
