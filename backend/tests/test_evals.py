"""Tests for the eval harness: grading rules and the report, with a fake agent (no Claude calls)."""

from app.agent import agent
from app.agent.agent import AgentResult
from evals import run_evals
from evals.expected import build_questions
from evals.grading import grade
from evals.report import write_reports


def answered(rows, answer="", columns=None) -> AgentResult:
    return AgentResult(question="q", status="answered", answer=answer, rows=rows, columns=columns or [])


def test_usd_passes_when_the_rows_hold_the_value():
    question = {"kind": "usd", "expected": 1011411.53}
    assert grade(question, answered([["2026-09-30", 1011411.53]])).passed
    assert not grade(question, answered([[101141153.0]])).passed  # e.g. the GB1 pence bug


def test_percent_accepts_fraction_or_percentage():
    question = {"kind": "percent", "expected": 0.755891}
    assert grade(question, answered([[75.59]])).passed
    assert grade(question, answered([[0.7559]])).passed
    assert not grade(question, answered([[75.0]])).passed


def test_label_must_be_the_top_answer():
    question = {"kind": "label", "expected": "ACC-3", "aliases": []}
    assert grade(question, answered([["ACC-3", 1.76], ["ACC-1", -3.2]], answer="ACC-3 did best")).passed
    assert not grade(question, answered([["ACC-4", -8.17], ["ACC-3", 1.76]], answer="ACC-4 did best")).passed


def test_table_needs_every_account():
    question = {"kind": "table", "expected": {"ACC-1": 363.23, "ACC-2": 371.25}}
    assert grade(question, answered([["ACC-1", 363.23], ["ACC-2", 371.25]])).passed
    assert not grade(question, answered([["ACC-1", 363.23]])).passed


def test_refusal_must_say_cannot_answer():
    question = {"kind": "refusal", "expected": None}
    assert grade(question, AgentResult(question="q", status="cannot_answer", answer="No 2025 data.")).passed
    assert not grade(question, answered([[1.0]])).passed


def fake_perfect_agent(question_text, model, prompt_version):
    """Answers every eval question correctly by looking up the answer key."""
    q = next(q for q in build_questions() if q["question"] == question_text)
    if q["kind"] == "refusal":
        return AgentResult(question=question_text, status="cannot_answer", answer="No data.", latency_ms=10)
    if q["kind"] == "table":
        rows = [[account, value] for account, value in q["expected"].items()]
    else:
        rows = [[q["expected"], q.get("value_usd")]]
    return AgentResult(question=question_text, status="answered", answer=str(q["expected"]),
                       rows=rows, latency_ms=10, cost_usd=0.01)


def test_full_run_with_a_perfect_agent_scores_100_percent(monkeypatch, tmp_path):
    monkeypatch.setattr(agent, "ask", fake_perfect_agent)
    questions = build_questions()
    run = run_evals.run_config("v2", "fake-model", questions)

    assert run.passed() == len(questions) == 25
    report = write_reports([run], tmp_path)
    text = report.read_text(encoding="utf-8")
    assert "| v2 | fake-model | v2 | 25/25 | 100% |" in text
    assert (tmp_path / "results.json").exists()


def test_label_with_value_fails_when_the_value_is_wrong():
    question = {"kind": "label", "expected": "Marlow Engineering plc", "aliases": [], "value_usd": 106796.42}
    right = answered([["ACC-4", "Marlow Engineering plc", 106796.42]])
    pence_bug = answered([["ACC-4", "Marlow Engineering plc", 10679641.56]])
    assert grade(question, right).passed
    assert not grade(question, pence_bug).passed
