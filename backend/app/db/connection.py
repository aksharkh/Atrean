"""Holds the one in-memory DuckDB database and runs SQL queries on it."""

import duckdb

from app.db.loader import load_database

# The single shared connection. None until the first time someone asks for it.
_connection: duckdb.DuckDBPyConnection | None = None


def get_connection() -> duckdb.DuckDBPyConnection:
    """Return the database, creating it and loading the CSVs the first time."""
    global _connection
    if _connection is None:
        _connection = duckdb.connect(":memory:")
        load_database(_connection)
        # Data is loaded, so lock the database: queries (including ones the model writes)
        # can no longer read or write files on disk or change these settings back.
        _connection.execute("SET enable_external_access = false")
        _connection.execute("SET lock_configuration = true")
    return _connection


def run_query(sql: str) -> tuple[list[str], list[tuple]]:
    """Run one SQL query and return (column names, rows)."""
    cursor = get_connection().cursor()
    try:
        cursor.execute(sql)
        columns = [column[0] for column in cursor.description]
        rows = cursor.fetchall()
        return columns, rows
    finally:
        cursor.close()


# Lets you try it from the terminal:  python -m app.db.connection
if __name__ == "__main__":
    for table in ["accounts", "securities", "transactions", "prices", "fx_rates"]:
        _, rows = run_query(f"SELECT COUNT(*) FROM {table}")
        print(f"{table}: {rows[0][0]} rows")
