import pytest
import os
from langchain_core.messages import HumanMessage
from application.graph.workflow import create_workflow
from infrastructure.langgraph_checkpointer import CheckpointerFactory

@pytest.mark.asyncio
async def test_mcp_devops_flow(monkeypatch):
    """Tests Feature 4.2: Slot Filling, HITL, and Azure DevOps commit."""
    monkeypatch.setenv("CHECKPOINT_DB_PATH", ":memory:")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "fake")
    
    saver = await CheckpointerFactory.get_saver()
    
    try:
        app = create_workflow(checkpointer=saver)
        config = {"configurable": {"thread_id": "test_devops_1"}}
        
        # Test 4.2.A: Slot Filling
        # Say "Create a bug."
        inputs1 = {"messages": [HumanMessage(content="Create a bug.")]}
        events1 = []
        async for event in app.astream(inputs1, config=config, stream_mode="updates"):
            events1.append(event)
            
        assert "devops_slot_filling" in events1[-1]
        msg1 = events1[-1]["devops_slot_filling"]["messages"][0].content
        assert "Please provide a Title and Description" in msg1
        
        # Now provide the title and description
        inputs2 = {"messages": [HumanMessage(content="Title: Login Issue. Description: Cannot login")]}
        events2 = []
        async for event in app.astream(inputs2, config=config, stream_mode="updates"):
            events2.append(event)
            
        # Test 4.2.B: HITL Confirmation
        assert "devops_approval_gate" in events2[-1]
        msg2 = events2[-1]["devops_approval_gate"]["messages"][0].content
        assert "You are about to create a DevOps ticket" in msg2
        assert "Title: Mock Title" in msg2 # Because of our mock LLM extraction
        assert "Do you approve?" in msg2
        
        # Test 4.2.C: Successful Creation
        # Approve the ticket
        inputs3 = {"messages": [HumanMessage(content="Yes")]}
        events3 = []
        async for event in app.astream(inputs3, config=config, stream_mode="updates"):
            events3.append(event)
            
        compose_event = events3[-1]
        assert "compose" in compose_event
        msg3 = compose_event["compose"]["messages"][0].content
        assert "Ticket created successfully" in msg3
        assert "BUG-" in msg3
        assert "https://dev.azure.com/mock/_workitems/edit/BUG-" in msg3
        
    finally:
        await CheckpointerFactory.close()
