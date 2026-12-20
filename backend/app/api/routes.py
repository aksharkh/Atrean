"""The HTTP endpoints (the controller layer). They only translate HTTP <-> agent; no logic here."""

import json
import queue
import threading
from collections.abc import Iterator
from dataclasses import asdict

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.agent import agent
from app.agent.agent import AgentResult
from app.api.schemas import AskRequest, AskResponse, ExamplesResponse, HealthResponse
from app.config import CLAUDE_MODEL, DEFAULT_POWER, POWER_LEVELS, PROMPT_VERSION
from app.db.connection import run_query

router = APIRouter()

EXAMPLE_QUESTIONS = [
    "What was the total market value of all accounts in USD on 2026-09-30?",
    "Which account had the highest return in Q3 2026, excluding deposits and withdrawals?",
    "How much was paid in fees in 2026, by account?",
    "What is the realized gain on all sales in 2026?",
    "What share of the total portfolio was in equities on 2026-06-30?",
    "What was the bond fund's dividend yield in 2025?",
]


# Two paths, same answer: Render's health check uses /health, and the web app uses /info,
# because browser ad blockers often block requests to paths named /health on other sites.
@router.get("/health", response_model=HealthResponse)
@router.get("/info", response_model=HealthResponse)
def health() -> HealthResponse:
    """Is the server up, which dates does the data cover, and which model and prompt answer?"""
    _, rows = run_query("SELECT CAST(first_date AS VARCHAR), CAST(last_date AS VARCHAR) FROM data_coverage")
    first_date, last_date = rows[0]
    return HealthResponse(
        status="ok",
        data_from=first_date,
        data_to=last_date,
        model=CLAUDE_MODEL,
        prompt_version=PROMPT_VERSION,
        default_power=DEFAULT_POWER,
    )


@router.get("/examples", response_model=ExamplesResponse)
def examples() -> ExamplesResponse:
    """Sample questions the web app can show as buttons."""
    return ExamplesResponse(questions=EXAMPLE_QUESTIONS)


@router.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    """Answer one question. Always 200: problems are reported in `status`, not as HTTP errors."""
    result = agent.ask(
        request.question.strip(),
        model=_model_for(request),
        prompt_version=request.prompt_version or PROMPT_VERSION,
    )
    return AskResponse(**asdict(result))


def _model_for(request: AskRequest) -> str:
    """The Claude model behind the chosen thinking power (the user never picks a model by name)."""
    return POWER_LEVELS[request.power or DEFAULT_POWER]


@router.post("/ask/stream")
def ask_stream(request: AskRequest) -> StreamingResponse:
    """Same as /ask, but streams progress as it happens, one JSON object per line (NDJSON):

        {"type": "step", "step": "writing_sql", "attempt": 1}
        {"type": "step", "step": "running_sql", "attempt": 1, "sql": "SELECT ..."}
        ...
        {"type": "result", "result": { same body as /ask }}

    The web app uses it to show what the agent is doing right now.
    """
    question = request.question.strip()
    prompt_version = request.prompt_version or PROMPT_VERSION
    stream = _stream_agent(question, _model_for(request), prompt_version)
    return StreamingResponse(stream, media_type="application/x-ndjson")


def _stream_agent(question: str, model: str, prompt_version: str) -> Iterator[str]:
    """Runs the agent in a background thread and yields its steps as they arrive.

    Like a BlockingQueue in Java: the agent thread puts events in, this generator takes them out.
    """
    events: queue.Queue = queue.Queue()

    def on_step(step: str, details: dict) -> None:
        events.put({"type": "step", "step": step, **details})

    def run() -> None:
        try:
            result = agent.ask(question, model=model, prompt_version=prompt_version, on_step=on_step)
        except Exception as error:  # never leave the browser waiting on a crashed thread
            result = AgentResult(question=question, status="error", answer=f"Unexpected error: {error}",
                                 model=model, prompt_version=prompt_version)
        response = AskResponse(**asdict(result))
        events.put({"type": "result", "result": response.model_dump(mode="json")})

    threading.Thread(target=run, daemon=True).start()
    while True:
        event = events.get()
        yield json.dumps(event) + "\n"
        if event["type"] == "result":
            return
