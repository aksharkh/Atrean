"""Reads the CSV files into plain Python objects.

No DuckDB and nothing from the app/ folder on purpose: these answers check the agent,
so they must be worked out a different way from the agent's database.
"""

import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path

# This file is backend/evals/truth/data.py, so three folders up is the project root.
DATA_DIR = Path(__file__).resolve().parents[3] / "data"

# GB1 prices are in pence; the T0046 trade shows they should be in pounds.
PENCE_QUOTED = {"GB1"}


@dataclass(frozen=True)
class Account:
    account_id: str
    owner: str
    account_type: str
    currency: str


@dataclass(frozen=True)
class Security:
    security_id: str
    name: str
    asset_class: str
    currency: str


@dataclass(frozen=True)
class Transaction:
    txn_id: str
    date: date
    account_id: str
    type: str
    security_id: str | None
    units: float | None
    amount: float
    currency: str


def read_rows(file_name: str) -> list[dict[str, str]]:
    """Read one CSV file into a list of {column: text value} rows."""
    with open(DATA_DIR / file_name, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def load_accounts() -> dict[str, Account]:
    accounts = {}
    for row in read_rows("accounts.csv"):
        accounts[row["account_id"]] = Account(
            account_id=row["account_id"],
            owner=row["owner"],
            account_type=row["account_type"],
            currency=row["currency"],
        )
    return accounts


def load_securities() -> dict[str, Security]:
    securities = {}
    for row in read_rows("securities.csv"):
        securities[row["security_id"]] = Security(
            security_id=row["security_id"],
            name=row["name"],
            asset_class=row["asset_class"],
            currency=row["currency"],
        )
    return securities


def load_transactions() -> list[Transaction]:
    transactions = []
    for row in read_rows("transactions.csv"):
        transactions.append(
            Transaction(
                txn_id=row["txn_id"],
                date=date.fromisoformat(row["date"]),
                account_id=row["account_id"],
                type=row["type"],
                security_id=row["security_id"] or None,
                units=float(row["units"]) if row["units"] else None,
                amount=float(row["amount"]),
                currency=row["currency"],
            )
        )
    # Oldest first, so code can walk through history in order.
    transactions.sort(key=lambda t: (t.date, t.txn_id))
    return transactions


def load_prices() -> dict[tuple[str, date], float]:
    """(security_id, date) -> closing price in the security's currency, pence fixed."""
    prices = {}
    for row in read_rows("prices.csv"):
        close = float(row["close"])
        if row["security_id"] in PENCE_QUOTED:
            close = close / 100
        prices[(row["security_id"], date.fromisoformat(row["date"]))] = close
    return prices


def load_fx_rates() -> dict[tuple[str, date], float]:
    """(currency, date) -> USD value of one unit of that currency."""
    rates = {}
    for row in read_rows("fx_rates.csv"):
        rates[(row["currency"], date.fromisoformat(row["date"]))] = float(row["rate_to_usd"])
    return rates


# Loaded once, when this module is first imported.
ACCOUNTS = load_accounts()
SECURITIES = load_securities()
TRANSACTIONS = load_transactions()
PRICES = load_prices()
FX_RATES = load_fx_rates()

# First and last day that has prices: questions outside this range can't be answered.
DATA_START = min(day for _, day in PRICES)
DATA_END = max(day for _, day in PRICES)
