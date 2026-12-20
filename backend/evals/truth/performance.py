"""How the portfolio performed: Modified Dietz returns, realized/unrealized gains, income."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date

from evals.truth.data import TRANSACTIONS
from evals.truth.portfolio import counts_as_cash, fx_rate, holdings, total_value


# ---------- Returns ----------


def external_flows(start: date, end: date, account_id: str | None = None) -> list[tuple[date, float]]:
    """Deposits (+) and withdrawals (-) after `start` up to and including `end`, in USD."""
    flows = []
    for txn in TRANSACTIONS:
        if not (start < txn.date <= end):
            continue
        if account_id is not None and txn.account_id != account_id:
            continue
        if txn.type == "DEPOSIT":
            flows.append((txn.date, txn.amount * fx_rate(txn.currency, txn.date)))
        elif txn.type == "WITHDRAWAL":
            flows.append((txn.date, -txn.amount * fx_rate(txn.currency, txn.date)))
    return flows


def modified_dietz(start: date, end: date, account_id: str | None = None) -> float:
    """Return between the close of `start` and the close of `end`, ignoring money moved in/out.

    R = (V_end - V_start - F) / (V_start + sum(w_i * F_i)),  w_i = (D - d_i) / D
    D = days in the period, d_i = days from `start` to flow i.
    """
    v_start = total_value(start, account_id)
    v_end = total_value(end, account_id)
    period_days = (end - start).days
    flows = external_flows(start, end, account_id)

    net_flow = sum(amount for _, amount in flows)
    weighted_flow = sum(
        (period_days - (flow_date - start).days) / period_days * amount
        for flow_date, amount in flows
    )
    return (v_end - v_start - net_flow) / (v_start + weighted_flow)


# ---------- Gains (average cost) ----------


@dataclass(frozen=True)
class Sale:
    txn_id: str
    date: date
    account_id: str
    security_id: str
    units: float
    proceeds_usd: float  # sale amount x FX on the sale date
    cost_usd: float  # units x average cost per unit (each buy converted at its own date's FX)
    gain_usd: float  # proceeds_usd - cost_usd
    gain_local_at_sale_fx: float  # other method: gain in the security's currency x sale-date FX


def average_cost_ledger(until: date) -> tuple[list[Sale], dict[tuple[str, str], float]]:
    """Walk all trades up to `until` and track average cost.

    Returns (every sale with its gain, remaining USD cost of what is still held).
    With average cost, a sale removes cost at the current average; it does not change the average.
    """
    units: dict[tuple[str, str], float] = defaultdict(float)
    cost_usd: dict[tuple[str, str], float] = defaultdict(float)
    cost_local: dict[tuple[str, str], float] = defaultdict(float)
    sales = []

    for txn in TRANSACTIONS:
        if txn.date > until:
            break
        if txn.type not in ("BUY", "SELL"):
            continue
        key = (txn.account_id, txn.security_id)
        rate = fx_rate(txn.currency, txn.date)

        if txn.type == "BUY":
            units[key] += txn.units
            cost_usd[key] += txn.amount * rate
            cost_local[key] += txn.amount

        elif txn.type == "SELL":
            share_sold = txn.units / units[key]
            sold_cost_usd = cost_usd[key] * share_sold
            sold_cost_local = cost_local[key] * share_sold
            proceeds_usd = txn.amount * rate
            sales.append(
                Sale(
                    txn_id=txn.txn_id,
                    date=txn.date,
                    account_id=txn.account_id,
                    security_id=txn.security_id,
                    units=txn.units,
                    proceeds_usd=proceeds_usd,
                    cost_usd=sold_cost_usd,
                    gain_usd=proceeds_usd - sold_cost_usd,
                    gain_local_at_sale_fx=(txn.amount - sold_cost_local) * rate,
                )
            )
            units[key] -= txn.units
            cost_usd[key] -= sold_cost_usd
            cost_local[key] -= sold_cost_local

    remaining_cost = {key: cost for key, cost in cost_usd.items() if units[key] != 0}
    return sales, remaining_cost


def realized_sales(start: date, end: date) -> list[Sale]:
    """Sales dated from `start` to `end`, both included."""
    sales, _ = average_cost_ledger(end)
    return [sale for sale in sales if sale.date >= start]


def unrealized_gain(day: date) -> float:
    """USD market value of securities still held on `day` minus what they cost in USD."""
    _, remaining_cost = average_cost_ledger(day)
    market_value = sum(line.value_usd for line in holdings(day) if line.security_id != "CASH")
    return market_value - sum(remaining_cost.values())


# ---------- Income and fees ----------


def cash_by_type_usd(txn_type: str, start: date, end: date) -> dict[str, float]:
    """account_id -> total USD of one transaction type (e.g. FEE) from `start` to `end`.

    Each amount is converted at its own date's FX. The CHF fee (T0127) is left out: no CHF rate.
    """
    totals: dict[str, float] = defaultdict(float)
    for txn in TRANSACTIONS:
        if txn.type != txn_type or not (start <= txn.date <= end):
            continue
        if not counts_as_cash(txn):
            continue
        totals[txn.account_id] += txn.amount * fx_rate(txn.currency, txn.date)
    return dict(totals)
