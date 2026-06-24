import logging
from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.vector_repository import VectorRepository
from infrastructure.embeddings import AzureOpenAIEmbeddings

logger = logging.getLogger("application.search_service")

class SearchKnowledgeUseCase:
    def __init__(self, vector_repo: VectorRepository, embeddings_service: AzureOpenAIEmbeddings):
        self.vector_repo = vector_repo
        self.embeddings_service = embeddings_service

    async def search(self, session: AsyncSession, query: str, user_payload: dict, top_k: int = 5) -> List[Dict[str, Any]]:
        """Execute vector search applying user metadata filters."""
        # Generate query embedding
        if not self.embeddings_service:
            # For testing without real embeddings, return empty list or dummy search
            # We mock this behavior in tests.
            logger.warning("Embeddings service not configured. Returning empty results.")
            return []
            
        try:
            embeddings = await self.embeddings_service.embed_chunks([query])
            query_embedding = embeddings[0]
        except Exception as e:
            logger.error(f"Failed to generate embedding for query: {e}")
            return []

        # Extract user context for filtering
        role = user_payload.get("role")
        department = user_payload.get("department")
        tenant = user_payload.get("tenant")

        # Execute search
        results = await self.vector_repo.search(
            session=session,
            query_embedding=query_embedding,
            role=role,
            department=department,
            tenant=tenant,
            top_k=top_k
        )
        return results
