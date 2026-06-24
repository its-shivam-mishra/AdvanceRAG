# Feature Summary

## Purpose
This document explains why each folder/file/method/library exists in this Clean Architecture FastAPI scaffold and the rationale for choices on every feature.

## Folders
- **api**: HTTP surface, routing, and middleware (request/response lifecycle).
- **application**: Use-case / orchestration layer (business workflows; currently scaffolded for future services).
- **domain**: Core domain models and business logic (entities, value objects, domain rules).
- **infrastructure**: External integrations (database, messaging, file storage).
- **core**: Shared cross-cutting concerns (settings, logging).
- **tests**: Async tests exercising startup, DB connection, and middleware behavior.

## Key Files (what they do)
- `api/main.py` : FastAPI app, attaches `CorrelationIdMiddleware`, loads `Settings`, creates `Database` helper, and implements startup/shutdown hooks. Startup enforces `DATABASE_URL` and triggers DB connect.
- `api/middleware.py` : `CorrelationIdMiddleware` (subclass of `BaseHTTPMiddleware`) — reads/creates `X-Correlation-ID`, stores it on `request.state`, logs request/response, and attaches header to responses.
- `core/settings.py` : Centralized configuration using `pydantic-settings` (`BaseSettings`). Loads env from `.env` (env-file behavior and defaults).
- `core/logging_config.py` : Simple logging bootstrap used early in app import to ensure consistent log formatting and levels.
- `infrastructure/db.py` : Async database helper:
  - `Database.__init__`: stores raw URL.
  - `connect()`: normalizes `postgresql://` → `postgresql+asyncpg://` if needed, creates `AsyncEngine` via `create_async_engine`, prepares a `sessionmaker`, and executes a smoke `SELECT 1`.
  - `disconnect()`: disposes engine.
  - `get_session()`: returns an `AsyncSession` instance (raises if not connected).
  - `create_tables()`: sets up domain tables from SQLAlchemy models.
  - `seed_users()`: inserts test users `shivam1` and `shivam2` with seeded credentials.
- `infrastructure/auth.py` : JWT auth helper and RBAC enforcement:
  - `create_access_token()`: issues bearer JWTs with `sub`, `role`, and expiration.
  - `validate_jwt()`: verifies token presence, signature, expiration, and returns payload.
  - `authorize_request()`: authorizes API requests by required role and raises 403 for unauthorized roles.
- `domain/user.py` : Domain entity mapping `User` to `users` table, including role and password hash fields.
- `api/main.py` : Adds startup data seeding, protected `/protected` endpoint, and admin token generation.
- `tests/test_feature_1_2_auth.py` : Verifies valid auth, missing auth, invalid/expired tokens, and RBAC enforcement.
- `tests/test_env_startup.py` : Asserts app startup fails when `DATABASE_URL` is missing.
- `tests/test_db_connection.py` : Uses `sqlite+aiosqlite:///:memory:` to ensure the app starts and GET `/` returns ok.
- `tests/test_middleware_correlation.py` : Verifies `X-Correlation-ID` header is set and that the same ID appears in logs.

## Why these libraries
- `fastapi`: Lightweight, async-first web framework for API endpoints and lifecycle events.
- `pydantic-settings`: Centralized, typed settings loading from env/.env with validation and defaults.
- `SQLAlchemy[asyncio]`: Mature ORM with full asyncio support and session/engine patterns.
- `asyncpg`: High-performance async Postgres driver (used via `postgresql+asyncpg://`).
- `aiosqlite`: Async SQLite driver for fast, in-memory tests.
- `httpx`: Async HTTP client for ASGI testing (`AsyncClient`).
- `pytest` + `pytest-asyncio`: Test runner and async test support.
- `anyio`: Async backend utilities (compat for testing and HTTPX).

## Feature 1.2: Identity Provisioning & Security Interceptors
- Added `domain/user.py` as the core user entity mapping to the `users` table.
- Added `infrastructure/auth.py` to centralize JWT generation and validation, and to provide `authorize_request()` for role-based endpoint enforcement.
- Extended `core/settings.py` with JWT configuration values used for signing and verifying tokens.
- Extended `infrastructure/db.py` with `create_tables()` and `seed_users()` so the startup lifecycle can provision test users `shivam1` and `shivam2`.
- Updated `api/main.py` to seed users at startup and expose a protected endpoint requiring an `Admin` role.
- Added `tests/test_feature_1_2_auth.py` to cover valid auth, missing auth, invalid/expired tokens, and RBAC enforcement.
- Added `tests/conftest.py` to ensure pytest can import modules from the repository root during test execution.

## Design rationale / notes
- Separation of concerns: Clean Architecture folders isolate HTTP, application logic, domain rules, and infrastructure for testability and replacement.
- Settings loaded once from `core.settings` so all modules share a single source of truth.
- DB normalization: Accept both sync-style `postgresql://` and async `postgresql+asyncpg://` URLs to reduce developer friction.
- Middleware writes the correlation id to `request.state` so downstream handlers and loggers can access it (no global state).
- Tests rely on environment overrides via `monkeypatch` to avoid persistent configuration changes.
- Import issues in tests are usually caused by test runner `PYTHONPATH`. Fix options:
  - run `pytest` from repository root, or
  - add `tests/conftest.py` that inserts the repo root into `sys.path`, or
  - create packaging (`pyproject.toml` / `setup.py`) and `pip install -e .`.

## Feature 2.2: Context Vector Search Engine
- Added `domain/chunk.py` with the `DocumentChunk` model to store document chunks, embeddings, and metadata fields (`role`, `department`, `tenant`).
- Added `department` and `tenant` fields to `User` and `Document` models for context tracking and tenant isolation.
- Created `infrastructure/vector_repository.py` to handle chunk insertion and perform in-memory cosine similarity searches, properly filtering by `tenant`, `department`, and `role`.
- Created `application/search_service.py` exposing `SearchKnowledgeUseCase` to coordinate vector retrieval.
# Feature Summary

## Purpose
This document explains why each folder/file/method/library exists in this Clean Architecture FastAPI scaffold and the rationale for choices on every feature.

## Folders
- **api**: HTTP surface, routing, and middleware (request/response lifecycle).
- **application**: Use-case / orchestration layer (business workflows; currently scaffolded for future services).
- **domain**: Core domain models and business logic (entities, value objects, domain rules).
- **infrastructure**: External integrations (database, messaging, file storage).
- **core**: Shared cross-cutting concerns (settings, logging).
- **tests**: Async tests exercising startup, DB connection, and middleware behavior.

## Key Files (what they do)
- `api/main.py` : FastAPI app, attaches `CorrelationIdMiddleware`, loads `Settings`, creates `Database` helper, and implements startup/shutdown hooks. Startup enforces `DATABASE_URL` and triggers DB connect.
- `api/middleware.py` : `CorrelationIdMiddleware` (subclass of `BaseHTTPMiddleware`) — reads/creates `X-Correlation-ID`, stores it on `request.state`, logs request/response, and attaches header to responses.
- `core/settings.py` : Centralized configuration using `pydantic-settings` (`BaseSettings`). Loads env from `.env` (env-file behavior and defaults).
- `core/logging_config.py` : Simple logging bootstrap used early in app import to ensure consistent log formatting and levels.
- `infrastructure/db.py` : Async database helper:
  - `Database.__init__`: stores raw URL.
  - `connect()`: normalizes `postgresql://` → `postgresql+asyncpg://` if needed, creates `AsyncEngine` via `create_async_engine`, prepares a `sessionmaker`, and executes a smoke `SELECT 1`.
  - `disconnect()`: disposes engine.
  - `get_session()`: returns an `AsyncSession` instance (raises if not connected).
  - `create_tables()`: sets up domain tables from SQLAlchemy models.
  - `seed_users()`: inserts test users `shivam1` and `shivam2` with seeded credentials.
- `infrastructure/auth.py` : JWT auth helper and RBAC enforcement:
  - `create_access_token()`: issues bearer JWTs with `sub`, `role`, and expiration.
  - `validate_jwt()`: verifies token presence, signature, expiration, and returns payload.
  - `authorize_request()`: authorizes API requests by required role and raises 403 for unauthorized roles.
- `domain/user.py` : Domain entity mapping `User` to `users` table, including role and password hash fields.
- `api/main.py` : Adds startup data seeding, protected `/protected` endpoint, and admin token generation.
- `tests/test_feature_1_2_auth.py` : Verifies valid auth, missing auth, invalid/expired tokens, and RBAC enforcement.
- `tests/test_env_startup.py` : Asserts app startup fails when `DATABASE_URL` is missing.
- `tests/test_db_connection.py` : Uses `sqlite+aiosqlite:///:memory:` to ensure the app starts and GET `/` returns ok.
- `tests/test_middleware_correlation.py` : Verifies `X-Correlation-ID` header is set and that the same ID appears in logs.

## Why these libraries
- `fastapi`: Lightweight, async-first web framework for API endpoints and lifecycle events.
- `pydantic-settings`: Centralized, typed settings loading from env/.env with validation and defaults.
- `SQLAlchemy[asyncio]`: Mature ORM with full asyncio support and session/engine patterns.
- `asyncpg`: High-performance async Postgres driver (used via `postgresql+asyncpg://`).
- `aiosqlite`: Async SQLite driver for fast, in-memory tests.
- `httpx`: Async HTTP client for ASGI testing (`AsyncClient`).
- `pytest` + `pytest-asyncio`: Test runner and async test support.
- `anyio`: Async backend utilities (compat for testing and HTTPX).

## Feature 1.2: Identity Provisioning & Security Interceptors
- Added `domain/user.py` as the core user entity mapping to the `users` table.
- Added `infrastructure/auth.py` to centralize JWT generation and validation, and to provide `authorize_request()` for role-based endpoint enforcement.
- Extended `core/settings.py` with JWT configuration values used for signing and verifying tokens.
- Extended `infrastructure/db.py` with `create_tables()` and `seed_users()` so the startup lifecycle can provision test users `shivam1` and `shivam2`.
- Updated `api/main.py` to seed users at startup and expose a protected endpoint requiring an `Admin` role.
- Added `tests/test_feature_1_2_auth.py` to cover valid auth, missing auth, invalid/expired tokens, and RBAC enforcement.
- Added `tests/conftest.py` to ensure pytest can import modules from the repository root during test execution.

## Design rationale / notes
- Separation of concerns: Clean Architecture folders isolate HTTP, application logic, domain rules, and infrastructure for testability and replacement.
- Settings loaded once from `core.settings` so all modules share a single source of truth.
- DB normalization: Accept both sync-style `postgresql://` and async `postgresql+asyncpg://` URLs to reduce developer friction.
- Middleware writes the correlation id to `request.state` so downstream handlers and loggers can access it (no global state).
- Tests rely on environment overrides via `monkeypatch` to avoid persistent configuration changes.
- Import issues in tests are usually caused by test runner `PYTHONPATH`. Fix options:
  - run `pytest` from repository root, or
  - add `tests/conftest.py` that inserts the repo root into `sys.path`, or
  - create packaging (`pyproject.toml` / `setup.py`) and `pip install -e .`.

## Feature 2.2: Context Vector Search Engine
- Added `domain/chunk.py` with the `DocumentChunk` model to store document chunks, embeddings, and metadata fields (`role`, `department`, `tenant`).
- Added `department` and `tenant` fields to `User` and `Document` models for context tracking and tenant isolation.
- Created `infrastructure/vector_repository.py` to handle chunk insertion and perform in-memory cosine similarity searches, properly filtering by `tenant`, `department`, and `role`.
- Created `application/search_service.py` exposing `SearchKnowledgeUseCase` to coordinate vector retrieval.
- Added `api/routes/search.py` providing the `GET /api/v1/search` endpoint.
- Updated JWT payloads in `infrastructure/auth.py` to securely store user metadata.
- Implemented `tests/test_feature_2_2_search.py` verifying accurate retrieval, strict tenant isolation, and empty result behavior.

## Feature 3.1 & 3.2: Stateful Agent Orchestration Engine via LangGraph
- Added `domain/chat.py` with the `Conversation` model to track high-level chat sessions per user.
- Built a LangGraph orchestration engine (`application/graph/workflow.py` and `nodes.py`) representing conversational states with nodes (`classifier`, `rag`, `sql`, `devops`, `compose`) and dynamic state tracking in `state.py`.
- Implemented `infrastructure/langgraph_checkpointer.py` using `AsyncSqliteSaver` to persist conversation history context across LLM turns reliably.
- Added new endpoints in `api/routes/chat.py`:
  - `POST /api/v1/chat/sessions`: Creates a persistent chat session thread.
  - `GET /api/v1/chat/sessions/{session_id}/history`: Fetches context from the checkpointer database.
  - `POST /api/v1/chat/stream`: Streams LangGraph node update events efficiently as Server-Sent Events (SSE).
- Mocked LLM responses seamlessly for testing intent classifications without API keys.
- Implemented robust testing for LangGraph routing paths (`test_feature_3_1_graph.py`) and FastAPI chat management (`test_feature_3_2_chat.py`).

---

## Sprint 4: Action Tools, SQL Access, and MCP

### Feature 4.1: Read-Only SQL Analytical Assistant
- `SqlExecutor`: Implemented an isolated asynchronous pool using SQLAlchemy `text` to execute analytical queries against the underlying database.
- `Security Gate`: The `SqlExecutor` intercepts and strictly blocks dangerous DML and DDL commands (`DROP`, `UPDATE`, `INSERT`) before they hit the database, raising an immediate error message to the user.
- `Resource Constraints`: Protects memory by seamlessly appending a `LIMIT 100` clause to any boundless query.
- `Orchestration`: The `execute_sql` LangGraph node safely summarizes the resulting tabular output back to the user context.

### Feature 4.2: Azure DevOps Ticket Creation via MCP Engine
- `MCP Client`: Created `MCPEngineClient` to mock the JSON-RPC interface and interactions of the Model Context Protocol targeting an Azure DevOps workspace.
- `Slot-Filling Workflow`: Replaced monolithic execution with an iterative `devops_slot_filling` node that pauses the workflow and asks for necessary components (`Title`, `Description`) if they are missing from the chat history.
- `Human-in-the-Loop (HITL) Gate`: Built `devops_approval_gate` using native conditional routing to suspend execution before external mutation. Upon receiving explicit "Approve" or "Yes" via the subsequent chat turn, the workflow resumes and seamlessly delegates to `devops_commit` which issues the creation command.

---

## Sprint 5: Enterprise Hardening, Compliance, and Security Engineering

### Feature 5.1: Multi-Layer Security Perimeter
- `Prompt Injection Guardrail`: Implemented `MALICIOUS_PHRASES` scanning immediately inside the `classify_intent` block. It actively rejects known jailbreaks (e.g. "ignore previous instructions") before contacting the LLM.
- `Document Poisoning Defense`: Used tightly bound Markdown block tags (`=== UNTRUSTED CONTEXT ===`) accompanied by strict instructions inside `compose_response`. This prevents maliciously crafted corporate documents from executing hidden code or commanding the Agent via context window poisoning.

### Feature 5.2: Monitoring, Auditing, and Performance Tracing
- `AuditLog Entity`: Added `domain/audit.py` creating the `audit_logs` table tracking `user_id`, `action_type`, and `timestamp`.
- `Async Log Pipeline`: Built an asynchronous pipeline using FastAPI `BackgroundTasks` in `api/routes/search.py` so the system natively commits an `AuditLog` entry immediately after document retrieval without blocking the HTTP response latency.
- `Performance Tracing`: Set up `opentelemetry-instrumentation-fastapi` inside `infrastructure/telemetry.py` to seamlessly collect distributed traces across API bounds.
- `Graceful Degradation`: Wrapped upstream LLM calls within `application/graph/nodes.py` with robust exception handling catching `TimeoutError` and surfacing a polite UI response rather than crashing the workflow.
