"""Groq API wrapper with retry, model fallback, and stream-ready completion."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator, Iterable
from typing import Any

from groq import APITimeoutError, AsyncGroq, RateLimitError
from tenacity import AsyncRetrying, retry_if_exception_type, stop_after_attempt, wait_random_exponential

from exceptions.ai import AIServiceUnavailableError
from models.chat import ChatMessage

PRIMARY_MODEL = "llama-3.3-70b-versatile"
FALLBACK_MODEL = "llama-3.1-8b-instant"

RETRYABLE_EXCEPTIONS = (RateLimitError, APITimeoutError, asyncio.TimeoutError)
_RETRY_STOP = stop_after_attempt(2)
_RETRY_WAIT = wait_random_exponential(multiplier=0.5, max=8)
_RETRY_PREDICATE = retry_if_exception_type(RETRYABLE_EXCEPTIONS)


class GroqChatClient:
    """Async Groq chat client with bounded retries and primary-to-fallback model routing."""

    def __init__(
        self,
        api_key: str,
        *,
        primary_model: str = PRIMARY_MODEL,
        fallback_model: str = FALLBACK_MODEL,
        timeout_seconds: float = 30.0,
        client: AsyncGroq | None = None,
    ) -> None:
        self._primary_model = primary_model
        self._fallback_model = fallback_model
        self._timeout_seconds = timeout_seconds
        self._client = client or AsyncGroq(api_key=api_key, timeout=timeout_seconds)

    async def stream_completion(
        self,
        messages: list[ChatMessage],
        *,
        model: str,
    ) -> AsyncGenerator[str, None]:
        """
        Stream completion tokens for a single model with two-attempt retry.

        Buffers each attempt internally so a failed stream can retry without
        emitting partial tokens to the caller.
        """
        try:
            async for attempt in AsyncRetrying(
                stop=_RETRY_STOP,
                wait=_RETRY_WAIT,
                retry=_RETRY_PREDICATE,
                reraise=True,
            ):
                with attempt:
                    tokens: list[str] = []
                    async for token in self._open_stream(messages, model):
                        tokens.append(token)
                    for token in tokens:
                        yield token
                    return
        except RETRYABLE_EXCEPTIONS as exc:
            raise AIServiceUnavailableError from exc

    async def complete_text(self, messages: list[ChatMessage]) -> str:
        """Return a full completion, falling back from primary to secondary model."""
        last_error: AIServiceUnavailableError | None = None

        for model in (self._primary_model, self._fallback_model):
            try:
                parts: list[str] = []
                async for chunk in self.stream_completion(messages, model=model):
                    parts.append(chunk)
                return "".join(parts)
            except AIServiceUnavailableError as exc:
                if not self._should_attempt_fallback(exc):
                    raise
                last_error = exc
                if model == self._fallback_model:
                    break

        raise AIServiceUnavailableError from last_error

    @staticmethod
    def _should_attempt_fallback(exc: AIServiceUnavailableError) -> bool:
        return isinstance(exc.__cause__, RETRYABLE_EXCEPTIONS)

    async def _open_stream(
        self,
        messages: list[ChatMessage],
        model: str,
    ) -> AsyncGenerator[str, None]:
        try:
            async with asyncio.timeout(self._timeout_seconds):
                stream = await self._client.chat.completions.create(
                    model=model,
                    messages=self._format_messages(messages),
                    stream=True,
                )
                async for chunk in stream:
                    token = self._extract_token(chunk)
                    if token:
                        yield token
        except RETRYABLE_EXCEPTIONS:
            raise
        except Exception as exc:
            raise AIServiceUnavailableError from exc

    @staticmethod
    def _format_messages(messages: Iterable[ChatMessage]) -> list[dict[str, str]]:
        return [{"role": message.role.value, "content": message.content} for message in messages]

    @staticmethod
    def _extract_token(chunk: Any) -> str | None:
        if not chunk.choices:
            return None
        delta = chunk.choices[0].delta
        content = getattr(delta, "content", None)
        return content or None
