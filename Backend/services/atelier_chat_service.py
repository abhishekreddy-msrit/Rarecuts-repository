"""Orchestrates prompt assembly, Groq inference, and atomic history commits."""

import json

from clients.groq_client import GroqChatClient
from models.chat import ChatMessage, ChatRole
from repositories.product_catalog import ProductCatalogRepository
from repositories.protocol import ChatHistoryRepository
from services.prompt_loader import SystemPromptLoader


class AtelierChatService:
    """Coordinates styling conversations across prompt, inference, and storage layers."""

    def __init__(
        self,
        repository: ChatHistoryRepository,
        groq_client: GroqChatClient,
        prompt_loader: SystemPromptLoader,
        product_catalog: ProductCatalogRepository,
    ) -> None:
        self._repository = repository
        self._groq_client = groq_client
        self._prompt_loader = prompt_loader
        self._product_catalog = product_catalog

    async def handle_turn(self, session_id: str, user_message: str) -> str:
        history = await self._repository.get_messages(session_id)
        products = await self._product_catalog.get_available_products()
        request_messages = self._build_request_messages(history, user_message, products)

        assistant_text = await self._groq_client.complete_text(request_messages)

        await self._repository.append_messages(
            session_id,
            [
                ChatMessage(role=ChatRole.USER, content=user_message),
                ChatMessage(role=ChatRole.ASSISTANT, content=assistant_text),
            ],
        )
        return assistant_text

    def _build_request_messages(
        self,
        history: list[ChatMessage],
        user_message: str,
        products: list[dict],
    ) -> list[ChatMessage]:
        system_prompt = self._prompt_loader.load()
        inventory_context = (
            f"Current Store Inventory Context: {json.dumps(products, ensure_ascii=False)}"
        )
        return [
            ChatMessage(role=ChatRole.SYSTEM, content=system_prompt),
            ChatMessage(role=ChatRole.SYSTEM, content=inventory_context),
            *history,
            ChatMessage(role=ChatRole.USER, content=user_message),
        ]
