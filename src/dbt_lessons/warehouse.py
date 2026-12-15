"""The lab's "EL" step: land the raw CSVs in a DuckDB warehouse's `raw` schema.

In a real company an ingestion tool (Fivetran, Airbyte, dlt, a Python job...) does
this. dbt never loads raw data: it only transforms what is already in the warehouse.
That's the "T" in ELT, and the whole point of lesson 0.2.
"""

from __future__ import annotations

from pathlib import Path

import duckdb

from .paths import DATASETS

RAW_TABLES = ["customers", "products", "orders", "order_items", "payments"]

# Explicit types: raw data has a schema, even if it's messy. Strings stay strings
# (emails, statuses) so staging models have something to clean.
COLUMN_TYPES = {
    "customers": {
        "id": "INTEGER",
        "first_name": "VARCHAR",
        "last_name": "VARCHAR",
        "email": "VARCHAR",
        "signup_date": "VARCHAR",
        "country_code": "VARCHAR",
    },
    "products": {
        "id": "INTEGER",
        "sku": "VARCHAR",
        "name": "VARCHAR",
        "category": "VARCHAR",
        "price_cents": "INTEGER",
        "is_active": "BOOLEAN",
    },
    "orders": {
        "id": "INTEGER",
        "user_id": "INTEGER",
        "order_date": "DATE",
        "status": "VARCHAR",
        "_etl_loaded_at": "TIMESTAMP",
    },
    "order_items": {
        "id": "INTEGER",
        "order_id": "INTEGER",
        "product_id": "INTEGER",
        "quantity": "INTEGER",
        "unit_price_cents": "INTEGER",
    },
    "payments": {
        "id": "INTEGER",
        "order_id": "INTEGER",
        "payment_method": "VARCHAR",
        "status": "VARCHAR",
        "amount_cents": "INTEGER",
        "created_at": "TIMESTAMP",
    },
}


def load_raw(db_path: Path, dataset: str = "raw") -> dict[str, int]:
    """(Re)create schema `raw` in db_path from datasets/<dataset>/*.csv. Returns row counts."""
    src = DATASETS / dataset
    db_path.parent.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    with duckdb.connect(str(db_path)) as con:
        con.execute("create schema if not exists raw")
        for table in RAW_TABLES:
            cols = COLUMN_TYPES[table]
            col_spec = "{" + ", ".join(f"'{k}': '{v}'" for k, v in cols.items()) + "}"
            csv_path = (src / f"{table}.csv").as_posix()
            con.execute(
                f"create or replace table raw.{table} as "
                f"select * from read_csv('{csv_path}', header=true, columns={col_spec})"
            )
            counts[table] = con.execute(f"select count(*) from raw.{table}").fetchone()[0]  # type: ignore[index]
    return counts
