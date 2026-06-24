import importlib
import json
import pytest
from httpx import AsyncClient, ASGITransport
from infrastructure.auth import create_access_token
from langchain_core.messages import HumanMessage
from application.graph.workflow import create_workflow
from infrastructure.langgraph_checkpointer import CheckpointerFactory

@pytest.mark.asyncio
async def test_chat_context_retention(monkeypatch):
    """Test 3.2.A: Context Retention across turns using the checkpointer."""
    monkeypatch.setenv("CHECKPOINT_DB_PATH", ":memory:")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "fake")
    
    saver = await CheckpointerFactory.get_saver()
    try:
        app = create_workflow(checkpointer=saver)
        
        config = {"configurable": {"thread_id": "test_session_1"}}
        
        # Turn 1
        inputs1 = {"messages": [HumanMessage(content="Who is the CEO?")]}
        async for _ in app.astream(inputs1, config=config, stream_mode="updates"):
            pass
            
        state1 = await saver.aget(config)
        msgs1 = state1.get("channel_values", {}).get("messages", [])
        assert len(msgs1) == 2 # 1 Human, 1 AI
        
        # Turn 2
        inputs2 = {"messages": [HumanMessage(content="Where does he live?")]}
        async for _ in app.astream(inputs2, config=config, stream_mode="updates"):
            pass
            
        state2 = await saver.aget(config)
        msgs2 = state2.get("channel_values", {}).get("messages", [])
        assert len(msgs2) == 4 # 2 Human, 2 AI
    finally:
        await CheckpointerFactory.close()

@pytest.mark.asyncio
async def test_session_recovery(monkeypatch):
    """Test 3.2.B: Terminate session and reload chat history from API."""
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    monkeypatch.setenv("CHECKPOINT_DB_PATH", ":memory:")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "fake")
    
    import api.main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app
    await main_mod.startup()
    
    token = create_access_token("shivam1", "Admin", tenant="TenantA")
    headers = {"Authorization": f"Bearer {token}"}
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Create a session
        resp = await ac.post("/api/v1/chat/sessions?title=Test", headers=headers)
        assert resp.status_code == 200
        session_id = resp.json()["session_id"]
        
        # Populate some state manually through the graph directly to simulate a chat
        saver = await CheckpointerFactory.get_saver()
        graph = create_workflow(checkpointer=saver)
        await graph.ainvoke(
            {"messages": [HumanMessage(content="Who is the CEO?")]},
            config={"configurable": {"thread_id": session_id}}
        )
        
        # Now fetch history via API
        hist_resp = await ac.get(f"/api/v1/chat/sessions/{session_id}/history", headers=headers)
        assert hist_resp.status_code == 200
        hist_data = hist_resp.json()
        assert len(hist_data["messages"]) == 2
        assert hist_data["messages"][0]["content"] == "Who is the CEO?"
        assert hist_data["messages"][1]["content"] == "The CEO is John Doe."
        
        await CheckpointerFactory.close()

@pytest.mark.asyncio
async def test_stream_integrity(monkeypatch):
    """Test 3.2.C: Verify the /stream endpoint emits SSE without dropping characters."""
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    monkeypatch.setenv("CHECKPOINT_DB_PATH", ":memory:")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "fake")
    
    import api.main as main_mod
    importlib.reload(main_mod)
    app = main_mod.app
    await main_mod.startup()
    
    token = create_access_token("shivam1", "Admin", tenant="TenantA")
    headers = {"Authorization": f"Bearer {token}"}
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        resp = await ac.post("/api/v1/chat/sessions?title=Test", headers=headers)
        session_id = resp.json()["session_id"]
        
        payload = {"session_id": session_id, "message": "Who is the CEO?"}
        
        # Consume the SSE stream
        async with ac.stream("POST", "/api/v1/chat/stream", json=payload, headers=headers) as response:
            assert response.status_code == 200
            
            lines = []
            async for line in response.aiter_lines():
                lines.append(line)
                
            # SSE usually contains data: {"content": ...}
            # Look for the data chunks
            data_lines = [l for l in lines if l.startswith("data: ")]
            
            # Should have at least the message and the [DONE]
            assert len(data_lines) >= 2
            
            done_line = data_lines[-1]
            assert "[DONE]" in done_line
            
            # Parse the actual message chunk
            chunk_line = data_lines[0].replace("data: ", "")
            chunk_data = json.loads(chunk_line)
            assert chunk_data["content"] == "The CEO is John Doe."
            
        await CheckpointerFactory.close()
