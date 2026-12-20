"""Loads the CSV files into DuckDB tables, then creates the cleaned views from views.sql."""

from pathlib import Path

import duckdb

from app.config import DATA_DIR
from app.db.cost_basis import build_cost_tables

# views.sql sits in the same folder as this file.
VIEWS_FILE = Path(__file__).parent / "views.sql"

# One entry per CSV file: table name -> {column name: column type}.
# We give the types ourselves so DuckDB never has to guess them.
TABLES: dict[str, dict[str, str]] = {
    "accounts": {
        "account_id": "VARCHAR",
        "owner": "VARCHAR",
        "account_type": "VARCHAR",
        "currency": "VARCHAR",
    },
    "securities": {
        "security_id": "VARCHAR",
        "name": "VARCHAR",
        "asset_class": "VARCHAR",
        "currency": "VARCHAR",
    },
    "transactions": {
        "txn_id": "VARCHAR",
        "date": "DATE",
        "account_id": "VARCHAR",
        "type": "VARCHAR",
        "security_id": "VARCHAR",
        "units": "DOUBLE",
        "amount": "DOUBLE",
        "currency": "VARCHAR",
    },
    "prices": {
        "security_id": "VARCHAR",
        "date": "DATE",
        "close": "DOUBLE",
    },
    "fx_rates": {
        "currency": "VARCHAR",
        "date": "DATE",
        "rate_to_usd": "DOUBLE",
    },
}


def load_database(con: duckdb.DuckDBPyConnection) -> None:
    """Create one table per CSV file, then the average-cost tables, then the views."""
    for table_name, column_types in TABLES.items():
        csv_path = DATA_DIR / f"{table_name}.csv"
        relation = con.read_csv(str(csv_path), header=True, dtype=column_types)
        relation.create(table_name)

    # Must run before views.sql: some views read the tables it creates.
    build_cost_tables(con)

    con.execute(VIEWS_FILE.read_text(encoding="utf-8"))
