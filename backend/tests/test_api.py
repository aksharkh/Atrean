"""Tests for the HTTP layer. The agent is replaced by a fake, so no Claude calls are made."""

import json

import pytest
from datetime import date

from fastapi.testclient import TestClient

from app.agent import agent
from app.agent.agent import AgentResult
from app.main import app

client = TestClient(app)


def test_health_reports_data_range():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert (body["status"], body["data_from"], body["data_to"]) == ("ok", "2026-01-02", "2026-11-30")
    assert body["model"] and body["prompt_version"] in ("v1", "v2")


def test_info_gives_the_same_answer_as_health():
    assert client.get("/info").json() == client.get("/health").json()


def test_examples_lists_the_six_brief_questions():
    assert len(client.get("/examples").json()["questions"]) == 6


def test_ask_returns_the_agent_result(monkeypatch):
    def fake_ask(question, model, prompt_version):
        return AgentResult(
            question=question,
            status="answered",
            answer="1,011,411.53 USD",
            explanation="Holdings plus cash.",
            sql="SELECT 1",
            columns=["day", "total_value_usd"],
            rows=[[date(2026, 9, 30), 1011411.53]],
            model="fake",
            prompt_version=prompt_version,
        )

    monkeypatch.setattr(agent, "ask", fake_ask)
    response = client.post("/ask", json={"question": "  Total value on 2026-09-30?  ", "prompt_version": "v1"})

    assert response.status_code == 200
    body = response.json()
    assert body["question"] == "Total value on 2026-09-30?"  # spaces trimmed
    assert body["prompt_version"] == "v1"
    assert body["rows"] == [["2026-09-30", 1011411.53]]  # dates become ISO strings in JSON


def test_ask_rejects_empty_question():
    assert client.post("/ask", json={"question": ""}).status_code == 422


def test_ask_rejects_unknown_prompt_version():
    assert client.post("/ask", json={"question": "hi", "prompt_version": "v9"}).status_code == 422


def test_react_dev_server_is_allowed_by_cors():
    response = client.options(
        "/ask",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_ask_stream_sends_steps_then_the_result(monkeypatch):
    def fake_ask(question, model, prompt_version, on_step):
        on_step("writing_sql", {"attempt": 1})
        on_step("running_sql", {"attempt": 1, "sql": "SELECT 1"})
        on_step("query_done", {"row_count": 1})
        on_step("writing_answer", {})
        return AgentResult(question=question, status="answered", answer="1", sql="SELECT 1",
                           columns=["x"], rows=[[1]], prompt_version=prompt_version)

    monkeypatch.setattr(agent, "ask", fake_ask)
    response = client.post("/ask/stream", json={"question": "Q?", "prompt_version": "v2"})

    assert response.status_code == 200
    events = [json.loads(line) for line in response.text.splitlines()]
    assert [e.get("step") for e in events[:-1]] == ["writing_sql", "running_sql", "query_done", "writing_answer"]
    assert events[1]["sql"] == "SELECT 1"
    assert events[-1]["type"] == "result"
    assert events[-1]["result"]["answer"] == "1"


def test_ask_stream_reports_a_crash_as_an_error_result(monkeypatch):
    def broken_ask(question, model, prompt_version, on_step):
        raise RuntimeError("boom")

    monkeypatch.setattr(agent, "ask", broken_ask)
    events = [json.loads(line) for line in client.post("/ask/stream", json={"question": "Q?"}).text.splitlines()]

    assert events == [events[-1]]
    assert events[-1]["result"]["status"] == "error"
    assert "boom" in events[-1]["result"]["answer"]


@pytest.mark.parametrize("power, model", [("light", "claude-haiku-5-5"), ("balanced", "claude-sonnet-5-5"),
                                          ("deep", "claude-opus-5-5")])
def test_power_level_picks_the_model(monkeypatch, power, model):
    def fake_ask(question, model, prompt_version):
        return AgentResult(question=question, status="answered", answer="ok", model=model)

    monkeypatch.setattr(agent, "ask", fake_ask)
    response = client.post("/ask", json={"question": "Q?", "power": power})
    assert response.json()["model"] == model


def test_unknown_power_level_is_rejected():
    assert client.post("/ask", json={"question": "Q?", "power": "turbo"}).status_code == 422


def test_cors_blocks_unknown_sites():
    response = client.options(
        "/ask",
        headers={"Origin": "https://evil.example.com", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in response.headers


def test_frontend_origins_setting_adds_to_localhost(monkeypatch):
    import importlib

    from app import config

    monkeypatch.setenv("FRONTEND_ORIGINS", "https://my-app.example.com/, https://other.example.com")
    reloaded = importlib.reload(config)
    try:
        assert reloaded.FRONTEND_ORIGINS == [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "https://my-app.example.com",
            "https://other.example.com",
        ]
    finally:
        monkeypatch.delenv("FRONTEND_ORIGINS")
        importlib.reload(config)
