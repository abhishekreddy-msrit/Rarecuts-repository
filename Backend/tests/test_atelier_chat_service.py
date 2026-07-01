"""Unit tests for the Atelier chat orchestrator."""

from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from exceptions.ai import AIServiceUnavailableError
from models.chat import ChatMessage, ChatRole
from repositories.memory import InMemoryChatHistoryRepository
from repositories.product_catalog import MockProductCatalogRepository
from services.atelier_chat_service import AtelierChatService
from services.prompt_loader import SystemPromptLoader


@pytest.fixture
def prompt_loader(tmp_path: Path) -> SystemPromptLoader:
    prompt_path = tmp_path / "system_atelier.txt"
    prompt_path.write_text("System styling instructions.", encoding="utf-8")
    return SystemPromptLoader(path=prompt_path)


@pytest.fixture
def repository() -> InMemoryChatHistoryRepository:
    return InMemoryChatHistoryRepository()


@pytest.fixture
def groq_client() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def product_catalog() -> MockProductCatalogRepository:
    return MockProductCatalogRepository()


@pytest.fixture
def service(
    repository: InMemoryChatHistoryRepository,
    groq_client: AsyncMock,
    prompt_loader: SystemPromptLoader,
    product_catalog: MockProductCatalogRepository,
) -> AtelierChatService:
    return AtelierChatService(
        repository=repository,
        groq_client=groq_client,
        prompt_loader=prompt_loader,
        product_catalog=product_catalog,
    )


@pytest.mark.asyncio
async def test_handle_turn_appends_user_and_assistant_after_success(
    service: AtelierChatService,
    repository: InMemoryChatHistoryRepository,
    groq_client: AsyncMock,
) -> None:
    groq_client.complete_text = AsyncMock(return_value="Consider structural draping.")
    session_id = "session-success"

    result = await service.handle_turn(session_id, "What should I wear to a gala?")

    assert result == "Consider structural draping."
    stored = await repository.get_messages(session_id)
    assert stored == [
        ChatMessage(role=ChatRole.USER, content="What should I wear to a gala?"),
        ChatMessage(role=ChatRole.ASSISTANT, content="Consider structural draping."),
    ]


@pytest.mark.asyncio
async def test_handle_turn_does_not_persist_turn_when_groq_fails(
    service: AtelierChatService,
    repository: InMemoryChatHistoryRepository,
    groq_client: AsyncMock,
) -> None:
    groq_client.complete_text = AsyncMock(side_effect=AIServiceUnavailableError())
    session_id = "session-failure"

    with pytest.raises(AIServiceUnavailableError):
        await service.handle_turn(session_id, "What should I wear to a gala?")

    assert await repository.get_messages(session_id) == []


@pytest.mark.asyncio
async def test_handle_turn_includes_system_prompt_and_history_in_request(
    service: AtelierChatService,
    repository: InMemoryChatHistoryRepository,
    groq_client: AsyncMock,
    prompt_loader: SystemPromptLoader,
) -> None:
    session_id = "session-history"
    await repository.append_messages(
        session_id,
        [
            ChatMessage(role=ChatRole.USER, content="Previous question."),
            ChatMessage(role=ChatRole.ASSISTANT, content="Previous answer."),
        ],
    )
    groq_client.complete_text = AsyncMock(return_value="Follow-up answer.")

    await service.handle_turn(session_id, "Follow-up question.")

    groq_client.complete_text.assert_awaited_once()
    request_messages = groq_client.complete_text.await_args.args[0]
    assert request_messages[0] == ChatMessage(
        role=ChatRole.SYSTEM,
        content=prompt_loader.load(),
    )
    assert request_messages[1].role == ChatRole.SYSTEM
    assert request_messages[1].content.startswith("Current Store Inventory Context:")
    assert request_messages[2:] == [
        ChatMessage(role=ChatRole.USER, content="Previous question."),
        ChatMessage(role=ChatRole.ASSISTANT, content="Previous answer."),
        ChatMessage(role=ChatRole.USER, content="Follow-up question."),
    ]


@pytest.mark.asyncio
async def test_handle_turn_does_not_store_system_prompt_in_repository(
    service: AtelierChatService,
    repository: InMemoryChatHistoryRepository,
    groq_client: AsyncMock,
) -> None:
    groq_client.complete_text = AsyncMock(return_value="Tailored response.")
    session_id = "session-system"

    await service.handle_turn(session_id, "Need a bespoke silhouette.")

    stored = await repository.get_messages(session_id)
    assert all(message.role != ChatRole.SYSTEM for message in stored)
