"""Unit tests for the Groq chat client."""

from collections.abc import AsyncIterator, Callable
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from groq import APITimeoutError, RateLimitError
from tenacity import wait_fixed

from clients.groq_client import FALLBACK_MODEL, PRIMARY_MODEL, GroqChatClient
from exceptions.ai import AIServiceUnavailableError
from models.chat import ChatMessage, ChatRole


@pytest.fixture(autouse=True)
def zero_tenacity_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("clients.groq_client._RETRY_WAIT", wait_fixed(0))


def make_rate_limit_error(message: str = "rate limited") -> RateLimitError:
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    response = httpx.Response(429, request=request)
    return RateLimitError(message, response=response, body=None)


def make_timeout_error() -> APITimeoutError:
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    return APITimeoutError(request)


def make_chunk(content: str | None) -> MagicMock:
    chunk = MagicMock()
    if content is None:
        chunk.choices = []
        return chunk

    chunk.choices = [MagicMock(delta=MagicMock(content=content))]
    return chunk


async def stream_from_tokens(tokens: list[str | None]) -> AsyncIterator[MagicMock]:
    for token in tokens:
        yield make_chunk(token)


class GroqClientFactory:
    """Build a GroqChatClient backed by a scripted completions.create mock."""

    def __init__(self) -> None:
        self.models_used: list[str] = []
        self.call_count = 0
        self._handlers: list[Callable[[str, int], AsyncIterator[Any] | Exception]] = []

    def queue(self, handler: Callable[[str, int], AsyncIterator[Any] | Exception]) -> None:
        self._handlers.append(handler)

    def build(self) -> GroqChatClient:
        mock_client = MagicMock()
        mock_client.chat.completions.create = AsyncMock(side_effect=self._create)
        return GroqChatClient(api_key="test-key", client=mock_client)

    async def _create(self, **kwargs: Any) -> AsyncIterator[Any]:
        model = kwargs["model"]
        self.models_used.append(model)
        self.call_count += 1

        if not self._handlers:
            raise AssertionError("No mock handlers queued")

        handler = self._handlers.pop(0)
        result = handler(model, self.call_count)
        if isinstance(result, Exception):
            raise result
        return result


@pytest.mark.asyncio
async def test_complete_text_returns_joined_response() -> None:
    factory = GroqClientFactory()
    factory.queue(lambda _model, _call: stream_from_tokens(["Silk", " drape"]))
    client = factory.build()

    result = await client.complete_text(
        [ChatMessage(role=ChatRole.USER, content="Recommend a gala look.")]
    )

    assert result == "Silk drape"
    assert factory.models_used == [PRIMARY_MODEL]
    assert factory.call_count == 1


@pytest.mark.asyncio
async def test_complete_text_retries_primary_once_before_success() -> None:
    factory = GroqClientFactory()
    factory.queue(lambda _model, _call: make_rate_limit_error())
    factory.queue(lambda _model, _call: stream_from_tokens(["Recovered"]))
    client = factory.build()

    result = await client.complete_text(
        [ChatMessage(role=ChatRole.USER, content="Recommend a gala look.")]
    )

    assert result == "Recovered"
    assert factory.models_used == [PRIMARY_MODEL, PRIMARY_MODEL]
    assert factory.call_count == 2


@pytest.mark.asyncio
async def test_complete_text_falls_back_to_secondary_model() -> None:
    factory = GroqClientFactory()
    factory.queue(lambda _model, _call: make_rate_limit_error())
    factory.queue(lambda _model, _call: make_rate_limit_error())
    factory.queue(lambda _model, _call: stream_from_tokens(["Fallback"]))
    client = factory.build()

    result = await client.complete_text(
        [ChatMessage(role=ChatRole.USER, content="Recommend a gala look.")]
    )

    assert result == "Fallback"
    assert factory.models_used == [PRIMARY_MODEL, PRIMARY_MODEL, FALLBACK_MODEL]
    assert factory.call_count == 3


@pytest.mark.asyncio
async def test_complete_text_raises_after_four_failed_attempts() -> None:
    factory = GroqClientFactory()
    for _ in range(4):
        factory.queue(lambda _model, _call: make_rate_limit_error())
    client = factory.build()

    with pytest.raises(AIServiceUnavailableError):
        await client.complete_text(
            [ChatMessage(role=ChatRole.USER, content="Recommend a gala look.")]
        )

    assert factory.models_used == [
        PRIMARY_MODEL,
        PRIMARY_MODEL,
        FALLBACK_MODEL,
        FALLBACK_MODEL,
    ]
    assert factory.call_count == 4


@pytest.mark.asyncio
async def test_stream_completion_yields_tokens_for_single_model() -> None:
    factory = GroqClientFactory()
    factory.queue(lambda _model, _call: stream_from_tokens(["Bias", "-cut"]))
    client = factory.build()

    chunks = [
        chunk
        async for chunk in client.stream_completion(
            [ChatMessage(role=ChatRole.USER, content="Explain draping.")],
            model=PRIMARY_MODEL,
        )
    ]

    assert chunks == ["Bias", "-cut"]


@pytest.mark.asyncio
async def test_stream_completion_raises_after_two_failures() -> None:
    factory = GroqClientFactory()
    factory.queue(lambda _model, _call: make_timeout_error())
    factory.queue(lambda _model, _call: make_timeout_error())
    client = factory.build()

    with pytest.raises(AIServiceUnavailableError):
        _ = [
            chunk
            async for chunk in client.stream_completion(
                [ChatMessage(role=ChatRole.USER, content="Explain draping.")],
                model=PRIMARY_MODEL,
            )
        ]

    assert factory.call_count == 2


@pytest.mark.asyncio
async def test_complete_text_does_not_retry_non_retryable_errors() -> None:
    factory = GroqClientFactory()
    factory.queue(lambda _model, _call: ValueError("invalid request"))
    client = factory.build()

    with pytest.raises(AIServiceUnavailableError):
        await client.complete_text(
            [ChatMessage(role=ChatRole.USER, content="Recommend a gala look.")]
        )

    assert factory.call_count == 1
