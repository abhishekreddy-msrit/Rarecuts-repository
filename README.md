Rarecuts Repository

Project Overview

Rarecuts is a premium couture e-commerce platform implemented as a decoupled, headless architecture for scalability and performance.

The Next.js App Router frontend owns UI, routing, and client state. Shopify Storefront API (GraphQL) handles products, cart, checkout, and payments. The FastAPI backend microservice in Backend/ serves pure JSON for the conversational AI styling assistant and custom business workflows (for example Shopify order automation), independent of Shopify checkout.

Authoritative product and architecture standards live in docs/PRD.md and .cursor/rules/.


Current Implementation Status

The Backend microservice has reached a stable development checkpoint for the AI styling assistant path.

Finalized components:

- Chat history repository (repositories/protocol.py, repositories/memory.py): Repository pattern with InMemoryChatHistoryRepository for single-worker development. Sliding window of 10 user-assistant pairs (20 messages), 1-hour session TTL, LRU eviction at 10,000 sessions. Designed for a future MongoDB swap without router changes.

- Groq inference client (clients/groq_client.py): AsyncGroq wrapper with stream_completion (AsyncGenerator) and complete_text. Tenacity 2-pass exponential backoff with jitter per model. Automatic fallback from llama-3.3-70b-versatile to llama-3.1-8b-instant on rate limit or timeout. Raises AIServiceUnavailableError after four failed network attempts.

- Orchestrator service (services/atelier_chat_service.py): AtelierChatService assembles system prompt, session history, and user input; calls Groq; atomically persists user and assistant messages only after a successful completion.

- System prompt management (services/prompt_loader.py, prompts/system_atelier.txt): Cached loader for the Atelier persona and guardrails defined in docs/AI_STYLE_GUIDE.md.

- Application wiring (dependencies.py, main.py, routers/ai_assistant.py): FastAPI dependency injection, live POST /api/v1/ai/chat endpoint, and global 503 handler for AI_UNAVAILABLE failures.

- Automated test coverage (Backend/tests/): 30 pytest cases across repository, Groq client, prompt loader, orchestrator, and router integration layers. Groq is mocked in CI; no live API calls during pytest.

Stubbed but present: Shopify order-tracking workflow (routers/shopify_logic.py). MongoDB (motor) is listed in requirements for future RAG and vector search.


Backend Module Layout

Backend/
  main.py                 FastAPI entrypoint and exception handlers
  config.py               Environment settings (.env and .env.sh)
  dependencies.py         Singleton wiring and get_chat_service()
  models/chat.py          ChatMessage and ChatRole domain types
  repositories/           ChatHistoryRepository protocol and in-memory provider
  clients/                GroqChatClient
  services/               SystemPromptLoader and AtelierChatService
  exceptions/             AIServiceUnavailableError
  prompts/                system_atelier.txt
  routers/                ai_assistant.py, shopify_logic.py
  tests/                  pytest suite


Getting Started (Backend)

Requirements: Python 3.11+, a Groq API key from console.groq.com

1. Enter the backend directory:
   cd Backend

2. Create and activate a virtual environment (choose one approach):

   python -m venv .venv
   .venv\Scripts\activate        (Windows)
   source .venv/bin/activate     (macOS/Linux)

   Or use an existing Conda environment:
   conda activate rarecuts

3. Install dependencies:
   pip install -r requirements.txt

4. Configure environment variables. Copy the example file and add your credentials:
   copy .env.example .env          (Windows)
   cp .env.example .env            (macOS/Linux)

   The application loads both .env and .env.sh. At minimum, set:
   GROQ_API_KEY=your_key_here

   Optional: ALLOWED_ORIGINS for CORS (default http://localhost:3000)

5. Start the development server:
   uvicorn main:app --reload

6. Verify the service:
   GET  http://127.0.0.1:8000/health
   POST http://127.0.0.1:8000/api/v1/ai/chat
   Interactive docs: http://127.0.0.1:8000/docs


Testing

All automated tests run from the Backend directory:

   cd Backend
   pytest

For verbose output:

   pytest -v

The suite validates repository sliding-window and TTL behavior, Groq retry and model fallback logic (mocked), prompt caching, orchestrator atomic write timing, router success and 503 error contracts, and foundational health endpoints. pytest-asyncio is required and listed in requirements.txt.
