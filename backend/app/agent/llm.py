"""Talks to Claude. The rest of the app only calls ask_structured() and never sees the SDK."""

from dataclasses import dataclass

import anthropic
from pydantic import BaseModel

from app.config import PRICES_PER_MILLION

# Models that support the API's server-side fallback on a refusal (Haiku 5.5 does not).
FALLBACK_MODELS = {"claude-opus-5-5", "claude-sonnet-5-5"}

# Created on first use, so importing this file works even before an API key is set.
_client: anthropic.Anthropic | None = None


class LlmError(RuntimeError):
    """Claude could not give a usable reply (refused, cut off, or the API failed)."""


@dataclass
class Usage:
    """Tokens used by one or more requests, added up."""

    input_tokens: int = 0
    output_tokens: int = 0
    cache_write_tokens: int = 0
    cache_read_tokens: int = 0

    def add(self, api_usage) -> None:
        self.input_tokens += api_usage.input_tokens
        self.output_tokens += api_usage.output_tokens
        self.cache_write_tokens += api_usage.cache_creation_input_tokens or 0
        self.cache_read_tokens += api_usage.cache_read_input_tokens or 0

    def cost_usd(self, model: str) -> float:
        input_price, output_price, write_price, read_price = PRICES_PER_MILLION.get(model, (0, 0, 0, 0))
        return (
            self.input_tokens * input_price
            + self.output_tokens * output_price
            + self.cache_write_tokens * write_price
            + self.cache_read_tokens * read_price
        ) / 1_000_000


def get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    return _client


def ask_structured(
    model: str,
    system: str,
    messages: list[dict],
    output_type: type[BaseModel],
    usage: Usage,
) -> BaseModel:
    """Send one request and return Claude's reply parsed into `output_type`.

    Token counts are added to `usage`. Raises LlmError if there is no usable reply.
    """
    # If a safety check wrongly declines, the API retries on a fallback model automatically.
    fallback = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"} if model in FALLBACK_MODELS else {}
    try:
        response = get_client().beta.messages.parse(
            model=model,
            max_tokens=16000,
            # The system prompt is the same on every request, so cache it (cheaper and faster).
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=messages,
            output_format=output_type,
            output_config={"effort": "medium"},
            **fallback,
        )
    except anthropic.AuthenticationError as error:
        raise LlmError("Claude API key is invalid. Check ANTHROPIC_API_KEY in backend/.env.") from error
    except TypeError as error:
        # The SDK raises TypeError when it finds no key at all; anything else is a real bug.
        if "authentication" not in str(error):
            raise
        raise LlmError("No Claude API key found. Set ANTHROPIC_API_KEY in backend/.env.") from error
    except anthropic.RateLimitError as error:
        raise LlmError("Claude API rate limit reached. Try again shortly.") from error
    except anthropic.APIStatusError as error:
        raise LlmError(f"Claude API error {error.status_code}: {error.message}") from error
    except anthropic.APIConnectionError as error:
        raise LlmError("Could not reach the Claude API. Check the internet connection.") from error

    usage.add(response.usage)

    if response.stop_reason == "refusal":
        raise LlmError("Claude declined to answer this question.")
    if response.stop_reason == "max_tokens":
        raise LlmError("Claude's reply was cut off before it finished.")
    if response.parsed_output is None:
        raise LlmError("Claude's reply did not match the expected format.")
    return response.parsed_output
