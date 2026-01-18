"""Embedding service using OpenAI API."""

from typing import List
import os

from litellm import aembedding, embedding
from models.rag import RAGConfig
from utils.logger import setup_logger

logger = setup_logger(__name__)


class EmbeddingService:
    """Service for generating embeddings using OpenAI."""

    def __init__(self, config: RAGConfig = None):
        """Initialize embedding service.

        Args:
            config: RAG configuration
        """
        self.config = config or RAGConfig()
        self.model = self.config.embedding_model
        self.dimension = self.config.embedding_dimension

        # Check for API key
        if not os.getenv("OPENAI_API_KEY"):
            logger.warning("OPENAI_API_KEY not found in environment")

        logger.info(f"Initialized embedding service with model: {self.model}")

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts.

        Args:
            texts: List of text strings

        Returns:
            List of embedding vectors
        """
        try:
            # Use litellm for unified API
            response = embedding(
                model=self.model,
                input=texts,
            )

            # Extract embeddings
            embeddings = []
            if hasattr(response, 'data'):
                for item in response.data:
                    embeddings.append(item['embedding'])
            elif isinstance(response, list):
                embeddings = [item['embedding'] for item in response]

            logger.debug(f"Generated {len(embeddings)} embeddings")
            return embeddings

        except Exception as e:
            logger.error(f"Failed to generate embeddings: {e}")
            raise

    def embed_query(self, query: str) -> List[float]:
        """
        Generate embedding for a single query.

        Args:
            query: Query string

        Returns:
            Embedding vector
        """
        try:
            response = embedding(
                model=self.model,
                input=query,
            )

            # Extract embedding
            result_embedding = None
            if hasattr(response, 'data'):
                result_embedding = response.data[0]['embedding']
            elif isinstance(response, list):
                result_embedding = response[0]['embedding']

            logger.debug(f"Generated query embedding (dimension: {len(result_embedding)})")
            return result_embedding

        except Exception as e:
            logger.error(f"Failed to generate query embedding: {e}")
            raise

    async def embed_texts_async(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings asynchronously.

        Args:
            texts: List of text strings

        Returns:
            List of embedding vectors
        """
        try:
            response = await aembedding(
                model=self.model,
                input=texts,
            )

            # Extract embeddings
            embeddings = []
            if hasattr(response, 'data'):
                for item in response.data:
                    embeddings.append(item['embedding'])
            elif isinstance(response, list):
                embeddings = [item['embedding'] for item in response]

            logger.debug(f"Generated {len(embeddings)} embeddings (async)")
            return embeddings

        except Exception as e:
            logger.error(f"Failed to generate embeddings (async): {e}")
            raise
