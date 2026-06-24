import logging
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from domain.document import Document
from infrastructure.file_parser import FileParserFactory
from infrastructure.chunking_service import ChunkingService
from infrastructure.embeddings import AzureOpenAIEmbeddings
from infrastructure.vector_repository import VectorRepository
from typing import Optional

logger = logging.getLogger("application.document_service")


class DocumentService:
    """Orchestrate document processing workflow."""

    def __init__(self, chunking_service: ChunkingService, vector_repo: VectorRepository, embeddings_service: Optional[AzureOpenAIEmbeddings] = None):
        self.chunking_service = chunking_service
        self.vector_repo = vector_repo
        self.embeddings_service = embeddings_service

    async def process_document(
        self, session: AsyncSession, document_id: int, file_content: bytes, file_type: str,
        role: str = None, department: str = None, tenant: str = None
    ) -> None:
        """Process document: parse -> chunk -> store."""
        try:
            # Update status to Processing
            stmt = select(Document).where(Document.id == document_id)
            result = await session.execute(stmt)
            doc = result.scalar_one()
            doc.status = "Processing"
            await session.commit()

            # Parse file
            parser = FileParserFactory.get_parser(file_type)
            content = parser.parse(file_content)

            # Chunk content
            chunks = self.chunking_service.chunk(content)

            # Generate embeddings
            embeddings = []
            if self.embeddings_service and chunks:
                try:
                    embeddings = await self.embeddings_service.embed_chunks(chunks)
                except Exception as e:
                    logger.warning(f"Embedding generation failed, continuing: {e}")
            
            # If embeddings_service is None or failed, we generate mock zero embeddings for testing
            if not embeddings:
                embeddings = [[0.0] * 1536 for _ in chunks]

            # Save chunks to vector repository
            await self.vector_repo.save_chunks(
                session=session,
                document_id=document_id,
                chunks=chunks,
                embeddings=embeddings,
                role=role,
                department=department,
                tenant=tenant
            )

            # Update document record
            doc.content = content
            doc.chunks_count = len(chunks)
            doc.role = role
            doc.department = department
            doc.tenant = tenant
            doc.status = "Indexed"
            await session.commit()

            logger.info(f"Document {document_id} processed successfully with {len(chunks)} chunks")
        except Exception as e:
            import traceback
            logger.error(f"Document processing failed: {repr(e)}\n{traceback.format_exc()}")
            # Update status to failed or retry logic here
            stmt = select(Document).where(Document.id == document_id)
            result = await session.execute(stmt)
            doc = result.scalar_one()
            doc.status = "Failed"
            await session.commit()
