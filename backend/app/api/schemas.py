"""The JSON shapes the API accepts and returns (like DTOs in Spring, or zod schemas in TS).

FastAPI checks every request against these and rejects bad ones with a 422 error,
and uses them to build the docs page at /docs.
"""

from typing import Any, Literal

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    """Body of POST /ask."""

    question: str = Field(min_length=1, max_length=500, examples=["How much was paid in fees in 2026, by account?"])
    prompt_version: Literal["v1", "v2"] | None = Field(
        default=None, description="Leave empty to use the server default (PROMPT_VERSION in .env)."
    )
    power: Literal["light", "balanced", "deep"] | None = Field(
        default=None, description="Thinking power: light, balanced or deep. Leave empty for the server default."
    )


class AskResponse(BaseModel):
    """Body returned by POST /ask: the answer plus everything needed to check it."""

    question: str
    status: Literal["answered", "cannot_answer", "error"]
    answer: str
    explanation: str
    sql: str
    columns: list[str]
    rows: list[list[Any]]
    sql_attempts: int
    model: str
    prompt_version: str
    latency_ms: int
    input_tokens: int
    output_tokens: int
    cost_usd: float


class HealthResponse(BaseModel):
    status: str
    data_from: str
    data_to: str
    model: str
    prompt_version: str
    default_power: str


class ExamplesResponse(BaseModel):
    questions: list[str]
