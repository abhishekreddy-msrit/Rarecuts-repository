---
description: Backend constraints for FastAPI and AI Logic
globs: Backend/**/*.py, backend/**/*.py
---
# Backend System Rules (FastAPI + Groq + MongoDB)

1. **Architecture:** Use FastAPI with asynchronous routing (`async def`). 
2. **Data Validation:** Strictly enforce Pydantic models for all request and response payloads.
3. **AI Integration:** Use the official Groq Python SDK. All LLM calls must have a defined timeout and error handling fallback.
4. **Token Preservation:** Output minimal code diffs. Do not rewrite entire files unless explicitly instructed.
5. **Testing:** Write automated tests for all endpoints using `pytest` before implementing the core logic (Test-Driven Development).