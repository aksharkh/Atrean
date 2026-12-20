"""What the portfolio held and was worth on a given day: units, cash and USD values."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date

from evals.truth.data import ACCOUNTS, FX_RATES, PRICES, SECURITIES, TRANSACTIONS, Transaction

# Transaction types that add cash to the account. All other types take cash out.
CASH_IN_TYPES = {"DEPOSIT", "SELL", "DIVIDEND", "INTEREST"}


@dataclass(frozen=True)
class Holding:
    """One line of the portfolio on a day: a security, or the account's cash."""

    account_id: str
    security_id: str  # "CASH" for the cash line
    asset_class: str  # "equity", "bond" or "cash"
    value_usd: float


def fx_rate(currency: str, day: date) -> float:
    """USD value of one unit of `currency` on `day`."""
    return FX_RATES[(currency, day)]


def counts_as_cash(txn: Transaction) -> bool:
    """False only for T0127: a CHF fee on a EUR account, and there is no CHF rate."""
    return txn.currency == ACCOUNTS[txn.account_id].currency


def units_held(day: date) -> dict[tuple[str, str], float]:
    """(account_id, security_id) -> units held at the end of `day`."""
    units: dict[tuple[str, str], float] = defaultdict(float)
    for txn in TRANSACTIONS:
        if txn.date > day:
            break
        if txn.type == "BUY":
            units[(txn.account_id, txn.security_id)] += txn.units
        elif txn.type == "SELL":
            units[(txn.account_id, txn.security_id)] -= txn.units
    return {key: amount for key, amount in units.items() if amount != 0}


def cash_balance(day: date, account_id: str) -> float:
    """Cash in the account at the end of `day`, in the account's own currency."""
    balance = 0.0
    for txn in TRANSACTIONS:
        if txn.date > day:
            break
        if txn.account_id != account_id or not counts_as_cash(txn):
            continue
        if txn.type in CASH_IN_TYPES:
            balance += txn.amount
        else:
            balance -= txn.amount
    return balance


def holdings(day: date) -> list[Holding]:
    """Every security and every cash balance on `day`, valued in USD."""
    lines = []
    for (account_id, security_id), units in units_held(day).items():
        security = SECURITIES[security_id]
        price = PRICES[(security_id, day)]
        value = units * price * fx_rate(security.currency, day)
        lines.append(Holding(account_id, security_id, security.asset_class, value))

    for account_id, account in ACCOUNTS.items():
        cash = cash_balance(day, account_id)
        if cash != 0:
            value = cash * fx_rate(account.currency, day)
            lines.append(Holding(account_id, "CASH", "cash", value))
    return lines


def total_value(day: date, account_id: str | None = None) -> float:
    """Value in USD of the whole portfolio, or of one account if `account_id` is given."""
    return sum(
        line.value_usd
        for line in holdings(day)
        if account_id is None or line.account_id == account_id
    )


def asset_class_share(day: date, asset_class: str) -> float:
    """Fraction (0..1) of the whole portfolio, cash included, in one asset class."""
    lines = holdings(day)
    in_class = sum(line.value_usd for line in lines if line.asset_class == asset_class)
    return in_class / sum(line.value_usd for line in lines)
