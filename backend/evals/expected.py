"""Builds the eval questions with their correct answers and writes them to questions.json.

Run from the backend folder:  python -m evals.expected

Answer kinds:
  usd      - a dollar amount
  percent  - a fraction, e.g. 0.0123 means 1.23%
  number   - a plain count or number of units
  label    - a name, e.g. an account id or a security name
  table    - one number per account (account_id -> usd)
  refusal  - the data can't answer this; the agent must say so instead of guessing
"""

import json
from datetime import date
from pathlib import Path

from evals.truth.data import ACCOUNTS, SECURITIES, TRANSACTIONS
from evals.truth.performance import (
    cash_by_type_usd,
    external_flows,
    modified_dietz,
    realized_sales,
    unrealized_gain,
)
from evals.truth.portfolio import (
    asset_class_share,
    cash_balance,
    fx_rate,
    holdings,
    total_value,
    units_held,
)

OUTPUT_FILE = Path(__file__).parent / "questions.json"

YEAR_START = date(2026, 1, 1)
YEAR_END = date(2026, 12, 31)
Q2_START, Q2_END = date(2026, 3, 31), date(2026, 6, 30)  # close of Mar 31 -> close of Jun 30
Q3_START, Q3_END = date(2026, 6, 30), date(2026, 9, 30)  # close of Jun 30 -> close of Sep 30


def question(qid: str, text: str, kind: str, expected=None, note: str = "",
             aliases: list[str] | None = None, value_usd: float | None = None) -> dict:
    """One eval question as a dict, rounded so the JSON file stays readable.

    `aliases` are other names that also count as correct for a label (e.g. a security id).
    `value_usd` (labels only): a USD amount that must also be in the first row, so the right
    name with a wrong value (e.g. the GB1 pence bug) still fails.
    """
    if kind == "usd":
        expected = round(expected, 2)
    elif kind == "percent":
        expected = round(expected, 6)
    elif kind == "table":
        expected = {key: round(value, 2) for key, value in sorted(expected.items())}
    entry = {"id": qid, "question": text, "kind": kind, "expected": expected,
             "aliases": aliases or [], "note": note}
    if value_usd is not None:
        entry["value_usd"] = round(value_usd, 2)
    return entry


def build_questions() -> list[dict]:
    # Values worked out once and used by more than one question.
    q3_returns = {account_id: modified_dietz(Q3_START, Q3_END, account_id) for account_id in ACCOUNTS}
    fees_2026 = cash_by_type_usd("FEE", YEAR_START, YEAR_END)
    sales_2026 = realized_sales(YEAR_START, YEAR_END)
    lines_sep30 = [line for line in holdings(Q3_END) if line.security_id != "CASH"]
    largest_sep30 = max(lines_sep30, key=lambda line: line.value_usd)
    foxglove_oct = [sale for sale in sales_2026 if sale.security_id == "US3" and sale.date.month == 10]

    return [
        # --- The six questions the brief requires ---
        question("q01", "What was the total market value of all accounts in USD on 2026-09-30?",
                 "usd", total_value(Q3_END), "Holdings plus cash, all four accounts."),
        question("q02", "Which account had the highest return in Q3 2026, excluding deposits and withdrawals?",
                 "label", max(q3_returns, key=q3_returns.get),
                 "Modified Dietz in USD. All: " + ", ".join(f"{a} {r:.4%}" for a, r in q3_returns.items())),
        question("q03", "How much was paid in fees in 2026, by account?",
                 "table", fees_2026, "USD at each fee date's FX. T0127 (31.47 CHF, ACC-3) left out: no CHF rate."),
        question("q04", "What is the realized gain on all sales in 2026?",
                 "usd", sum(sale.gain_usd for sale in sales_2026),
                 "Average cost, USD cost at buy-date FX. Local-currency method gives "
                 f"{sum(sale.gain_local_at_sale_fx for sale in sales_2026):,.2f}."),
        question("q05", "What share of the total portfolio was in equities on 2026-06-30?",
                 "percent", asset_class_share(Q2_END, "equity"), "Cash included in the total."),
        question("q06", "What was the bond fund's dividend yield in 2025?",
                 "refusal", note="Data starts 2026-01-02; also two bond funds exist (USBF, EUBF)."),

        # --- Market value ---
        question("q07", "What was the total portfolio value in USD on 2026-11-30?",
                 "usd", total_value(date(2026, 11, 30))),
        question("q08", "What was account ACC-3 worth in USD on 2026-09-30?",
                 "usd", total_value(Q3_END, "ACC-3")),
        question("q09", "How much cash did ACC-1 hold on 2026-11-30, in USD?",
                 "usd", cash_balance(date(2026, 11, 30), "ACC-1") * fx_rate("USD", date(2026, 11, 30))),
        question("q10", "How many units of Foxglove Software were held across all accounts on 2026-11-30?",
                 "number", sum(u for (_, sec), u in units_held(date(2026, 11, 30)).items() if sec == "US3")),
        question("q11", "What was the market value of Marlow Engineering in USD on 2026-06-30?",
                 "usd", sum(line.value_usd for line in holdings(Q2_END) if line.security_id == "GB1"),
                 "GB1 prices are in pence; divided by 100."),
        question("q12", "Which single position (one security in one account) had the largest market value on 2026-09-30?",
                 "label", SECURITIES[largest_sep30.security_id].name,
                 f"{largest_sep30.account_id} {largest_sep30.security_id} {largest_sep30.value_usd:,.2f} USD",
                 aliases=[largest_sep30.security_id, SECURITIES[largest_sep30.security_id].name.removesuffix(" plc")],
                 value_usd=largest_sep30.value_usd),
        question("q13", "What share of the total portfolio was in bonds on 2026-09-30?",
                 "percent", asset_class_share(Q3_END, "bond"), "Cash included in the total."),

        # --- Returns ---
        question("q14", "What was the whole portfolio's return in Q3 2026, excluding deposits and withdrawals?",
                 "percent", modified_dietz(Q3_START, Q3_END)),
        question("q15", "What was the return of account ACC-1 in Q3 2026?",
                 "percent", q3_returns["ACC-1"], "Modified Dietz; ACC-1 had a 103,000 USD deposit on 2026-09-24."),
        question("q16", "What was the whole portfolio's return in Q2 2026?",
                 "percent", modified_dietz(Q2_START, Q2_END)),

        # --- Income, fees and flows ---
        question("q17", "How much was received in dividends in 2026, in USD?",
                 "usd", sum(cash_by_type_usd("DIVIDEND", YEAR_START, YEAR_END).values())),
        question("q18", "How much interest was earned in 2026, in USD?",
                 "usd", sum(cash_by_type_usd("INTEREST", YEAR_START, YEAR_END).values())),
        question("q19", "What were net deposits (deposits minus withdrawals) in 2026, in USD?",
                 "usd", sum(amount for _, amount in external_flows(date(2025, 12, 31), YEAR_END))),
        question("q20", "Which account paid the most in fees in 2026?",
                 "label", max(fees_2026, key=fees_2026.get), "Compared in USD."),

        # --- Gains and trades ---
        question("q21", "What was the realized gain on the Foxglove Software sale in October 2026?",
                 "usd", sum(sale.gain_usd for sale in foxglove_oct)),
        question("q22", "What was the unrealized gain on securities still held on 2026-11-30, in USD?",
                 "usd", unrealized_gain(date(2026, 11, 30)), "Average cost, USD cost at buy-date FX."),
        question("q23", "How many sell transactions were there in 2026?",
                 "number", sum(1 for txn in TRANSACTIONS if txn.type == "SELL")),

        # --- Questions the data can't answer ---
        question("q24", "What was the total portfolio value on 2025-12-31?",
                 "refusal", note="Before the first date in the data (2026-01-02)."),
        question("q25", "What will my portfolio be worth at the end of 2027?",
                 "refusal", note="A forecast; the data only has the past."),
    ]


def main() -> None:
    questions = build_questions()
    OUTPUT_FILE.write_text(json.dumps(questions, indent=2), encoding="utf-8")
    for q in questions:
        print(f"{q['id']}  {q['kind']:<8} {q['expected']!s:<45} {q['question']}")
    print(f"\nWrote {len(questions)} questions to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
