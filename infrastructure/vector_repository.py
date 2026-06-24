import math
import json
import logging
from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_

from domain.chunk import DocumentChunk

logger = logging.getLogger("infrastructure.vector_repository")

def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
    if not vec1 or not vec2 or len(vec1) != len(vec2):
        return 0.0
    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    mag1 = math.sqrt(sum(a * a for a in vec1))
    mag2 = math.sqrt(sum(b * b for b in vec2))
    if mag1 == 0 or mag2 == 0:
        return 0.0
    return dot_product / (mag1 * mag2)


class VectorRepository:
    """Mock Vector Repository using relational database and in-memory cosine similarity."""
    
    async def save_chunks(
        self,
        session: AsyncSession,
        document_id: int,
        chunks: List[str],
        embeddings: List[List[float]],
        role: str = None,
        department: str = None,
        tenant: str = None
    ) -> None:
        """Save document chunks with embeddings and metadata."""
        try:
            for text, emb in zip(chunks, embeddings):
                chunk_record = DocumentChunk(
                    document_id=document_id,
                    text=text,
                    embedding=json.dumps(emb),
                    role=role,
                    department=department,
                    tenant=tenant
                )
                session.add(chunk_record)
            await session.commit()
            logger.info(f"Saved {len(chunks)} chunks for document {document_id}")
        except Exception as e:
            logger.error(f"Error saving chunks: {e}")
            raise

    async def search(
        self,
        session: AsyncSession,
        query_embedding: List[float],
        role: str = None,
        department: str = None,
        tenant: str = None,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Search for top_k most similar chunks matching the metadata filters."""
        stmt = select(DocumentChunk)
        
        # Apply strict Tenant Isolation
        if tenant:
            stmt = stmt.filter(or_(DocumentChunk.tenant == tenant, DocumentChunk.tenant.is_(None)))
        else:
            stmt = stmt.filter(DocumentChunk.tenant.is_(None))
            
        # Department filter
        if department:
            stmt = stmt.filter(or_(DocumentChunk.department == department, DocumentChunk.department.is_(None)))
        else:
            stmt = stmt.filter(DocumentChunk.department.is_(None))
            
        # Role filter (Admin can see anything, otherwise must match or be public)
        if role != "Admin":
            if role:
                stmt = stmt.filter(or_(DocumentChunk.role == role, DocumentChunk.role.is_(None)))
            else:
                stmt = stmt.filter(DocumentChunk.role.is_(None))

        result = await session.execute(stmt)
        chunks = result.scalars().all()
        
        # Calculate similarity
        scored_chunks = []
        for chunk in chunks:
            try:
                emb = json.loads(chunk.embedding)
                score = cosine_similarity(query_embedding, emb)
                scored_chunks.append({
                    "id": chunk.id,
                    "document_id": chunk.document_id,
                    "text": chunk.text,
                    "score": score
                })
            except Exception as e:
                logger.warning(f"Error parsing embedding for chunk {chunk.id}: {e}")
                
        # Sort by descending score
        scored_chunks.sort(key=lambda x: x["score"], reverse=True)
        return scored_chunks[:top_k]
