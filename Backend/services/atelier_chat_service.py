"""Orchestrates prompt assembly, Groq inference, and atomic history commits."""

from clients.groq_client import GroqChatClient
from models.chat import ChatMessage, ChatRole
from repositories.protocol import ChatHistoryRepository
from services.prompt_loader import SystemPromptLoader


class AtelierChatService:
    """Coordinates styling conversations across prompt, inference, and storage layers."""

    def __init__(
        self,
        repository: ChatHistoryRepository,
        groq_client: GroqChatClient,
        prompt_loader: SystemPromptLoader,
    ) -> None:
        self._repository = repository
        self._groq_client = groq_client
        self._prompt_loader = prompt_loader

    async def handle_turn(self, session_id: str, user_message: str) -> str:
        history = await self._repository.get_messages(session_id)
        request_messages = self._build_request_messages(history, user_message)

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
    ) -> list[ChatMessage]:
        system_prompt = self._prompt_loader.load()
        return [
            ChatMessage(role=ChatRole.SYSTEM, content=system_prompt),
            *history,
            ChatMessage(role=ChatRole.USER, content=user_message),
        ]
