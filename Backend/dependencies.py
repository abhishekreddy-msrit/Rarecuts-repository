"""FastAPI dependency wiring for the AI styling assistant."""

from typing import Annotated

from fastapi import Depends
from motor.motor_asyncio import AsyncIOMotorClient

from clients.groq_client import GroqChatClient
from config import get_settings
from repositories.mongo import MongoChatHistoryRepository
from repositories.product_catalog import MockProductCatalogRepository
from services.atelier_chat_service import AtelierChatService
from services.prompt_loader import SystemPromptLoader

_settings = get_settings()
_mongo_client = AsyncIOMotorClient(_settings.mongo_uri)
_chat_history_repository = MongoChatHistoryRepository(
    _mongo_client,
    db_name=_settings.mongo_db_name,
)
_prompt_loader = SystemPromptLoader()
_product_catalog = MockProductCatalogRepository()
_groq_client = GroqChatClient(api_key=_settings.groq_api_key)
_chat_service = AtelierChatService(
    repository=_chat_history_repository,
    groq_client=_groq_client,
    prompt_loader=_prompt_loader,
    product_catalog=_product_catalog,
)


def get_chat_service() -> AtelierChatService:
    return _chat_service


async def close_mongo_client() -> None:
    """Release the motor client — call from application shutdown."""
    _mongo_client.close()


ChatServiceDep = Annotated[AtelierChatService, Depends(get_chat_service)]
