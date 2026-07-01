"""FastAPI application entrypoint — JSON-only microservice for Rarecuts."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import get_settings
from dependencies import close_mongo_client
from exceptions.ai import AIServiceUnavailableError
from routers import ai_assistant, shopify_logic

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    await close_mongo_client()


app = FastAPI(
    title="Rarecuts Backend",
    version="0.1.0",
    description=(
        "Async backend microservice for AI styling assistance and "
        "custom Shopify business workflows. Returns pure JSON only."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.exception_handler(AIServiceUnavailableError)
async def ai_service_unavailable_handler(
    _request: object,
    _exc: AIServiceUnavailableError,
) -> JSONResponse:
    return JSONResponse(
        status_code=503,
        content={
            "detail": (
                "The Atelier is currently attending to other clients. "
                "Please try again in a moment."
            ),
            "code": "AI_UNAVAILABLE",
        },
    )


app.include_router(ai_assistant.router, prefix="/api/v1/ai", tags=["AI Assistant"])
app.include_router(
    shopify_logic.router,
    prefix="/api/v1/shopify-logic",
    tags=["Shopify Logic"],
)


@app.get("/health", tags=["System"])
async def health_check() -> dict[str, str]:
    """Liveness probe — unauthenticated for load balancers and CI smoke tests."""
    return {"status": "ok"}