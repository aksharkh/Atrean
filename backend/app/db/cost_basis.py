"""Average-cost bookkeeping, done in Python because it is a running calculation.

Builds two tables:
  realized_gains      one row per SELL: proceeds, cost and gain, in local currency and USD
  cost_basis_history  one row per BUY/SELL: units and total cost still held right after it
"""

import duckdb

# Every BUY and SELL, oldest first, with the FX rate of its own date.
TRADES_SQL = """
SELECT t.txn_id, t.date, t.account_id, t.security_id, t.type, t.units, t.amount,
       t.currency, fx.rate_to_usd
FROM transactions AS t
JOIN fx_rates AS fx ON fx.currency = t.currency AND fx.date = t.date
WHERE t.type IN ('BUY', 'SELL')
ORDER BY t.date, t.txn_id
"""

CREATE_TABLES_SQL = """
CREATE TABLE realized_gains (
    txn_id VARCHAR, date DATE, account_id VARCHAR, security_id VARCHAR, currency VARCHAR,
    units DOUBLE,
    proceeds_local DOUBLE, cost_local DOUBLE, gain_local DOUBLE,
    proceeds_usd DOUBLE, cost_usd DOUBLE, gain_usd DOUBLE
);
CREATE TABLE cost_basis_history (
    date DATE, account_id VARCHAR, security_id VARCHAR,
    units DOUBLE, cost_local DOUBLE, cost_usd DOUBLE
);
"""


def build_cost_tables(con: duckdb.DuckDBPyConnection) -> None:
    """Walk every trade in date order and fill realized_gains and cost_basis_history."""
    # (account_id, security_id) -> [units held, total local cost, total USD cost]
    books: dict[tuple[str, str], list[float]] = {}
    gains = []
    history = []

    for txn_id, day, account_id, security_id, txn_type, units, amount, currency, rate in con.execute(
        TRADES_SQL
    ).fetchall():
        key = (account_id, security_id)
        held, cost_local, cost_usd = books.get(key, [0.0, 0.0, 0.0])

        if txn_type == "BUY":
            held += units
            cost_local += amount
            cost_usd += amount * rate
        else:  # SELL: remove cost at the current average; the average itself does not change.
            share_sold = units / held
            sold_local = cost_local * share_sold
            sold_usd = cost_usd * share_sold
            gains.append((
                txn_id, day, account_id, security_id, currency, units,
                amount, sold_local, amount - sold_local,
                amount * rate, sold_usd, amount * rate - sold_usd,
            ))
            held -= units
            cost_local -= sold_local
            cost_usd -= sold_usd

        books[key] = [held, cost_local, cost_usd]
        history.append((day, account_id, security_id, held, cost_local, cost_usd))

    con.execute(CREATE_TABLES_SQL)
    con.executemany("INSERT INTO realized_gains VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", gains)
    con.executemany("INSERT INTO cost_basis_history VALUES (?, ?, ?, ?, ?, ?)", history)
