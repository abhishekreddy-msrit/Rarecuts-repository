"""Bounded in-memory chat history provider for single-worker deployments."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable
from dataclasses import dataclass, field

from models.chat import ChatMessage


@dataclass
class _SessionStore:
    messages: list[ChatMessage] = field(default_factory=list)
    last_access: float = 0.0


class InMemoryChatHistoryRepository:
    """
    Process-local chat history with sliding-window, TTL, and LRU session caps.

    Intended for development and single-worker Uvicorn only. Multi-worker
    production requires a shared backend such as MongoDB.
    """

    def __init__(
        self,
        *,
        max_turns: int = 10,
        max_sessions: int = 10_000,
        session_ttl_seconds: int = 3600,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.max_turns = max_turns
        self.max_sessions = max_sessions
        self.session_ttl_seconds = session_ttl_seconds
        self._max_messages = max_turns * 2
        self._clock = clock
        self._sessions: dict[str, _SessionStore] = {}
        self._lock = asyncio.Lock()

    @property
    def session_count(self) -> int:
        return len(self._sessions)

    async def get_messages(self, session_id: str) -> list[ChatMessage]:
        async with self._lock:
            self._purge_expired_sessions()

            store = self._sessions.get(session_id)
            if store is None or self._is_expired(store):
                self._sessions.pop(session_id, None)
                return []

            store.last_access = self._clock()
            return list(store.messages)

    async def append_messages(self, session_id: str, messages: list[ChatMessage]) -> None:
        if not messages:
            return

        async with self._lock:
            self._purge_expired_sessions()

            store = self._sessions.get(session_id)
            if store is None or self._is_expired(store):
                self._sessions.pop(session_id, None)
                self._ensure_session_capacity()
                store = _SessionStore(last_access=self._clock())
                self._sessions[session_id] = store
            else:
                store.last_access = self._clock()

            store.messages.extend(messages)
            if len(store.messages) > self._max_messages:
                store.messages = store.messages[-self._max_messages :]

    def _is_expired(self, store: _SessionStore) -> bool:
        return (self._clock() - store.last_access) > self.session_ttl_seconds

    def _purge_expired_sessions(self) -> None:
        expired_ids = [
            session_id
            for session_id, store in self._sessions.items()
            if self._is_expired(store)
        ]
        for session_id in expired_ids:
            del self._sessions[session_id]

    def _ensure_session_capacity(self) -> None:
        if len(self._sessions) < self.max_sessions:
            return

        oldest_session_id = min(
            self._sessions,
            key=lambda session_id: self._sessions[session_id].last_access,
        )
        del self._sessions[oldest_session_id]
