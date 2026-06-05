"""Repository contracts for chat history storage backends."""

from typing import Protocol

from models.chat import ChatMessage


class ChatHistoryRepository(Protocol):
    """Abstract storage for per-session conversational history."""

    async def get_messages(self, session_id: str) -> list[ChatMessage]:
        """Return a copy of stored messages for the session, oldest first."""
        ...

    async def append_messages(self, session_id: str, messages: list[ChatMessage]) -> None:
        """Atomically append one or more messages after a successful model completion."""
        ...
