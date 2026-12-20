"""The agent: question -> SQL -> run it -> answer in words.

Claude never does arithmetic here. It writes SQL (DuckDB does the maths), then it puts the
result rows into words.
"""

import json
import sys
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field

import duckdb

from app.agent import prompts
from app.agent.llm import LlmError, Usage, ask_structured
from app.agent.sql_guard import UnsafeSqlError, check_sql
from app.config import CLAUDE_MODEL, MAX_ROWS, PROMPT_VERSION
from app.db.connection import run_query

# How many times Claude may write SQL for one question: the first try plus one fix after an error.
MAX_SQL_ATTEMPTS = 2

# Called at each step so the web app can show progress: on_step("running_sql", {"sql": ...}).
# Steps: writing_sql, running_sql, sql_failed, query_done, writing_answer.
StepCallback = Callable[[str, dict], None]


def _no_progress(step: str, details: dict) -> None:
    """Default callback: the evals and the plain /ask route don't need progress."""


@dataclass
class AgentResult:
    """Everything the web app and the evals need to know about one question."""

    question: str
    status: str  # "answered", "cannot_answer" or "error"
    answer: str
    explanation: str = ""
    sql: str = ""
    columns: list[str] = field(default_factory=list)
    rows: list[list] = field(default_factory=list)
    sql_attempts: int = 0
    model: str = ""
    prompt_version: str = ""
    latency_ms: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0


def ask(
    question: str,
    model: str = CLAUDE_MODEL,
    prompt_version: str = PROMPT_VERSION,
    on_step: StepCallback = _no_progress,
) -> AgentResult:
    """Answer one question. Never raises for a bad question or an API problem: returns status "error"."""
    started = time.perf_counter()
    usage = Usage()

    result = _answer(question, model, prompt_version, usage, on_step)

    result.model = model
    result.prompt_version = prompt_version
    result.latency_ms = round((time.perf_counter() - started) * 1000)
    result.input_tokens = usage.input_tokens + usage.cache_write_tokens + usage.cache_read_tokens
    result.output_tokens = usage.output_tokens
    result.cost_usd = round(usage.cost_usd(model), 6)
    return result


def _answer(question: str, model: str, prompt_version: str, usage: Usage, on_step: StepCallback) -> AgentResult:
    system = prompts.sql_system_prompt(prompt_version)
    request = question
    sql = ""

    try:
        # Step 1 and 2: Claude writes SQL, we check it and run it. On an error, Claude gets one retry.
        for attempt in range(1, MAX_SQL_ATTEMPTS + 1):
            on_step("writing_sql", {"attempt": attempt})
            plan = ask_structured(model, system, [{"role": "user", "content": request}], prompts.SqlPlan, usage)

            if not plan.can_answer:
                return AgentResult(
                    question=question,
                    status="cannot_answer",
                    answer=plan.reason or "The data can't answer this question.",
                    sql_attempts=attempt,
                )

            sql = plan.sql
            try:
                sql = check_sql(sql)
                on_step("running_sql", {"attempt": attempt, "sql": sql})
                columns, rows = run_query(sql)
                break
            except (UnsafeSqlError, duckdb.Error) as error:
                on_step("sql_failed", {"attempt": attempt, "error": str(error)})
                if attempt == MAX_SQL_ATTEMPTS:
                    return AgentResult(
                        question=question,
                        status="error",
                        answer=f"The query failed: {error}",
                        sql=sql,
                        sql_attempts=attempt,
                    )
                request = _retry_request(question, sql, error)

        rows = [list(row) for row in rows[:MAX_ROWS]]
        on_step("query_done", {"row_count": len(rows)})

        # A query that ran but found nothing can't answer the question. No need to ask Claude.
        if not rows or all(value is None for value in rows[0]):
            return AgentResult(
                question=question,
                status="cannot_answer",
                answer="The data has no values for this question (for example, the dates are outside 2026-01-02 to 2026-11-30).",
                sql=sql,
                columns=columns,
                rows=rows,
                sql_attempts=attempt,
            )

        # Step 3: Claude puts the result rows into words.
        on_step("writing_answer", {})
        written = ask_structured(
            model,
            prompts.ANSWER_SYSTEM_PROMPT,
            [{"role": "user", "content": _answer_request(question, sql, columns, rows)}],
            prompts.WrittenAnswer,
            usage,
        )
        return AgentResult(
            question=question,
            status="answered",
            answer=written.answer,
            explanation=written.explanation,
            sql=sql,
            columns=columns,
            rows=rows,
            sql_attempts=attempt,
        )

    except LlmError as error:
        return AgentResult(question=question, status="error", answer=str(error), sql=sql)


def _retry_request(question: str, failed_sql: str, error: Exception) -> str:
    """The message for a second try: the question, the SQL that failed and why."""
    return (
        f"{question}\n\n"
        f"Your previous SQL failed.\nSQL:\n{failed_sql}\nError: {error}\n"
        "Write a corrected query."
    )


def _answer_request(question: str, sql: str, columns: list[str], rows: list[list]) -> str:
    """The message for step 3: the question, the SQL and its result as JSON."""
    result = [dict(zip(columns, row)) for row in rows]
    return (
        f"Question: {question}\n\n"
        f"SQL that was run:\n{sql}\n\n"
        f"Result rows:\n{json.dumps(result, default=str, indent=1)}"
    )


# Try it from the terminal:  python -m app.agent.agent "What was the total value on 2026-09-30?"
if __name__ == "__main__":
    answer = ask(" ".join(sys.argv[1:]) or "What was the total market value of all accounts in USD on 2026-09-30?")
    print(json.dumps(asdict(answer), default=str, indent=2))
