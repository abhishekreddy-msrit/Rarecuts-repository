"""Conversational AI styling assistant endpoints (Groq-backed)."""

from fastapi import APIRouter
from pydantic import BaseModel, Field

from dependencies import ChatServiceDep

router = APIRouter()


class ChatRequest(BaseModel):
    """Inbound payload for a single assistant turn."""

    session_id: str = Field(..., min_length=1, max_length=128, description="Client session identifier")
    message: str = Field(..., min_length=1, max_length=8000, description="User message to the stylist")


class ChatResponse(BaseModel):
    """Streaming-ready JSON block — replace `response` with token chunks in a later step."""

    response: str
    status: str = "success"


@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest, chat_service: ChatServiceDep) -> ChatResponse:
    """Accept a styling conversation turn and return the assistant reply."""
    response_text = await chat_service.handle_turn(payload.session_id, payload.message)
    return ChatResponse(response=response_text, status="success")
