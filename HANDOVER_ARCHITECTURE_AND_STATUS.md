# Rare Ritual — Architecture and Handover Status

Document date: 15 December 2026  
Repository: https://github.com/abhishekreddy-msrit/Rarecuts-repository.git  
Brand in conversation: Rare Ritual (formerly Rarecuts)  
Name still used inside the code and docs: Rarecuts / Rarecuts Atelier Assistant  
Primary domain agreed with the client: `rareritualstudio.com`  
Earlier domain names discussed and not adopted: `rareritual.com`, `rarecuts.in`

This document is for the client and for the next development team. It describes what is actually in the repository today, what was only designed, and what the next team needs from the client before they can start Phase 1 of a production store.

---

## 1. Executive Summary and Current Status

### Honesty clause

This project is in an early foundation and prototyping phase. A production store has not been built.

What exists is:

- A written architecture for a headless couture store.
- A small Python backend prototype for a conversational styling assistant.
- Written coding rules for a Next.js frontend that was never created in this repository.

What does not exist in this repository:

- No Next.js application, pages, components, or visual prototype.
- No Tailwind, Framer Motion, or Zustand code.
- No Shopify Storefront GraphQL queries, no `graphql-codegen` setup, and no live Shopify catalog connection.
- No Razorpay checkout.
- No Mux video player or “Scroll and Shop” feed.
- No MongoDB Atlas vector search, and no catalog sync from Shopify into a vector database.
- No custom-size flow, WhatsApp handoff, gift-card issuance, returns flow, or policy accordion UI.
- No DNS, hosting, or production deployment configuration.
- No product photography in the repo. Sampling is still pending with the client.

The furthest working software is a local FastAPI microservice. It can answer a styling chat using the Groq API and, on the `backend` git branch, can store that chat in a local MongoDB database. It does not sell products, take payment, or render a website.

### Where the code lives

There are two relevant git branches. They are not the same.

| Branch | What it contains | Recommendation |
| --- | --- | --- |
| `backend` (also on GitHub as `origin/backend`) | Latest prototype: Groq chat, mock product list injected into the prompt, MongoDB chat history, FastAPI lifespan cleanup, tests | Start here |
| `main` | An earlier slice of the same backend. Chat history is in memory only. No Mongo repository file and no mock product catalog. Local `main` is two commits ahead of `origin/main`. GitHub `origin/main` is still the first commit only. | Do not treat this as the latest work |

The working folder checked out while this document was written was `main`. The inventory in section 2 therefore calls out branch differences so the next team does not miss files that exist only on `backend`.

### What a customer can do today

Nothing public. There is no deployed website and no Shopify storefront wired to this code. A developer on a laptop can start the Python API and send one chat message to `/api/v1/ai/chat` if they have a Groq key and, on the `backend` branch, a local MongoDB.

---

## 2. Current Codebase Inventory

### Repository layout

There is no `Frontend/` directory on either branch. Cursor rules refer to one, but it was never added.

```
Rarecuts-repository/
├── README.md
├── HANDOVER_ARCHITECTURE_AND_STATUS.md   (this document)
├── docs/
│   ├── PRD.md                            architecture notes, still named Rarecuts
│   └── AI_STYLE_GUIDE.md                 assistant persona and guardrails
├── .cursor/rules/
│   ├── frontend.md                       intended Next.js + Shopify rules
│   └── backend.md                        FastAPI + Groq + MongoDB rules
└── Backend/                              the only application code
```

### Backend folders and what they do

| Path | Present on | What it does today |
| --- | --- | --- |
| `Backend/main.py` | both | FastAPI app, CORS, health check, 503 handler for AI outages. On `backend` only, a lifespan hook closes the Mongo client on shutdown. |
| `Backend/config.py` | both | Loads `GROQ_API_KEY`, Shopify admin token, Mongo URI, and CORS origins from `.env` or `.env.sh`. On `backend`, Mongo defaults are `mongodb://127.0.0.1:27017` and database `rarecuts_atelier`. |
| `Backend/dependencies.py` | both | Wires the chat service. `main` uses in-memory history. `backend` uses MongoDB plus a mock product catalog. |
| `Backend/routers/ai_assistant.py` | both | `POST /api/v1/ai/chat`. Live Groq path, not a fake reply. |
| `Backend/routers/shopify_logic.py` | both | `GET /api/v1/shopify-logic/order-tracking/{order_id}`. Returns hard-coded “Shipped” milestones. Does not call Shopify. |
| `Backend/clients/groq_client.py` | both | Groq wrapper. Primary model `llama-3.3-70b-versatile`, fallback `llama-3.1-8b-instant`. Two attempts per model, then a typed failure. |
| `Backend/services/atelier_chat_service.py` | both | Builds the prompt, calls Groq, then saves the user and assistant messages together only if Groq succeeds. On `backend`, it also inserts a hidden inventory block from the mock catalog. |
| `Backend/services/prompt_loader.py` | both | Reads and caches `Backend/prompts/system_atelier.txt`. |
| `Backend/prompts/system_atelier.txt` | both | Persona text: Indo-Western styling only, deflection for off-topic questions, no invented product URLs. |
| `Backend/models/chat.py` | both | `ChatMessage` and roles `system`, `user`, `assistant`. |
| `Backend/repositories/protocol.py` | both | Interface for chat history: get messages, append messages. |
| `Backend/repositories/memory.py` | both | In-memory history. Keeps 10 user/assistant pairs, expires a session after 1 hour, caps the process at 10,000 sessions. Used by tests. Not the live store on the `backend` branch. |
| `Backend/repositories/mongo.py` | `backend` only | MongoDB history in collection `chat_messages`. Same 20-message window. Documents store `session_id`, `role`, `content`, and `timestamp`. |
| `Backend/repositories/product_catalog.py` | `backend` only | Interface plus a static mock of four garments. Not Shopify. |
| `Backend/exceptions/ai.py` | both | `AIServiceUnavailableError`. |
| `Backend/tests/` | both | pytest. Groq is mocked. On `backend`, `tests/conftest.py` also mocks Mongo so tests do not need a database. |
| `Backend/requirements.txt` | both | Pinned Python packages. See below. |
| `Backend/.env.example` | both | Template only. Safe to copy. |
| `Backend/.env.sh` | `backend` branch, committed | Local secrets file. A real Groq API key is stored in git history on this branch. See the security note below. |
| `Backend/pytest.ini` | both | pytest with asyncio auto mode. |
| `Backend/README.md` | `main` only | Short pointer. The longer onboarding README is on the `backend` branch at the repo root. |

### Mock catalog on the `backend` branch

These four items are hard-coded. They are not Shopify products and they have no images, handles, or inventory counts.

- Midnight Velvet Sherwani
- Onyx Silk Kurta Set
- Aurum Brocade Lehenga
- Kashmir Cashmere Bandhgala

Each entry has a name, a rupee price string, and a short description. The chat service adds them to the model prompt so the assistant can name them. It cannot add them to a cart.

### HTTP API that exists

Base URL when run locally: `http://127.0.0.1:8000`  
Interactive docs: `http://127.0.0.1:8000/docs`

| Method and path | Status | Behaviour |
| --- | --- | --- |
| `GET /health` | Working | Returns `{ "status": "ok" }`. |
| `POST /api/v1/ai/chat` | Working if Groq is configured | Body: `session_id`, `message`. Success: `{ "response": "...", "status": "success" }`. If Groq fails after retries: HTTP 503 with code `AI_UNAVAILABLE` and the sentence “The Atelier is currently attending to other clients. Please try again in a moment.” |
| `GET /api/v1/shopify-logic/order-tracking/{order_id}` | Stub | Always returns status “Shipped” and three completed milestones. |

There is no cart, checkout, customer, collection, search, or video endpoint.

### Python dependencies that matter

From `Backend/requirements.txt`:

| Package | Why it is here |
| --- | --- |
| `fastapi` 0.136.3, `uvicorn` 0.49.0, `starlette` | Web API |
| `pydantic` 2.13.4, `pydantic-settings` 2.14.1 | Request validation and environment loading |
| `groq` 0.37.1 | Groq chat API |
| `tenacity` 9.1.4 | Retry with backoff |
| `motor` 3.7.1, `pymongo` 4.17.0 | Async MongoDB. Used for real chat storage only on the `backend` branch. Listed on `main` as well, but `main` does not call it. |
| `httpx` 0.28.1 | Used by FastAPI’s test client |
| `pytest` 8.4.2, `pytest-asyncio` 0.26.0 | Tests |

There is no `package.json`. There are no Node, Shopify, Razorpay, or Mux libraries.

### Environment variables

Copy `Backend/.env.example` to `Backend/.env`. Do not commit the filled file.

| Variable | Used for | Notes |
| --- | --- | --- |
| `GROQ_API_KEY` | Live chat | Required for a real assistant reply. |
| `SHOPIFY_ADMIN_API_ACCESS_TOKEN` | Intended Admin API calls | Read into settings. No code uses it yet. |
| `MONGO_URI` | Chat history | `backend` branch defaults to `mongodb://127.0.0.1:27017`. This is a laptop database, not MongoDB Atlas. |
| `MONGO_DB_NAME` | Database name | `backend` branch only, default `rarecuts_atelier`. |
| `ALLOWED_ORIGINS` | CORS | Default `http://localhost:3000`, ready for a future Next.js app that does not exist yet. |

Missing environment variables that a production store will need later, and that this repo does not define:

- Shopify store domain and Storefront API public token
- Razorpay Key ID and Key Secret
- Mux token ID and token secret
- MongoDB Atlas connection string, once vector search is actually built
- WhatsApp business number for the custom-size handoff

### Configuration files that are not application config

`.cursor/rules/frontend.md` says the future UI must use the Next.js App Router, Tailwind, Shopify Storefront GraphQL only, and types generated by `graphql-codegen`.

`.cursor/rules/backend.md` says routes must be async, payloads must use Pydantic, Groq calls need a timeout and a fallback, and tests should be written before logic.

`docs/PRD.md` describes the same three-part system: Next.js, Shopify, FastAPI. It still says MongoDB is “reserved for future RAG.” That sentence is partly out of date: the `backend` branch already stores chat transcripts in MongoDB. It does not do vector search or catalog retrieval.

`docs/AI_STYLE_GUIDE.md` still names the old Groq models `llama3-70b-8192` and `llama3-8b-8192`. Those models were decommissioned by Groq. The running client uses `llama-3.3-70b-versatile` and `llama-3.1-8b-instant`. The next team should update the style guide so it matches the code.

### How to run the prototype

Use the `backend` branch.

```powershell
git clone https://github.com/abhishekreddy-msrit/Rarecuts-repository.git
cd Rarecuts-repository
git checkout backend
cd Backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Put a new Groq key in .env. Do not reuse a key that was committed earlier.
pytest -v
uvicorn main:app --reload
```

Start `uvicorn` from the `Backend` folder. Starting it from the repository root fails with `Could not import module "main"`.

MongoDB must already be running on `127.0.0.1:27017` for chat history on this branch. Tests do not need it.

### Security note for the incoming team

`Backend/.env.sh` is committed on the `backend` branch and contains a live Groq API key. `.gitignore` on that branch ignores `Backend/.env` but not `Backend/.env.sh`.

Before any further work:

1. Revoke that Groq key in the Groq console and create a new one.
2. Remove `Backend/.env.sh` from the branch and add it to `.gitignore`.
3. Assume the old key is compromised, because it is in git history.

This handover document does not repeat the key.

---

## 3. Architectural Blueprint (Headless Shopify + AI)

This section is the intended design. Only the FastAPI chat slice has been started. Everything else is a plan the next team still has to build.

### Intended shape

```
Shopper browser
    |
    |  pages, cart UI, video feed
    v
Next.js App Router
    |                         \
    | Storefront GraphQL       \  REST JSON
    v                           v
Shopify (commerce source of truth)     FastAPI microservice
    |                                     |
    | payments via Razorpay               | Groq chat
    | gift cards, orders, catalog         | MongoDB transcript store
    |                                     | later: Atlas vector index of the catalog
    |
    +---- Mux (planned) for HLS video on product storytelling
```

### Frontend, not started

The intended storefront is a headless Next.js App Router app:

- Tailwind CSS for layout.
- Framer Motion for motion.
- Zustand for client state such as cart UI, size selection, and video-overlay state.
- Visual direction: dark, bold, maximalist Indo-Western couture. References discussed with the client were Nuvrah, Imacurve, Rareu, and LabelJenn.
- Data from Shopify only through the Storefront GraphQL API, with TypeScript types generated by `graphql-codegen`, not hand-written product types.

No page, layout, font, colour token, or component exists in this repository. Any visual prototype, if one was made, is not in this git history.

### Shopify, chosen but not connected

Shopify is the commerce system of record:

- Products, collections, cart, checkout, customers, and orders stay in Shopify.
- The public site reads the catalog through the Storefront API.
- Private operations (gift cards, order admin, catalog sync into the AI index) go through the Admin API.
- The Python service must not replace checkout. `docs/PRD.md` is explicit that payments stay outside this microservice.

The only Shopify-shaped code today is an unused admin token setting and a fake order-tracking response.

### Payments, decided but not built

Checkout is 100% prepaid through Razorpay. Cash on delivery was removed by the client and must not be offered.

Razorpay was started on a non-GST individual or proprietor account while business registration is finished. The next team should confirm with the client whether that account is allowed to go live, or whether keys must move to a registered business account before launch. No Razorpay keys are in this repository.

### AI and media pipeline, partly started

Planned pipeline:

1. Shopify catalog is the source.
2. A job copies product text (and later imagery metadata) into MongoDB Atlas Vector Search.
3. The stylist answers with Groq, using retrieved products so it does not invent items or URLs.
4. Mux serves adaptive HLS video for a floating, picture-in-picture, Staze-style vertical “Scroll and Shop” feed.

What was actually built:

- Groq chat with a written persona, retries, and a smaller fallback model.
- A prompt rule: do not invent links; refer to products by name.
- On `backend` only, four fake products are pasted into the prompt. That is a stand-in for retrieval, not retrieval.
- On `backend` only, chat turns are stored in local MongoDB. That store is a transcript log. It is not a vector index and it is not Atlas.
- The Groq client can stream tokens internally, then the HTTP API still returns one JSON body. The browser does not receive a live token stream.
- Mux is not integrated.

### How a chat turn works today on the `backend` branch

1. The caller sends `session_id` and `message` to `POST /api/v1/ai/chat`.
2. The service loads prior messages for that session from MongoDB.
3. It loads the four mock products.
4. It sends Groq: the atelier system prompt, a hidden inventory block, the history, and the new user message.
5. Groq tries the 70B-class model twice. On rate limit or timeout it tries the 8B-class model twice. Any other hard failure stops immediately.
6. If a reply comes back, the user line and the assistant line are saved together. If Groq fails, nothing is saved, and the API returns 503.
7. History keeps the latest 10 pairs (20 messages).

On `main`, step 2 uses process memory instead of MongoDB, and step 3 does not exist.

---

## 4. Agreed Business Rules and Technical Solutions

These decisions were made with the client. They are not implemented in the repository. The next team should treat them as requirements, not as finished features.

### Payments: prepaid only

- Razorpay only.
- Cash on delivery is out of scope. Do not add a COD payment method in Shopify or in the UI.
- Account setup began on a non-GST individual or proprietor Razorpay profile while registration is completed. Launch should wait until the client confirms which legal entity will receive payouts.

### Returns: store credit only, via Shopify gift cards

The client’s return policy is store credit only, not cash refunds to the original payment method, except where law requires otherwise. The client also requires an unboxing video from the customer before a damage claim is accepted.

Recommended implementation, not yet built:

- Do not build a custom wallet keyed by phone number.
- Do not rely on ordinary discount codes as the balance system. Codes are easy to share and hard to reconcile.
- Use Shopify native gift cards, issued through the Admin API or Shopify Flow, as the store-credit balance.
- Gate the claim on the unboxing video (upload location and review step still need a product decision).
- The FastAPI service can issue or look up gift cards later. It should not become a second ledger.

### Custom size

When the shopper chooses Custom Size, the intended behaviour is:

- Add a customization fee to the line.
- Hide the standard size options.
- Show a clear warning that a custom-size piece is not returnable.
- Send the shopper to WhatsApp with a pre-filled message that includes the product link and the SKU.

None of that UI or fee logic is in this repo. The assistant prompt is allowed to discuss custom sizing, but it does not calculate a fee or open WhatsApp.

### Policy presentation

Store policies (shipping, prepaid-only payment, returns, custom-size non-returnability, unboxing-video requirement) were intended to sit in nested accordions on the site so the page stays readable. There is no policy component and no approved final policy copy in the repository.

### Assistant behaviour already written down

From `docs/AI_STYLE_GUIDE.md` and `Backend/prompts/system_atelier.txt`:

- Voice: formal, welcoming, specific about Indo-Western silhouette, drape, and cloth.
- Stay on fashion, sizing, Rarecuts/Rare Ritual collections, and luxury apparel.
- If asked about unrelated topics, deflect back to styling.
- Never invent a URL. Name the product only.

The brand string in those files is still “Rarecuts,” not “Rare Ritual.” Rename it when the client confirms the public brand line.

---

## 5. Immediate Next Steps for the Incoming Team

### Phase 0 — take custody of what exists

1. Clone the repository and check out `backend`, not `main`.
2. Read this document, `docs/PRD.md`, and `docs/AI_STYLE_GUIDE.md`.
3. Rotate the Groq key that was committed in `Backend/.env.sh`. Stop using that key.
4. Run `pytest -v` inside `Backend/` and confirm the suite passes before changing code.
5. Decide with the client whether the public brand in code, prompts, and the database name `rarecuts_atelier` should change to Rare Ritual now or at launch.

### What to collect from the client before building the store

| Item | Why it blocks work |
| --- | --- |
| DNS access for `rareritualstudio.com` | The site cannot be pointed at hosting without it. Confirm the registrar and that `rareritual.com` / `rarecuts.in` are not the live domain. |
| Shopify store URL, Storefront API token, and Admin API token | Nothing in the catalog can be real until these exist. The admin token field in `.env` is empty. |
| Razorpay Key ID and Key Secret, plus which legal entity owns the account | Prepaid checkout cannot be switched on. Confirm GST / registration status before going live. |
| Final written policies | Shipping, prepaid-only, store-credit returns, unboxing-video rule, custom-size non-returnability and fee. Do not invent policy text. |
| WhatsApp number for custom-size orders | Required for the pre-filled handoff message. |
| High-resolution logo and brand files | Not in the repository. |
| Product samples, photography, and video | Sampling is still pending. Do not design the final product grid around placeholder garments. |
| Mux account credentials, when video is in scope | No video pipeline exists yet. |
| MongoDB Atlas project, when vector search is in scope | Today’s database is local only. |

### Suggested build order

This is a practical sequence, not a promise that any of it was started.

1. Shopify foundation. Create the store, collections, prepaid-only Razorpay, and gift-card settings. Do not enable COD.
2. Next.js storefront. App Router, Tailwind, one home page and one product page reading real Storefront GraphQL. Generate types with `graphql-codegen`.
3. Cart and checkout handoff to Shopify, with Razorpay as the only payment method.
4. Custom-size UI: fee, hidden standard sizes, non-returnable warning, WhatsApp deep link with product URL and SKU.
5. Policy accordions using the client’s signed-off copy.
6. Replace `MockProductCatalogRepository` with a Shopify-backed catalog repository so the stylist only names real products.
7. Move chat history from a laptop MongoDB to a hosted database. Keep Atlas vector search as a later step, after the catalog sync job exists.
8. Mux “Scroll and Shop” only after product video exists. It is not required to open the store.
9. Rename user-facing copy from Rarecuts to Rare Ritual, including the system prompt, API error sentence if the client wants that voice, and docs.

### What not to rebuild

- Do not throw away the FastAPI chat service on `backend`. The repository split, Groq retry and model fallback, atomic save-after-success, and pytest layout are usable.
- Do not put checkout logic inside FastAPI. Shopify remains the commerce engine.
- Do not build a phone-number store-credit wallet. Use Shopify gift cards.
- Do not treat the four mock garments as the real collection.

### Known gaps the next team will hit immediately

- No frontend at all, despite README and PRD language that describes one.
- `main` and `backend` have diverged. GitHub `main` is behind even the local `main` branch.
- Style guide model names do not match `groq_client.py`.
- Order tracking is fake.
- A Groq secret is in the `backend` branch history.
- Brand rename from Rarecuts to Rare Ritual has not been applied to code or prompts.
