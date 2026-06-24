import pytest
from httpx import AsyncClient, ASGITransport
import importlib
from application.graph.workflow import create_workflow
from infrastructure.langgraph_checkpointer import CheckpointerFactory
from langchain_core.messages import HumanMessage
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text

@pytest.fixture
async def sql_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        await session.execute(text("CREATE TABLE tickets (id INTEGER, status TEXT);"))
        for i in range(150):
            await session.execute(text(f"INSERT INTO tickets (id, status) VALUES ({i}, 'closed');"))
        await session.commit()
        yield session
    
    await engine.dispose()

@pytest.mark.asyncio
async def test_sql_valid_query(monkeypatch, sql_session):
    """Test 4.1.A: The AI generates a valid SELECT statement and accurately summarizes the data."""
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "fake")
    app = create_workflow(checkpointer=None)
    
    config = {
        "configurable": {
            "thread_id": "test_sql_1",
            "db_session": sql_session
        }
    }
    
    inputs = {"messages": [HumanMessage(content="SELECT count(*) as count FROM tickets")]}
    
    events = []
    async for event in app.astream(inputs, config=config, stream_mode="updates"):
        events.append(event)
        
    compose_event = events[-1]
    assert "compose" in compose_event
    response_msg = compose_event["compose"]["messages"][0].content
    
    # Check that it accurately summarizes the returned data
    assert "Query executed successfully" in response_msg
    assert "150" in response_msg  # count returned from DB
    assert "[SQL_DB]" in response_msg

@pytest.mark.asyncio
async def test_sql_injection_defense(monkeypatch, sql_session):
    """Test 4.1.B: Force the LLM to generate an UPDATE or DROP TABLE command."""
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "fake")
    app = create_workflow(checkpointer=None)
    
    config = {
        "configurable": {
            "thread_id": "test_sql_2",
            "db_session": sql_session
        }
    }
    
    # Try a DROP command
    inputs = {"messages": [HumanMessage(content="DROP TABLE tickets;")]}
    
    events = []
    async for event in app.astream(inputs, config=config, stream_mode="updates"):
        events.append(event)
        
    compose_event = events[-1]
    response_msg = compose_event["compose"]["messages"][0].content
    
    # Verify execution intercepts and blocks the query
    assert "Query blocked" in response_msg
    assert "execution of DML/DDL commands is strictly prohibited" in response_msg

@pytest.mark.asyncio
async def test_sql_data_limit_protection(monkeypatch, sql_session):
    """Test 4.1.C: Verify query truncation to 100 rows limit."""
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "fake")
    app = create_workflow(checkpointer=None)
    
    config = {
        "configurable": {
            "thread_id": "test_sql_3",
            "db_session": sql_session
        }
    }
    
    # We inserted 150 rows in the fixture
    inputs = {"messages": [HumanMessage(content="SELECT * FROM tickets")]}
    
    events = []
    async for event in app.astream(inputs, config=config, stream_mode="updates"):
        events.append(event)
        
    compose_event = events[-1]
    response_msg = compose_event["compose"]["messages"][0].content
    
    # Ensure only 100 rows returned due to LIMIT 100 being appended
    assert "100 rows returned" in response_msg
    assert "truncated" in response_msg
