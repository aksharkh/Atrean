"""Checks that the CSVs load correctly and the views give sensible numbers.

Run from the backend folder:  python -m pytest
"""

from app.db.connection import run_query


def scalar(sql: str):
    """Run a query that returns one value and give back that value."""
    _, rows = run_query(sql)
    return rows[0][0]


def test_every_csv_row_is_loaded():
    assert scalar("SELECT COUNT(*) FROM accounts") == 4
    assert scalar("SELECT COUNT(*) FROM securities") == 10
    assert scalar("SELECT COUNT(*) FROM transactions") == 142
    assert scalar("SELECT COUNT(*) FROM prices") == 2370
    assert scalar("SELECT COUNT(*) FROM fx_rates") == 711


def test_gb1_price_is_converted_from_pence_to_pounds():
    # Raw price on the day of T0046 is 1354 (pence); the trade cost 98124.38 / 7247 = 13.54.
    raw = scalar("SELECT close FROM prices WHERE security_id = 'GB1' AND date = '2026-04-16'")
    clean = scalar("SELECT close FROM prices_clean WHERE security_id = 'GB1' AND date = '2026-04-16'")
    assert raw == 1354
    assert clean == 13.54


def test_chf_fee_is_left_out_of_cash():
    assert scalar("SELECT COUNT(*) FROM cash_movements WHERE txn_id = 'T0127'") == 0


def test_final_positions_match_buys_minus_sells():
    # ACC-1 bought 91 + 211 US1 and sold 153.
    units = scalar(
        "SELECT units FROM daily_positions "
        "WHERE date = '2026-11-30' AND account_id = 'ACC-1' AND security_id = 'US1'"
    )
    assert units == 91 + 211 - 153


def test_cash_never_goes_negative():
    assert scalar("SELECT MIN(cash) FROM daily_cash") > 0


def test_data_coverage_is_jan_2_to_nov_30():
    _, rows = run_query("SELECT CAST(first_date AS VARCHAR), CAST(last_date AS VARCHAR) FROM data_coverage")
    assert rows[0] == ("2026-01-02", "2026-11-30")


def test_realized_gain_of_one_sale_by_hand():
    # ACC-2 bought 423 US4 for 80,124.66, so average cost is 189.42 per unit.
    # T0084 sold 158 for 29,754.56: cost 158 x 189.42 = 29,928.36, gain -173.80.
    gain = scalar("SELECT gain_usd FROM realized_gains WHERE txn_id = 'T0084'")
    assert round(gain, 2) == -173.80


def test_q3_account_returns_match_answer_key():
    # Expected values come from evals/expected.py (plain Python, no DuckDB).
    _, rows = run_query(
        "SELECT account_id, modified_dietz_return FROM account_returns('2026-06-30', '2026-09-30') "
        "ORDER BY modified_dietz_return DESC"
    )
    returns = {account_id: round(value, 6) for account_id, value in rows}
    assert rows[0][0] == "ACC-3"
    assert returns == {"ACC-1": -0.031977, "ACC-2": -0.065093, "ACC-3": 0.017629, "ACC-4": -0.081748}


def test_portfolio_return_q3():
    value = scalar("SELECT modified_dietz_return FROM portfolio_return('2026-06-30', '2026-09-30')")
    assert round(value, 6) == -0.040517


def test_return_before_data_starts_is_null():
    # No value exists on 2025-12-31, so there is no return; the agent should refuse.
    assert scalar("SELECT modified_dietz_return FROM portfolio_return('2025-12-31', '2026-03-31')") is None
