"""Checks that SQL written by the model only reads data, before we run it.

This is the first line of defence. The second is in db/connection.py: the database itself
is locked so it can't touch files or change its settings.
"""

import re

# Words that change data or settings. A read-only query never needs them.
FORBIDDEN_WORDS = [
    "INSERT", "UPDATE", "DELETE", "MERGE", "DROP", "CREATE", "ALTER", "TRUNCATE",
    "ATTACH", "DETACH", "COPY", "EXPORT", "IMPORT", "INSTALL", "LOAD", "PRAGMA",
    "SET", "RESET", "CALL", "CHECKPOINT", "VACUUM", "GRANT",
]


class UnsafeSqlError(ValueError):
    """Raised when the SQL is not a single read-only query."""


def check_sql(sql: str) -> str:
    """Return the cleaned SQL if it is one SELECT (or WITH ... SELECT); raise otherwise."""
    cleaned = sql.strip().rstrip(";").strip()

    if not cleaned:
        raise UnsafeSqlError("The SQL is empty.")

    if ";" in cleaned:
        raise UnsafeSqlError("Only one SQL statement is allowed.")

    first_word = cleaned.split(None, 1)[0].upper()
    if first_word not in ("SELECT", "WITH"):
        raise UnsafeSqlError(f"The SQL must start with SELECT or WITH, not {first_word}.")

    # Ignore text inside quotes, so a value like 'DEPOSIT' or a column alias can't trip the check.
    without_strings = re.sub(r"'[^']*'", "''", cleaned)
    for word in FORBIDDEN_WORDS:
        if re.search(rf"\b{word}\b", without_strings, flags=re.IGNORECASE):
            raise UnsafeSqlError(f"The SQL uses a forbidden keyword: {word}.")

    return cleaned
