import logging
from typing import List
import os

logger = logging.getLogger("infrastructure.embeddings")


class AzureOpenAIEmbeddings:
    """Async interface to Azure OpenAI embeddings."""

    def __init__(self, api_key: str, endpoint: str, model: str = "text-embedding-ada-002"):
        self.api_key = api_key
        self.endpoint = endpoint
        self.model = model

    async def embed_chunks(self, chunks: List[str]) -> List[List[float]]:
        """Generate embeddings for document chunks using Azure OpenAI."""
        try:
            from openai import AzureOpenAI

            client = AzureOpenAI(api_key=self.api_key, azure_endpoint=self.endpoint, api_version="2024-02-15-preview")
            embeddings = []
            for chunk in chunks:
                response = client.embeddings.create(input=chunk, model=self.model)
                embeddings.append(response.data[0].embedding)
            logger.info(f"Generated {len(embeddings)} embeddings")
            return embeddings
        except Exception as e:
            logger.error(f"Embedding error: {e}")
            raise
