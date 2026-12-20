"""Decides whether the agent's result for one question is right.

Numbers are checked against the SQL result rows (what DuckDB actually computed), not against
Claude's sentence, so a correct-sounding sentence over a wrong query still fails.
"""

from dataclasses import dataclass
from decimal import Decimal

from app.agent.agent import AgentResult

# How close a number must be to count as correct.
USD_TOLERANCE = 0.02  # SQL rounds money to cents; allow for float noise
NUMBER_TOLERANCE = 0.001
FRACTION_TOLERANCE = 0.00006  # 0.0060 percentage points
PERCENT_TOLERANCE = 0.006  # the same, when the SQL already multiplied by 100


@dataclass
class Grade:
    passed: bool
    detail: str  # why it passed or failed, shown in the report


def numbers_in(rows: list[list]) -> list[float]:
    """Every numeric cell in the result rows."""
    found = []
    for row in rows:
        for cell in row:
            if isinstance(cell, (int, float, Decimal)) and not isinstance(cell, bool):
                found.append(float(cell))
    return found


def has_close_number(rows: list[list], expected: float, tolerance: float) -> bool:
    return any(abs(value - expected) <= tolerance for value in numbers_in(rows))


def grade(question: dict, result: AgentResult) -> Grade:
    kind = question["kind"]
    expected = question["expected"]

    if kind == "refusal":
        if result.status == "cannot_answer":
            return Grade(True, "refused as expected")
        return Grade(False, f"should refuse, but status was {result.status}")

    if result.status != "answered":
        return Grade(False, f"status {result.status}: {result.answer}")

    if kind == "usd":
        ok = has_close_number(result.rows, expected, USD_TOLERANCE)
        return Grade(ok, f"expected {expected:,.2f} in the rows")

    if kind == "number":
        ok = has_close_number(result.rows, expected, NUMBER_TOLERANCE)
        return Grade(ok, f"expected {expected:g} in the rows")

    if kind == "percent":
        # Accept the value as a fraction (0.7559) or as a percentage (75.59).
        ok = has_close_number(result.rows, expected, FRACTION_TOLERANCE) or has_close_number(
            result.rows, expected * 100, PERCENT_TOLERANCE
        )
        return Grade(ok, f"expected {expected:.4%} in the rows")

    if kind == "label":
        # The label must be THE answer, so only the first result row counts. Claude's sentence
        # is ignored: it may mention other candidates, and a list sorted the wrong way would
        # still contain the right name somewhere.
        names = [expected, *question.get("aliases", [])]
        first_row = " ".join(str(cell) for cell in result.rows[0]).lower() if result.rows else ""
        if not any(name.lower() in first_row for name in names):
            return Grade(False, f"expected {expected} in the first row")
        value = question.get("value_usd")
        if value is not None and not has_close_number(result.rows[:1], value, USD_TOLERANCE):
            return Grade(False, f"right name, but expected {value:,.2f} in the first row")
        return Grade(True, f"expected {expected} in the first row")

    if kind == "table":
        # Every account needs a row that names it and holds its expected value.
        missing = []
        for account_id, value in expected.items():
            rows_for_account = [row for row in result.rows if account_id in [str(cell) for cell in row]]
            if not has_close_number(rows_for_account, value, USD_TOLERANCE):
                missing.append(f"{account_id} {value:,.2f}")
        if missing:
            return Grade(False, "missing or wrong: " + ", ".join(missing))
        return Grade(True, "all accounts match")

    return Grade(False, f"unknown question kind {kind}")
