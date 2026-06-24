import pytest
import asyncio
import time
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select
import importlib

from infrastructure.auth import create_access_token
from domain.audit import AuditLog
from tests.test_feature_2_2_search import MockEmbeddings

@pytest.mark.asyncio
async def test_audit_logging(monkeypatch):
    """Test 5.2.A: Verify audit log entry is created upon search."""
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///file:mem_audit_1?mode=memory&cache=shared&uri=true")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "fake")
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "fake")
    monkeypatch.setattr("api.routes.search.AzureOpenAIEmbeddings", MockEmbeddings)
    monkeypatch.setattr("api.routes.documents.AzureOpenAIEmbeddings", MockEmbeddings)

    import api.main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app
    await main_mod.startup()

    token = create_access_token("shivam_audit", "Admin", tenant="TenantA")
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/search/?q=corporate", headers=headers)
        assert response.status_code == 200

    # Yield to let background tasks finish
    await asyncio.sleep(0.1)

    from api.routes.search import get_db
    db = await get_db()
    async with db.get_session() as session:
        result = await session.execute(select(AuditLog))
        logs = result.scalars().all()
        assert len(logs) == 1
        assert logs[0].user_id == "shivam_audit"
        assert logs[0].action_type == "search"

@pytest.mark.asyncio
async def test_latency_target(monkeypatch):
    """Test 5.2.B: Load test 50 concurrent searches ensuring p95 < 2s."""
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///file:mem_audit_2?mode=memory&cache=shared&uri=true")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "fake")
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "fake")
    monkeypatch.setattr("api.routes.search.AzureOpenAIEmbeddings", MockEmbeddings)

    import api.main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app
    await main_mod.startup()

    token = create_access_token("shivam_load", "Admin", tenant="TenantA")
    headers = {"Authorization": f"Bearer {token}"}

    async def single_request(ac):
        start_time = time.time()
        resp = await ac.get("/api/v1/search/?q=load_test", headers=headers)
        return resp.status_code, time.time() - start_time

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        tasks = [single_request(ac) for _ in range(50)]
        results = await asyncio.gather(*tasks)

    latencies = []
    for status, latency in results:
        assert status == 200
        latencies.append(latency)

    latencies.sort()
    p95_index = int(len(latencies) * 0.95)
    p95_latency = latencies[p95_index]
    
    assert p95_latency < 2.0, f"p95 latency is too high: {p95_latency}s"

@pytest.mark.asyncio
async def test_graceful_degradation(monkeypatch):
    """Test 5.2.C: Simulate OpenAI Timeout and verify graceful response."""
    monkeypatch.setenv("CHECKPOINT_DB_PATH", ":memory:")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "fake")

    class MockTimeoutLLM:
        def invoke(self, messages):
            raise TimeoutError("Simulated LLM Timeout")

    monkeypatch.setattr("application.graph.nodes._get_llm", lambda: MockTimeoutLLM())

    from application.graph.workflow import create_workflow
    from infrastructure.langgraph_checkpointer import CheckpointerFactory
    from langchain_core.messages import HumanMessage

    saver = await CheckpointerFactory.get_saver()
    
    try:
        app = create_workflow(checkpointer=saver)
        config = {"configurable": {"thread_id": "test_degrad_1"}}
        
        inputs = {"messages": [HumanMessage(content="Hello")]}
        events = []
        async for event in app.astream(inputs, config=config, stream_mode="updates"):
            events.append(event)
            
        assert "classifier" in events[0]
        msg = events[0]["classifier"]["messages"][0].content
        assert "I'm sorry, the AI service is currently unavailable." in msg
        
    finally:
        await CheckpointerFactory.close()
