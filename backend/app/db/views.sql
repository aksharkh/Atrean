-- Cleaned views on top of the raw tables. The raw tables stay exactly as the CSV files.
-- A view is a saved SELECT: it holds no data, it runs every time it is queried.


-- 1. Prices with GB1 fixed. GB1 is quoted in pence (e.g. 1354) but its trade (T0046)
--    shows it costs 13.54 GBP, so we divide it by 100. All other prices are already right.
CREATE VIEW prices_clean AS
SELECT
    security_id,
    date,
    CASE WHEN security_id = 'GB1' THEN close / 100 ELSE close END AS close
FROM prices;


-- 2. Every business day in the data (2026-01-02 .. 2026-11-30).
CREATE VIEW trading_days AS
SELECT DISTINCT date
FROM prices;


-- 3. The cash effect of each transaction, in the account's own currency.
--    Money in (+): DEPOSIT, SELL, DIVIDEND, INTEREST. Money out (-): WITHDRAWAL, BUY, FEE.
--    Rows whose currency differs from the account's currency are left out: only T0127,
--    a CHF fee on a EUR account, and there is no CHF exchange rate to convert it.
CREATE VIEW cash_movements AS
SELECT
    t.txn_id,
    t.date,
    t.account_id,
    t.type,
    t.security_id,
    t.currency,
    CASE
        WHEN t.type IN ('DEPOSIT', 'SELL', 'DIVIDEND', 'INTEREST') THEN t.amount
        ELSE -t.amount
    END AS cash_change
FROM transactions AS t
JOIN accounts AS a ON a.account_id = t.account_id
WHERE t.currency = a.currency;


-- 4. Units of each security held in each account at the end of each day.
--    For every day, add up all BUYs (+units) and SELLs (-units) on or before that day.
CREATE VIEW daily_positions AS
SELECT
    d.date,
    t.account_id,
    t.security_id,
    SUM(CASE WHEN t.type = 'BUY' THEN t.units ELSE -t.units END) AS units
FROM trading_days AS d
JOIN transactions AS t ON t.date <= d.date
WHERE t.type IN ('BUY', 'SELL')
GROUP BY d.date, t.account_id, t.security_id
HAVING SUM(CASE WHEN t.type = 'BUY' THEN t.units ELSE -t.units END) <> 0;


-- 5. Cash balance of each account at the end of each day, in the account's currency.
CREATE VIEW daily_cash AS
SELECT
    d.date,
    c.account_id,
    SUM(c.cash_change) AS cash
FROM trading_days AS d
JOIN cash_movements AS c ON c.date <= d.date
GROUP BY d.date, c.account_id;


-- 6. Market value of each holding in USD: units x price x FX rate (security currency -> USD).
CREATE VIEW daily_holdings_usd AS
SELECT
    p.date,
    p.account_id,
    p.security_id,
    s.asset_class,
    p.units,
    pr.close AS price,
    s.currency,
    fx.rate_to_usd,
    p.units * pr.close * fx.rate_to_usd AS value_usd
FROM daily_positions AS p
JOIN securities AS s ON s.security_id = p.security_id
JOIN prices_clean AS pr ON pr.security_id = p.security_id AND pr.date = p.date
JOIN fx_rates AS fx ON fx.currency = s.currency AND fx.date = p.date;


-- 7. Cash of each account in USD: cash x FX rate (account currency -> USD).
CREATE VIEW daily_cash_usd AS
SELECT
    c.date,
    c.account_id,
    a.currency,
    c.cash,
    fx.rate_to_usd,
    c.cash * fx.rate_to_usd AS value_usd
FROM daily_cash AS c
JOIN accounts AS a ON a.account_id = c.account_id
JOIN fx_rates AS fx ON fx.currency = a.currency AND fx.date = c.date;


-- 8. Holdings and cash together, one row per (day, account, asset).
--    Cash shows up as security_id 'CASH' with asset_class 'cash'.
--    Total value, value per account and share per asset class all come from this view.
CREATE VIEW daily_values_usd AS
SELECT date, account_id, security_id, asset_class, value_usd
FROM daily_holdings_usd
UNION ALL
SELECT date, account_id, 'CASH' AS security_id, 'cash' AS asset_class, value_usd
FROM daily_cash_usd;


-- 9. Total value of each account per day in USD (holdings + cash).
CREATE VIEW daily_account_value_usd AS
SELECT
    date,
    account_id,
    SUM(value_usd) AS value_usd
FROM daily_values_usd
GROUP BY date, account_id;


-- 10. Deposits (+) and withdrawals (-): money the owner moved in or out.
--     These are not gains or losses, so returns must take them out.
CREATE VIEW external_flows AS
SELECT
    t.txn_id,
    t.date,
    t.account_id,
    t.currency,
    CASE WHEN t.type = 'DEPOSIT' THEN t.amount ELSE -t.amount END AS amount,
    fx.rate_to_usd,
    CASE WHEN t.type = 'DEPOSIT' THEN t.amount ELSE -t.amount END * fx.rate_to_usd AS amount_usd
FROM transactions AS t
JOIN fx_rates AS fx ON fx.currency = t.currency AND fx.date = t.date
WHERE t.type IN ('DEPOSIT', 'WITHDRAWAL');


-- 11. First and last day of data. Anything outside this range can't be answered.
CREATE VIEW data_coverage AS
SELECT
    MIN(date) AS first_date,
    MAX(date) AS last_date
FROM trading_days;


-- 12. Paper gain on each holding still held: market value minus what it cost (average cost).
--     cost_basis_history has a row after every trade; ASOF JOIN picks, for each day, the
--     latest row on or before that day, i.e. the cost basis in force on that day.
CREATE VIEW daily_unrealized_gain_usd AS
SELECT
    h.date,
    h.account_id,
    h.security_id,
    h.units,
    h.value_usd AS market_value_usd,
    c.cost_usd,
    h.value_usd - c.cost_usd AS unrealized_gain_usd
FROM daily_holdings_usd AS h
ASOF JOIN cost_basis_history AS c
    ON c.account_id = h.account_id
    AND c.security_id = h.security_id
    AND h.date >= c.date;


-- 13. Modified Dietz return of each account between two dates (a table macro:
--     a SELECT with parameters). Usage:
--         SELECT * FROM account_returns('2026-06-30', '2026-09-30');   -- Q3 2026
--     The period runs from the close of period_start to the close of period_end.
--     A date that is not a business day moves back to the business day before it.
--     R = (V_end - V_start - F) / (V_start + sum(w_i * F_i)),  w_i = (D - d_i) / D
CREATE MACRO account_returns(period_start, period_end) AS TABLE
WITH
period AS (
    SELECT
        (SELECT MAX(date) FROM trading_days WHERE date <= CAST(period_start AS DATE)) AS start_day,
        (SELECT MAX(date) FROM trading_days WHERE date <= CAST(period_end AS DATE)) AS end_day
),
flows AS (
    SELECT
        f.account_id,
        SUM(f.amount_usd) AS net_flow_usd,
        SUM(f.amount_usd * ((p.end_day - p.start_day) - (f.date - p.start_day))
            / (p.end_day - p.start_day)) AS weighted_flow_usd
    FROM external_flows AS f
    CROSS JOIN period AS p
    WHERE f.date > p.start_day AND f.date <= p.end_day
    GROUP BY f.account_id
)
SELECT
    a.account_id,
    p.start_day,
    p.end_day,
    s.value_usd AS start_value_usd,
    e.value_usd AS end_value_usd,
    COALESCE(fl.net_flow_usd, 0) AS net_flow_usd,
    COALESCE(fl.weighted_flow_usd, 0) AS weighted_flow_usd,
    (e.value_usd - s.value_usd - COALESCE(fl.net_flow_usd, 0))
        / (s.value_usd + COALESCE(fl.weighted_flow_usd, 0)) AS modified_dietz_return
FROM accounts AS a
CROSS JOIN period AS p
LEFT JOIN daily_account_value_usd AS s ON s.account_id = a.account_id AND s.date = p.start_day
LEFT JOIN daily_account_value_usd AS e ON e.account_id = a.account_id AND e.date = p.end_day
LEFT JOIN flows AS fl ON fl.account_id = a.account_id;


-- 14. The same return for the whole portfolio: add up the accounts, then apply the formula.
--     Usage:  SELECT * FROM portfolio_return('2026-06-30', '2026-09-30');
CREATE MACRO portfolio_return(period_start, period_end) AS TABLE
SELECT
    MIN(start_day) AS start_day,
    MIN(end_day) AS end_day,
    SUM(start_value_usd) AS start_value_usd,
    SUM(end_value_usd) AS end_value_usd,
    SUM(net_flow_usd) AS net_flow_usd,
    SUM(weighted_flow_usd) AS weighted_flow_usd,
    (SUM(end_value_usd) - SUM(start_value_usd) - SUM(net_flow_usd))
        / (SUM(start_value_usd) + SUM(weighted_flow_usd)) AS modified_dietz_return
FROM account_returns(period_start, period_end);
