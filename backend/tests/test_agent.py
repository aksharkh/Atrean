"""Tests for the agent flow, with a fake Claude so no API key or network is needed."""

import duckdb
import pytest

from app.agent import agent
from app.agent.prompts import SqlPlan, WrittenAnswer
from app.agent.sql_guard import UnsafeSqlError, check_sql
from app.db.connection import run_query


class FakeClaude:
    """Stands in for llm.ask_structured: hands back prepared replies in order."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = []

    def __call__(self, model, system, messages, output_type, usage):
        self.requests.append(messages[0]["content"])
        return self.replies.pop(0)


def use_fake(monkeypatch, replies) -> FakeClaude:
    fake = FakeClaude(replies)
    monkeypatch.setattr(agent, "ask_structured", fake)
    return fake


# ---------- sql_guard ----------


def test_guard_allows_select_and_with():
    assert check_sql("SELECT 1;") == "SELECT 1"
    assert check_sql("WITH x AS (SELECT 1 AS a) SELECT a FROM x") .startswith("WITH")


def test_guard_ignores_keywords_inside_quotes():
    check_sql("SELECT * FROM transactions WHERE type = 'DELETE ME'")


@pytest.mark.parametrize("sql", [
    "DROP TABLE accounts",
    "SELECT 1; DROP TABLE accounts",
    "SELECT * FROM accounts WHERE 1=1 UNION SELECT * FROM (DELETE FROM accounts)",
    "",
])
def test_guard_blocks_anything_else(sql):
    with pytest.raises(UnsafeSqlError):
        check_sql(sql)


def test_database_cannot_read_files():
    with pytest.raises(duckdb.Error):
        run_query("SELECT * FROM read_csv('../data/accounts.csv')")


# ---------- agent flow ----------


def test_answered_question(monkeypatch):
    use_fake(monkeypatch, [
        SqlPlan(can_answer=True, reason="", sql="SELECT ROUND(SUM(value_usd), 2) AS total_value_usd "
                                                 "FROM daily_values_usd WHERE date = '2026-09-30'"),
        WrittenAnswer(answer="1,011,411.53 USD", explanation="Sum of holdings and cash on 2026-09-30."),
    ])
    result = agent.ask("What was the total value on 2026-09-30?")
    assert result.status == "answered"
    assert result.columns == ["total_value_usd"]
    assert result.rows == [[1011411.53]]  # the number comes from DuckDB, not from Claude
    assert result.sql_attempts == 1


def test_claude_says_it_cannot_answer(monkeypatch):
    use_fake(monkeypatch, [SqlPlan(can_answer=False, reason="No data for 2025.", sql="")])
    result = agent.ask("What was the bond fund's dividend yield in 2025?")
    assert result.status == "cannot_answer"
    assert result.answer == "No data for 2025."


def test_bad_sql_gets_one_retry_with_the_error(monkeypatch):
    fake = use_fake(monkeypatch, [
        SqlPlan(can_answer=True, reason="", sql="SELECT no_such_column FROM accounts"),
        SqlPlan(can_answer=True, reason="", sql="SELECT COUNT(*) AS accounts FROM accounts"),
        WrittenAnswer(answer="4", explanation="Counted the accounts table."),
    ])
    result = agent.ask("How many accounts are there?")
    assert result.status == "answered"
    assert result.sql_attempts == 2
    assert "no_such_column" in fake.requests[1]  # the retry told Claude what went wrong


def test_unsafe_sql_is_never_run(monkeypatch):
    use_fake(monkeypatch, [
        SqlPlan(can_answer=True, reason="", sql="DROP TABLE accounts"),
        SqlPlan(can_answer=True, reason="", sql="DROP TABLE accounts"),
    ])
    result = agent.ask("Delete everything")
    assert result.status == "error"
    assert run_query("SELECT COUNT(*) FROM accounts")[1][0][0] == 4


def test_empty_result_means_cannot_answer(monkeypatch):
    use_fake(monkeypatch, [
        SqlPlan(can_answer=True, reason="", sql="SELECT modified_dietz_return FROM portfolio_return('2025-12-31', '2026-03-31')"),
    ])
    result = agent.ask("What was the return in Q1 2026?")
    assert result.status == "cannot_answer"


def test_agent_reports_each_step(monkeypatch):
    steps = []
    use_fake(monkeypatch, [
        SqlPlan(can_answer=True, reason="", sql="SELECT 42 AS answer"),
        WrittenAnswer(answer="42", explanation="From the query."),
    ])
    agent.ask("What is the answer?", on_step=lambda step, details: steps.append(step))
    assert steps == ["writing_sql", "running_sql", "query_done", "writing_answer"]
