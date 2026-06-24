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
            from openai import AsyncAzureOpenAI
            
            deployment = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", self.model)
            client = AsyncAzureOpenAI(
                api_key=self.api_key, 
                azure_endpoint=self.endpoint, 
                api_version="2024-02-15-preview",
                max_retries=0,
                timeout=10.0
            )
            embeddings = []
            for chunk in chunks:
                response = await client.embeddings.create(input=chunk, model=deployment)
                embeddings.append(response.data[0].embedding)
            logger.info(f"Generated {len(embeddings)} embeddings")
            return embeddings
        except Exception as e:
            logger.error(f"Embedding error: {e}")
            raise
