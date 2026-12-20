"""What we tell Claude, and the shape of the JSON we want back.

Two prompt versions, so the evals can compare them:
  v1  raw tables + the finance rules from the brief. Claude must work everything out itself.
  v2  v1 + our cleaned views and return macros, data notes and worked examples.
"""

from pydantic import BaseModel, Field

# ---------- The JSON shapes Claude must reply with ----------


class SqlPlan(BaseModel):
    """Reply to the first request: SQL that answers the question, or a reason it can't be answered."""

    can_answer: bool = Field(description="False if the data cannot answer the question.")
    reason: str = Field(description="If can_answer is false: why, in one sentence. Otherwise empty.")
    sql: str = Field(description="If can_answer is true: one DuckDB SELECT query. Otherwise empty.")


class WrittenAnswer(BaseModel):
    """Reply to the second request: the answer in words, using only values from the result rows."""

    answer: str = Field(description="Short direct answer quoting values exactly as they appear in the rows.")
    explanation: str = Field(description="One sentence on how the number was worked out.")


# ---------- Shared parts ----------

RAW_SCHEMA = """\
Tables (DuckDB), loaded unchanged from the CSV files:
  accounts(account_id, owner, account_type, currency)          -- 4 accounts: ACC-1..ACC-4
  securities(security_id, name, asset_class, currency)        -- asset_class: 'equity' or 'bond'
  transactions(txn_id, date, account_id, type, security_id, units, amount, currency)
      type: BUY, SELL, DIVIDEND, INTEREST, FEE, DEPOSIT, WITHDRAWAL
      amount is always positive; type gives the direction. BUY/SELL: units traded and amount = total
      cost/proceeds. Every transaction moves cash in its account (each account holds cash in its own currency).
  prices(security_id, date, close)          -- closing price per business day, in the security's currency
  fx_rates(currency, date, rate_to_usd)     -- USD value of one unit of the currency (USD rows are 1.0)
Data covers 2026-01-02 to 2026-11-30, business days only."""

FINANCE_RULES = """\
Finance rules:
- Market value = units x price x FX rate to USD on that date. Base currency is USD.
- Deposits and withdrawals are money the owner adds or takes out: not gains or losses.
- Realized gain = sale proceeds minus cost, using average cost for the units sold.
- Returns over a period with money moving in or out use Modified Dietz:
  R = (V_end - V_start - F) / (V_start + sum(w_i * F_i)), w_i = (D - d_i) / D,
  F_i = each deposit (+) / withdrawal (-), D = days in period, d_i = day of flow i."""

ANSWER_RULES = """\
Rules for your reply:
- Treat today as 2026-11-30, the last day of data. "Last quarter" means Q3 2026.
- If the question needs data outside 2026-01-02..2026-11-30, a forecast, or something the tables
  do not hold, set can_answer to false and explain why. Never guess.
- If the question is ambiguous in a way that changes the answer, choose the most reasonable reading
  and make the SQL show it (e.g. return one row per candidate).
- ALL arithmetic happens in SQL: sums, ratios, percentages (multiply by 100 in SQL and name the
  column *_pct), rounding (ROUND money to 2 decimals, percentages to 2). The final columns must be
  ready to quote without any further calculation.
- Return only the rows needed to answer, plus the inputs that show the working (e.g. start value,
  flows) as extra columns. Give columns clear names.
- One SELECT statement only (WITH is fine). DuckDB SQL syntax."""

# ---------- v2 extras: our views and macros ----------

VIEWS_SCHEMA = """\
Prefer these cleaned views and macros over the raw tables. They already handle the data issues.
  prices_clean(security_id, date, close)          -- GB1 is quoted in pence in prices; here it is in GBP
  trading_days(date)
  data_coverage(first_date, last_date)
  cash_movements(txn_id, date, account_id, type, security_id, currency, cash_change)  -- signed, account currency
  daily_positions(date, account_id, security_id, units)         -- units held at end of each business day
  daily_cash(date, account_id, cash)                            -- account currency
  daily_holdings_usd(date, account_id, security_id, asset_class, units, price, currency, rate_to_usd, value_usd)
  daily_cash_usd(date, account_id, currency, cash, rate_to_usd, value_usd)
  daily_values_usd(date, account_id, security_id, asset_class, value_usd)
      -- holdings AND cash (security_id 'CASH', asset_class 'cash'): use for total value and shares
  daily_account_value_usd(date, account_id, value_usd)          -- holdings + cash per account
  external_flows(txn_id, date, account_id, currency, amount, rate_to_usd, amount_usd)  -- deposit +, withdrawal -
  realized_gains(txn_id, date, account_id, security_id, currency, units, proceeds_local, cost_local,
                 gain_local, proceeds_usd, cost_usd, gain_usd)  -- one row per SELL, average cost;
      gain_usd uses buy-date FX for cost and sale-date FX for proceeds. Never SUM gain_local across currencies.
  daily_unrealized_gain_usd(date, account_id, security_id, units, market_value_usd, cost_usd, unrealized_gain_usd)
  account_returns(period_start, period_end)   -- TABLE MACRO, Modified Dietz per account in USD:
      returns account_id, start_day, end_day, start_value_usd, end_value_usd, net_flow_usd,
      weighted_flow_usd, modified_dietz_return (a fraction; NULL if the period starts before the data)
  portfolio_return(period_start, period_end)  -- TABLE MACRO, same columns for the whole portfolio
      A period runs from the close of period_start to the close of period_end, so
      Q1 = ('2025-12-31','2026-03-31') [not answerable: no data before 2026-01-02],
      Q2 = ('2026-03-31','2026-06-30'), Q3 = ('2026-06-30','2026-09-30'), a month = (last day of previous month, last day).

Data notes:
- "Market value of all accounts" / "total portfolio" includes cash.
- Fee T0127 is 31.47 CHF on a EUR account and there is no CHF FX rate: it is excluded from cash and
  USD totals. If a question is about fees, mention it (e.g. add a note column).
- Two bond funds exist: USBF (Northline Core Bond Fund, USD) and EUBF (Aurelia Euro Bond Fund, EUR).
- To convert a transaction to USD, join fx_rates on its currency and its own date."""

# Deliberately different from the eval questions, so the evals measure the agent, not memory.
EXAMPLES = """\
Examples:
Q: What was Mei Lin's retirement account worth on 2026-05-29?
SQL: SELECT v.account_id, ROUND(v.value_usd, 2) AS value_usd
     FROM daily_account_value_usd AS v JOIN accounts AS a USING (account_id)
     WHERE v.date = '2026-05-29' AND a.owner = 'Mei Lin' AND a.account_type = 'retirement'

Q: How did each account do in August 2026?
SQL: SELECT account_id, ROUND(modified_dietz_return * 100, 2) AS return_pct, ROUND(start_value_usd, 2) AS start_value_usd,
            ROUND(end_value_usd, 2) AS end_value_usd, ROUND(net_flow_usd, 2) AS net_flow_usd
     FROM account_returns('2026-07-31', '2026-08-31') ORDER BY modified_dietz_return DESC

Q: What share of the portfolio was cash on 2026-04-30?
SQL: SELECT ROUND(100 * SUM(value_usd) FILTER (WHERE asset_class = 'cash') / SUM(value_usd), 2) AS cash_share_pct,
            ROUND(SUM(value_usd), 2) AS total_value_usd
     FROM daily_values_usd WHERE date = '2026-04-30'"""


# ---------- The full prompts ----------


def sql_system_prompt(version: str) -> str:
    """System prompt for the first request (question -> SQL)."""
    intro = "You answer questions about an investment portfolio by writing one DuckDB SQL query."
    if version == "v1":
        parts = [intro, RAW_SCHEMA, FINANCE_RULES, ANSWER_RULES]
    elif version == "v2":
        parts = [intro, RAW_SCHEMA, VIEWS_SCHEMA, FINANCE_RULES, ANSWER_RULES, EXAMPLES]
    else:
        raise ValueError(f"Unknown prompt version: {version}")
    return "\n\n".join(parts)


ANSWER_SYSTEM_PROMPT = """\
You turn the result of a SQL query into a short answer for a portfolio app user.
- Quote numbers exactly as they appear in the rows. Do not add, subtract, multiply, round or
  convert anything yourself: all arithmetic was already done in SQL.
- Add units: USD amounts as e.g. "1,011,411.53 USD", *_pct columns with a % sign.
- The explanation is one sentence saying how the number was worked out (which data and method),
  mentioning any assumption or excluded data shown in the rows or the SQL.
- If the rows are empty or contain NULL where the answer should be, say the data can't answer it."""
