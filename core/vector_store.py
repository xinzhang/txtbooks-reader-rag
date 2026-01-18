"""Vector store using ChromaDB for semantic search."""

from typing import List, Optional
from pathlib import Path
import chromadb
from chromadb.config import Settings

from models.rag import DocumentChunk, RetrievalResult, RAGConfig
from core.embeddings import EmbeddingService
from utils.logger import setup_logger

logger = setup_logger(__name__)


class VectorStore:
    """Vector database for storing and searching document chunks."""

    def __init__(self, config: RAGConfig = None):
        """Initialize vector store.

        Args:
            config: RAG configuration
        """
        self.config = config or RAGConfig()

        # Initialize embedding service
        self.embedding_service = EmbeddingService(self.config)

        # Initialize ChromaDB client
        self.persist_dir = Path(self.config.vector_db_path)
        self.persist_dir.mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=Settings(
                anonymized_telemetry=False,  # Disable telemetry
                allow_reset=True,
            )
        )

        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name="book_chunks",
            metadata={"description": "Book chunks for RAG"}
        )

        logger.info(f"Initialized vector store at: {self.persist_dir}")
        logger.info(f"Collection count: {self.collection.count()}")

    def index_book(self, book_id: str, book_title: str, chunks: List[DocumentChunk]) -> bool:
        """
        Index book chunks with embeddings.

        Args:
            book_id: Book ID
            book_title: Book title
            chunks: List of DocumentChunk objects

        Returns:
            True if successful
        """
        try:
            logger.info(f"Indexing {len(chunks)} chunks for book: {book_title}")

            # Prepare batch data
            ids = []
            documents = []
            metadatas = []

            for chunk in chunks:
                # Update chunk IDs
                chunk.chunk_id = f"{book_id}_chunk_{chunk.chunk_index}"
                chunk.book_id = book_id
                chunk.book_title = book_title

                ids.append(chunk.chunk_id)
                documents.append(chunk.text)
                metadatas.append(chunk.to_dict())

            # Generate embeddings in batches
            batch_size = self.config.batch_size
            all_embeddings = []

            for i in range(0, len(documents), batch_size):
                batch = documents[i:i + batch_size]
                logger.debug(f"Embedding batch {i//batch_size + 1}/{(len(documents) + batch_size - 1)//batch_size}")
                embeddings = self.embedding_service.embed_texts(batch)
                all_embeddings.extend(embeddings)

            # Add to collection
            self.collection.add(
                ids=ids,
                documents=documents,
                metadatas=metadatas,
                embeddings=all_embeddings,
            )

            logger.info(f"Successfully indexed {len(chunks)} chunks")
            return True

        except Exception as e:
            logger.error(f"Failed to index book {book_title}: {e}")
            return False

    def search(
        self,
        book_id: str,
        query: str,
        top_k: int = None,
        threshold: float = None
    ) -> List[RetrievalResult]:
        """
        Search for relevant chunks.

        Args:
            book_id: Book ID to search within
            query: Search query
            top_k: Number of results to return
            threshold: Minimum similarity threshold

        Returns:
            List of RetrievalResult objects
        """
        try:
            top_k = top_k or self.config.top_k
            threshold = threshold or self.config.similarity_threshold

            logger.debug(f"Searching for: {query} (top_k={top_k}, threshold={threshold})")
            logger.debug(f"Book ID: {book_id}")

            # Generate query embedding
            query_embedding = self.embedding_service.embed_query(query)
            logger.debug(f"Query embedding generated: {len(query_embedding)} dimensions")

            # Search in ChromaDB
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k * 2,  # Get more results, then filter
                where={"book_id": book_id}  # Only search within this book
            )

            logger.debug(f"Raw results: {len(results['ids'][0]) if results['ids'] else 0} chunks found")

            # Process results
            retrieval_results = []

            if results['ids'] and results['ids'][0]:
                for idx, chunk_id in enumerate(results['ids'][0]):
                    distance = results['distances'][0][idx]

                    # Convert distance to similarity (ChromaDB uses L2 distance)
                    # L2 distance: lower is better, convert to cosine-like similarity
                    similarity = 1 / (1 + distance)

                    logger.debug(f"Chunk {idx}: distance={distance:.4f}, similarity={similarity:.4f}")

                    # Filter by threshold
                    if similarity < threshold:
                        logger.debug(f"  -> Filtered out (below threshold {threshold})")
                        continue

                    # Get metadata
                    metadata = results['metadatas'][0][idx]
                    document = results['documents'][0][idx]

                    # Create DocumentChunk
                    chunk = DocumentChunk.from_dict(metadata)
                    chunk.text = document

                    # Create retrieval result
                    result = RetrievalResult(
                        chunk=chunk,
                        similarity=similarity,
                        distance=distance
                    )
                    retrieval_results.append(result)

                    # Stop if we have enough results
                    if len(retrieval_results) >= top_k:
                        break

            logger.info(f"Found {len(retrieval_results)} relevant chunks")
            return retrieval_results

        except Exception as e:
            logger.error(f"Failed to search: {e}")
            return []

    def delete_book(self, book_id: str) -> bool:
        """
        Delete all chunks for a book.

        Args:
            book_id: Book ID to delete

        Returns:
            True if successful
        """
        try:
            # Get all chunks for this book
            results = self.collection.get(
                where={"book_id": book_id}
            )

            if results['ids']:
                # Delete all chunks
                self.collection.delete(
                    where={"book_id": book_id}
                )
                logger.info(f"Deleted {len(results['ids'])} chunks for book: {book_id}")
            else:
                logger.warning(f"No chunks found for book: {book_id}")

            return True

        except Exception as e:
            logger.error(f"Failed to delete book {book_id}: {e}")
            return False

    def get_book_stats(self, book_id: str) -> dict:
        """
        Get statistics for a book.

        Args:
            book_id: Book ID

        Returns:
            Dictionary with stats
        """
        try:
            results = self.collection.get(
                where={"book_id": book_id}
            )

            if results['ids']:
                return {
                    "chunk_count": len(results['ids']),
                    "total_chars": sum(len(doc) for doc in results.get('documents', [])),
                }
            else:
                return {"chunk_count": 0, "total_chars": 0}

        except Exception as e:
            logger.error(f"Failed to get stats for book {book_id}: {e}")
            return {"chunk_count": 0, "total_chars": 0}
