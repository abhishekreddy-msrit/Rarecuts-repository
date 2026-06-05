"""Chat domain models — shared across repositories, clients, and services."""

from dataclasses import dataclass
from enum import Enum


class ChatRole(str, Enum):
    """Message author role in a Groq-compatible conversation."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


@dataclass(frozen=True, slots=True)
class ChatMessage:
    """Single turn fragment within a styling conversation."""

    role: ChatRole
    content: str
