import logging
import asyncio
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from infrastructure.db import Database
from domain.document import Document
from application.document_service import DocumentService
from infrastructure.chunking_service import ChunkingService
from infrastructure.embeddings import AzureOpenAIEmbeddings
from infrastructure.vector_repository import VectorRepository
import os

logger = logging.getLogger("api.routes.documents")
router = APIRouter(prefix="/api/v1/documents", tags=["documents"])

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt", "csv"}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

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


from infrastructure.auth import validate_jwt

@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: Database = Depends(get_db),
    role: str = Form(None),
    department: str = Form(None),
    tenant: str = Form(None),
    user_payload: dict = Depends(validate_jwt)
):
    """Upload and begin async processing of document."""
    try:
        # Validate file type
        file_ext = file.filename.split(".")[-1].lower()
        if file_ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"Unsupported file type: {file_ext}")

        # Validate file size
        content = await file.read()
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail="File size exceeds 5MB limit")

        # Create document record (status: Pending)
        async with db.get_session() as session:
            doc = Document(filename=file.filename, file_type=file_ext, status="Pending")
            session.add(doc)
            await session.commit()
            doc_id = doc.id

        # Schedule async processing
        asyncio.create_task(
            _process_document_async(db, doc_id, content, file_ext, role, department, tenant)
        )

        logger.info(f"Document {doc_id} uploaded and queued for processing")
        return {"status": "Accepted", "document_id": doc_id, "message": "File uploaded for processing"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


async def _process_document_async(db: Database, doc_id: int, content: bytes, file_type: str, role: str = None, department: str = None, tenant: str = None):
    """Background task for document processing."""
    try:
        chunking_service = ChunkingService(chunk_size=500, overlap=100)
        api_key = os.getenv("AZURE_OPENAI_API_KEY")
        endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        embeddings_service = AzureOpenAIEmbeddings(api_key, endpoint) if api_key and endpoint else None
        vector_repo = VectorRepository()
        
        doc_service = DocumentService(chunking_service, vector_repo, embeddings_service)
        async with db.get_session() as session:
            await doc_service.process_document(session, doc_id, content, file_type, role, department, tenant)
    except Exception as e:
        logger.error(f"Background processing failed for doc {doc_id}: {e}")

