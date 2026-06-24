import logging
from typing import List

logger = logging.getLogger("infrastructure.chunking_service")


class ChunkingService:
    """Semantic chunking with overlapping windows."""

    def __init__(self, chunk_size: int = 500, overlap: int = 100):
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk(self, text: str) -> List[str]:
        """Split text into overlapping chunks based on token count estimate."""
        words = text.split()
        chunks = []
        start = 0

        while start < len(words):
            end = min(start + self.chunk_size, len(words))
            chunk = " ".join(words[start:end])
            chunks.append(chunk)
            if end == len(words):
                break
            start = end - self.overlap


        logger.info(f"Created {len(chunks)} chunks from document")
        return chunks
