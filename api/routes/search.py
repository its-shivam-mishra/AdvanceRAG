import logging
import os
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Request, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.db import Database
from infrastructure.auth import validate_jwt
from infrastructure.vector_repository import VectorRepository
from infrastructure.embeddings import AzureOpenAIEmbeddings
from application.search_service import SearchKnowledgeUseCase
from domain.audit import AuditLog

logger = logging.getLogger("api.routes.search")
router = APIRouter(prefix="/api/v1/search", tags=["search"])

# Global db reference (will be set by main)
_db: Database = None

def set_db(db: Database):
    """Set the global database instance."""
    global _db
    _db = db

async def get_db() -> Database:
    """Get database dependency."""
    if _db is None:
        raise RuntimeError("Database not initialized")
    return _db

async def log_audit_action(session, user_id: str, action: str):
    try:
        log_entry = AuditLog(user_id=user_id, action_type=action)
        session.add(log_entry)
        await session.commit()
    except Exception as e:
        logger.error(f"Audit log failed: {str(e)}")

@router.get("/")
async def search_documents(
    request: Request,
    background_tasks: BackgroundTasks,
    q: str = Query(..., description="The search query string"),
    top_k: int = Query(3, description="Number of results to return"),
    user_payload: Dict[str, Any] = Depends(validate_jwt),
    db: Database = Depends(get_db)
):
    """Search for relevant document chunks using vector similarity."""
    try:
        api_key = os.getenv("AZURE_OPENAI_API_KEY")
        endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        embeddings_service = AzureOpenAIEmbeddings(api_key, endpoint) if api_key and endpoint else None
        
        vector_repo = VectorRepository()
        search_service = SearchKnowledgeUseCase(vector_repo, embeddings_service)
        
        async with db.get_session() as session:
            results = await search_service.search(session, q, user_payload, top_k)
            
            # 5.2.A Async Audit Logging
            background_tasks.add_task(log_audit_action, session, user_payload.get("sub", "unknown"), "search")
            
            return {"query": q, "results": results}
    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
