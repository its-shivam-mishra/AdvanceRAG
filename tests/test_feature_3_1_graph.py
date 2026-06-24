import pytest
from langchain_core.messages import HumanMessage
from application.graph.workflow import create_workflow

@pytest.mark.asyncio
async def test_graph_routing_rag(monkeypatch):
    """Test 3.1.A: Prompt 'What is the leave policy?' triggers RAG node."""
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "fake")
    app = create_workflow(checkpointer=None)
    
    config = {
        "configurable": {
            "thread_id": "test_1",
            "db_session": None,
            "search_service": None,
            "user_payload": {}
        }
    }
    
    inputs = {"messages": [HumanMessage(content="What is the leave policy?")]}
    
    events = []
    async for event in app.astream(inputs, config=config, stream_mode="updates"):
        events.append(event)
        
    nodes_executed = [list(e.keys())[0] for e in events]
    assert "classifier" in nodes_executed
    assert "rag" in nodes_executed
    assert "compose" in nodes_executed

@pytest.mark.asyncio
async def test_graph_routing_sql(monkeypatch):
    """Test 3.1.B: Prompt 'How many tickets were closed yesterday?' triggers SQL node."""
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "fake")
    app = create_workflow(checkpointer=None)
    
    config = {"configurable": {"thread_id": "test_2"}}
    inputs = {"messages": [HumanMessage(content="How many tickets were closed yesterday?")]}
    
    events = []
    async for event in app.astream(inputs, config=config, stream_mode="updates"):
        events.append(event)
        
    nodes_executed = [list(e.keys())[0] for e in events]
    assert "sql" in nodes_executed

@pytest.mark.asyncio
async def test_graph_routing_devops(monkeypatch):
    """Test 3.1.C: Prompt 'File a bug for the login screen' triggers DevOps node."""
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "fake")
    app = create_workflow(checkpointer=None)
    
    config = {"configurable": {"thread_id": "test_3"}}
    inputs = {"messages": [HumanMessage(content="File a bug for the login screen")]}
    
    events = []
    async for event in app.astream(inputs, config=config, stream_mode="updates"):
        events.append(event)
        
    nodes_executed = [list(e.keys())[0] for e in events]
    assert "devops" in nodes_executed

@pytest.mark.asyncio
async def test_graph_citation_formatting(monkeypatch):
    """Test 3.1.D: Verification of citations appended in response."""
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "fake")
    app = create_workflow(checkpointer=None)
    
    config = {"configurable": {"thread_id": "test_4"}}
    inputs = {"messages": [HumanMessage(content="How many tickets were closed yesterday?")]}
    
    events = []
    async for event in app.astream(inputs, config=config, stream_mode="updates"):
        events.append(event)
        
    compose_event = events[-1]
    assert "compose" in compose_event
    response_msg = compose_event["compose"]["messages"][0].content
    assert "Citations:" in response_msg
    assert "[SQL_DB]" in response_msg
