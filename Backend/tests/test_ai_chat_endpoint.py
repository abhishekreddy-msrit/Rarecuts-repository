"""Integration tests for the AI chat endpoint."""

from collections.abc import Generator
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from dependencies import get_chat_service
from exceptions.ai import AIServiceUnavailableError
from main import app
from services.atelier_chat_service import AtelierChatService

AI_UNAVAILABLE_PAYLOAD = {
    "detail": (
        "The Atelier is currently attending to other clients. "
        "Please try again in a moment."
    ),
    "code": "AI_UNAVAILABLE",
}


@pytest.fixture
def mock_chat_service() -> MagicMock:
    service = MagicMock(spec=AtelierChatService)
    service.handle_turn = AsyncMock(
        return_value="Consider a bespoke Indo-Western silhouette with structural draping."
    )
    return service


@pytest.fixture
def client(mock_chat_service: MagicMock) -> Generator[TestClient, None, None]:
    app.dependency_overrides[get_chat_service] = lambda: mock_chat_service
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_ai_chat_returns_assistant_response(client: TestClient, mock_chat_service: MagicMock) -> None:
    payload = {
        "session_id": "session-abc-123",
        "message": "What should I wear to a gala?",
    }

    response = client.post("/api/v1/ai/chat", json=payload)

    assert response.status_code == 200
    assert response.json() == {
        "response": "Consider a bespoke Indo-Western silhouette with structural draping.",
        "status": "success",
    }
    mock_chat_service.handle_turn.assert_awaited_once_with(
        payload["session_id"],
        payload["message"],
    )


def test_ai_chat_returns_503_when_service_unavailable(
    client: TestClient,
    mock_chat_service: MagicMock,
) -> None:
    mock_chat_service.handle_turn = AsyncMock(side_effect=AIServiceUnavailableError())
    payload = {
        "session_id": "session-unavailable",
        "message": "What should I wear to a gala?",
    }

    response = client.post("/api/v1/ai/chat", json=payload)

    assert response.status_code == 503
    assert response.json() == AI_UNAVAILABLE_PAYLOAD
