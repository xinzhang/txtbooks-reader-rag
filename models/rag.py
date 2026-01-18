"""Data models for RAG functionality."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path


@dataclass
class DocumentChunk:
    """Represents a chunk of text from a book."""

    chunk_id: str                    # Unique ID (book_id + chunk_index)
    book_id: str                     # Source book ID
    book_title: str                  # Source book title
    chapter: Optional[str]           # Chapter name/number (if detected)
    chunk_index: int                 # Position in book (0-based)
    text: str                        # Chunk content (~1000 chars)
    start_char: int                  # Start position in file
    end_char: int                    # End position in file
    embedding: Optional[List[float]] = None  # Vector embedding
    metadata: Dict[str, Any] = field(default_factory=dict)  # Additional metadata

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for ChromaDB."""
        return {
            "chunk_id": self.chunk_id,
            "book_id": self.book_id,
            "book_title": self.book_title,
            "chapter": self.chapter if self.chapter else "",  # Convert None to empty string
            "chunk_index": self.chunk_index,
            "text": self.text,
            "start_char": self.start_char,
            "end_char": self.end_char,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DocumentChunk":
        """Create from dictionary."""
        chapter = data.get("chapter")
        # Convert empty string back to None
        if chapter == "":
            chapter = None

        return cls(
            chunk_id=data["chunk_id"],
            book_id=data["book_id"],
            book_title=data["book_title"],
            chapter=chapter,
            chunk_index=data["chunk_index"],
            text=data["text"],
            start_char=data["start_char"],
            end_char=data["end_char"],
        )


@dataclass
class ChatMessage:
    """Represents a message in the chat."""

    role: str                        # "user" or "assistant"
    content: str                     # Message content
    timestamp: datetime = field(default_factory=datetime.now)
    sources: Optional[List[Dict[str, Any]]] = None  # Referenced chunks
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
            "sources": self.sources or [],
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ChatMessage":
        """Create from dictionary."""
        return cls(
            role=data["role"],
            content=data["content"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            sources=data.get("sources"),
            metadata=data.get("metadata", {}),
        )


@dataclass
class RetrievalResult:
    """Result from vector search."""

    chunk: DocumentChunk             # The retrieved chunk
    similarity: float                # Similarity score (0-1)
    distance: Optional[float] = None # Distance metric


@dataclass
class RAGConfig:
    """Configuration for RAG system."""

    # Embedding settings
    embedding_model: str = "text-embedding-3-small"  # OpenAI model
    embedding_dimension: int = 1536  # Dimension for text-embedding-3-small

    # Chunking settings
    chunk_size: int = 1000           # Target chunk size (characters)
    chunk_overlap: int = 100         # Overlap between chunks
    max_chunk_size: int = 2000       # Max size before splitting

    # Retrieval settings
    top_k: int = 5                   # Number of chunks to retrieve
    similarity_threshold: float = 0.3  # Minimum similarity score (lowered from 0.7, which was too strict)

    # LLM settings
    llm_model: str = "gpt-4o-mini"   # Model for chat
    temperature: float = 0.7         # Temperature for generation
    max_tokens: int = 1000          # Max tokens in response

    # Chat settings
    max_history: int = 10            # Max messages in history
    context_window: int = 5          # Max chunks in context

    # Storage
    vector_db_path: str = "./chroma_db"  # ChromaDB storage
    cache_dir: str = "./rag_cache"  # Embedding cache

    # API
    api_timeout: int = 30            # API timeout in seconds
    batch_size: int = 10            # Batch size for embeddings
