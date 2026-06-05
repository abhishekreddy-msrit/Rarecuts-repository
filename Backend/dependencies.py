"""FastAPI dependency wiring for the AI styling assistant."""

from typing import Annotated

from fastapi import Depends

from clients.groq_client import GroqChatClient
from config import get_settings
from repositories.memory import InMemoryChatHistoryRepository
from services.atelier_chat_service import AtelierChatService
from services.prompt_loader import SystemPromptLoader

_chat_history_repository = InMemoryChatHistoryRepository()
_prompt_loader = SystemPromptLoader()
_groq_client = GroqChatClient(api_key=get_settings().groq_api_key)
_chat_service = AtelierChatService(
    repository=_chat_history_repository,
    groq_client=_groq_client,
    prompt_loader=_prompt_loader,
)


def get_chat_service() -> AtelierChatService:
    return _chat_service


ChatServiceDep = Annotated[AtelierChatService, Depends(get_chat_service)]
