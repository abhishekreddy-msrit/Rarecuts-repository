# Product Requirements Document: Rarecuts Headless Architecture

## 1. System Overview
Rarecuts is a premium couture e-commerce platform. The architecture is decoupled to ensure scalability and high performance.
- **Frontend:** Next.js App Router (UI, routing, state management).
- **Core E-commerce:** Shopify Storefront API (GraphQL) handles products, cart, checkout, and payments.
- **Backend/AI Microservice:** FastAPI (Python) handles the conversational AI styling assistant and custom automated workflows.

## 2. The Backend Stack (Microservice)
- **Framework:** FastAPI (Python 3.11).
- **Database:** MongoDB (Reserved for future RAG/Vector Search implementation).
- **LLM/Inference:** Groq API for low-latency conversational AI.
- **Primary Function:** Serves endpoints consumed by the Next.js frontend for AI styling and custom business logic (e.g., automated gift card workflows), maintaining independence from Shopify's core checkout flow.

## 3. Data Contracts & Architecture
- **No Direct UI Rendering:** The FastAPI backend returns pure JSON. It does not handle HTML, CSS, or UI-specific state.
- **Frontend-Backend Integration:** The Next.js frontend communicates with the FastAPI backend via RESTful endpoints.
- **Shopify Synchronization:** Next.js uses `graphql-codegen` to enforce strict typing from the Shopify Storefront API.

## 4. Development & Context Constraints
- **Minimal Diff Rule:** All AI code generation must strictly follow the minimal diff/patch approach. Only modify the code necessary for the task.
- **Token Hygiene:** Complex features must be broken down into atomic tasks. Chats hitting high context limits (80-90%) must be cleared; start a new session and reference this PRD to maintain "smart zone" performance.
- **Test-Driven Development (TDD):** Implement automated tests for all endpoints using `pytest` before implementing core logic to ensure structural integrity and reduce hallucination.

## 5. Collaboration Standards
- **Single Source of Truth:** This PRD and the `.cursor/rules/` configurations are the final authority for architectural standards.
- **Codebase Indexing:** Ensure Codebase Indexing is enabled in Cursor to allow the AI to read the actual logic across files before writing new code.
- **Task Taging:** Reference specific files or folders (e.g., `@Backend`, `@docs/PRD.md`) in Cursor Composer to provide the AI with focused context.