# AdvanceRAG

AdvanceRAG is an enterprise-grade AI orchestrator built with FastAPI, LangGraph, and Async SQLAlchemy. It provides a stateful chat orchestrator with built-in intent routing, context vector searching (RAG), a secure SQL analytical assistant, Mock MCP Azure DevOps execution, and enterprise security hardening.

## Core Capabilities

- **Stateful Orchestration**: Powered by LangGraph to maintain chat context using SQLite checkpointing.
- **Intent Classification**: Dynamically routes user messages into specialized agent logic (`RAG`, `SQL`, `DevOps`).
- **Secure SQL Executor**: Intercepts queries, blocks dangerous DDL/DML, and natively truncates oversized data limits.
- **Action Tools & MCP**: Includes Human-in-the-Loop (HITL) DevOps ticket creation with iterative slot filling.
- **Enterprise Security**: Active Prompt Injection scanning, document poisoning defense via Markdown context binding, and async Audit Logging.
- **Modern Web UI**: Built-in premium Dark Mode SPA using Vanilla CSS/JS with glassmorphism, natively served via FastAPI to visualize streaming chat events and upload files.
- **Clean Architecture**: Strong boundary separations between Domain, Application, and Infrastructure layers.

---

## 1. Local Setup

### Prerequisites
- Python 3.10+
- (Optional) PostgreSQL server if using standard db mode instead of SQLite memory.

### Installation

1. **Clone and Setup Virtual Environment:**
```bash
python -m venv .venv
.venv\Scripts\activate  # On Windows
# source .venv/bin/activate  # On Linux/Mac
```

2. **Install Dependencies:**
```bash
pip install -r requirements.txt
```

---

## 2. Environment Configuration

Create a `.env` file in the root directory. You can use SQLite for local testing without needing a Postgres instance.

```env
# Database Settings
# Use in-memory SQLite for quick local dev/testing
DATABASE_URL=sqlite+aiosqlite:///:memory:
# Or use Postgres:
# DATABASE_URL=postgresql+asyncpg://postgres:12345@localhost:5432/vectordb

# Azure OpenAI Setup
AZURE_OPENAI_ENDPOINT="https://<your-instance>.openai.azure.com/"
AZURE_OPENAI_API_KEY="your_api_key_here"
AZURE_OPENAI_API_VERSION=2024-12-01-preview
AZURE_OPENAI_CHAT_DEPLOYMENT=gpt-4
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-3-small

# Azure DevOps MCP Simulation Setup
AZURE_DEVOPS_PAT=your_devops_pat
AZURE_DEVOPS_ORG=your_organization
AZURE_DEVOPS_PROJECT=your_project

# Auth Settings
JWT_SECRET="change-me-for-production-32-char-key-value!"
```

*(Note: If no Azure API keys are provided or are set to `fake`, the application will seamlessly default to mocked LLM intent responses for local testing).*

---

## 3. Running the Application

To start the FastAPI server locally with auto-reload:

```bash
uvicorn api.main:app --reload --port 8000
```

Once running, you can access the application locally:
- **Web UI Application:** [http://127.0.0.1:8000/](http://127.0.0.1:8000/) 
- **Swagger Docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc:** [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

### Using the Web UI
The Web UI provides a dynamic, streaming interface to chat with the Orchestrator and upload documents via drag-and-drop.
1. Navigate to [http://127.0.0.1:8000/](http://127.0.0.1:8000/) in your browser.
2. Log in using the pre-seeded default credentials:
   - **Username**: `shivam1`
   - **Password**: `Abc@12345`
3. Chat with the agent, test out DevOps ticket creation (to see the interactive HITL gates), and upload text files to the Vector database.

---

## 4. Testing

AdvanceRAG uses `pytest` and `pytest-asyncio` for comprehensive end-to-end integration testing. 

You can run the entire test suite which covers Identity Provisioning, RAG ingestion, Stateful Graph Orchestration, SQL Security, HITL gates, and Observability tracing:

```bash
pytest -v
```

If you wish to run a specific test sprint suite (e.g., Sprint 4's SQL and MCP tools):
```bash
pytest tests/test_feature_4_1_sql.py tests/test_feature_4_2_mcp.py -v
```

---

## 5. Endpoints Overview

- **Auth**: `POST /token` -> Exchanges username/password for a JWT.
- **Documents**: `POST /api/v1/documents/upload` -> Ingests un-structured documents.
- **Search**: `GET /api/v1/search` -> Performs semantic cosine-similarity search.
- **Chat**:
  - `POST /api/v1/chat/sessions` -> Creates a conversational thread for the state machine.
  - `POST /api/v1/chat/stream` -> Submits a message to the orchestrator, receiving SSE (Server-Sent Events) dynamically as the LangGraph state progresses.
  - `GET /api/v1/chat/sessions/{session_id}/history` -> Retrieves context history from the LangGraph checkpointer SQLite database.
