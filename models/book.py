"""Data models for books and folders."""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional


@dataclass
class Book:
    """Represents a book (txt file)."""

    id: str
    title: str
    path: Path
    size: int
    encoding: str
    created_at: datetime
    modified_at: datetime
    content_preview: str = ""
    metadata: dict = field(default_factory=dict)
    chapter_count: Optional[int] = None
    rag_imported: bool = False  # Whether RAG indexing has been done
    rag_imported_at: Optional[datetime] = None  # When RAG was imported

    def __post_init__(self):
        """Generate ID if not provided."""
        if not self.id:
            self.id = str(self.path)


@dataclass
class BookFolder:
    """Represents a folder containing books."""

    path: Path
    name: str
    subfolders: List["BookFolder"] = field(default_factory=list)
    books: List[Book] = field(default_factory=list)
    book_count: int = 0

    def __post_init__(self):
        """Calculate book count recursively."""
        self.book_count = len(self.books) + sum(
            folder.book_count for folder in self.subfolders
        )


@dataclass
class ReadingProgress:
    """Tracks reading progress for a book."""

    book_id: str
    last_position: int = 0  # Character position in file
    last_read_time: Optional[datetime] = None
    total_characters: int = 0
    percentage_complete: float = 0.0
    bookmarks: List[dict] = field(default_factory=list)  # List of {position, name, time}
