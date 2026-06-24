import os
import uuid
import json
import logging
from fastapi import APIRouter, Depends, HTTPException
from sse_starlette.sse import EventSourceResponse
from langchain_core.messages import HumanMessage, AIMessage

from infrastructure.db import Database
from infrastructure.auth import validate_jwt
from infrastructure.langgraph_checkpointer import CheckpointerFactory
from application.graph.workflow import create_workflow
from application.search_service import SearchKnowledgeUseCase
from infrastructure.vector_repository import VectorRepository
from infrastructure.embeddings import AzureOpenAIEmbeddings
from domain.chat import Conversation

logger = logging.getLogger("api.routes.chat")
router = APIRouter(prefix="/api/v1/chat", tags=["chat"])

_db: Database = None

def set_db(db: Database):
    global _db
    _db = db

async def get_db() -> Database:
    if _db is None:
        raise RuntimeError("Database not initialized")
    return _db

@router.post("/sessions")
async def create_session(
    title: str = "New Chat",
    user_payload: dict = Depends(validate_jwt),
    db: Database = Depends(get_db)
):
    """Creates a new conversation session."""
    session_id = str(uuid.uuid4())
    username = user_payload.get("sub")
    
    async with db.get_session() as session:
        conv = Conversation(id=session_id, username=username, title=title)
        session.add(conv)
        await session.commit()
        
    return {"session_id": session_id, "title": title}

@router.get("/sessions/{session_id}/history")
async def get_session_history(
    session_id: str,
    user_payload: dict = Depends(validate_jwt)
):
    """Retrieves chat history using the checkpointer."""
    saver = await CheckpointerFactory.get_saver()
    config = {"configurable": {"thread_id": session_id}}
    
    state_config = await saver.aget(config)
    if not state_config:
        return {"messages": []}
        
    messages = state_config.get("channel_values", {}).get("messages", [])
    
    history = []
    for msg in messages:
        if isinstance(msg, HumanMessage):
            history.append({"role": "user", "content": msg.content})
        elif isinstance(msg, AIMessage):
            history.append({"role": "assistant", "content": msg.content})
            
    return {"messages": history}

@router.post("/stream")
async def stream_chat(
    payload: dict,
    user_payload: dict = Depends(validate_jwt),
    db: Database = Depends(get_db)
):
    """Streams the agent response via SSE."""
    session_id = payload.get("session_id")
    user_message = payload.get("message")
    
    if not session_id or not user_message:
        raise HTTPException(status_code=400, detail="Missing session_id or message")
        
    api_key = os.getenv("AZURE_OPENAI_API_KEY")
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
    embeddings_service = AzureOpenAIEmbeddings(api_key, endpoint) if api_key and endpoint else None
    
    vector_repo = VectorRepository()
    search_service = SearchKnowledgeUseCase(vector_repo, embeddings_service)
    
    saver = await CheckpointerFactory.get_saver()
    app = create_workflow(checkpointer=saver)
    
    async def event_generator():
        try:
            async with db.get_session() as db_session:
                config = {
                    "configurable": {
                        "thread_id": session_id,
                        "db_session": db_session,
                        "search_service": search_service,
                        "user_payload": user_payload
                    }
                }
                
                inputs = {"messages": [HumanMessage(content=user_message)]}
                
                async for event in app.astream(inputs, config=config, stream_mode="updates"):
                    for node_name, state_update in event.items():
                        messages = state_update.get("messages", [])
                        if messages:
                            last_msg = messages[-1]
                            if isinstance(last_msg, AIMessage):
                                # Yield SSE chunks safely
                                chunk = {"content": last_msg.content, "node": node_name}
                                yield {"event": "message", "data": json.dumps(chunk)}
                
                yield {"event": "done", "data": "[DONE]"}
        except Exception as e:
            logger.error(f"Stream error: {e}")
            yield {"event": "error", "data": str(e)}

    return EventSourceResponse(event_generator())
