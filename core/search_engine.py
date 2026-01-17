"""Search functionality for books."""

from typing import List
from models.book import Book
from utils.logger import setup_logger

logger = setup_logger(__name__)


class SearchEngine:
    """Simple search engine for books (Phase 1)."""

    def __init__(self):
        """Initialize search engine."""
        self.books: List[Book] = []
        logger.info("Search engine initialized")

    def index_books(self, books: List[Book]):
        """Index books for searching.

        Args:
            books: List of books to index
        """
        self.books = books
        logger.info(f"Indexed {len(books)} books")

    def search(self, query: str) -> List[Book]:
        """Search books by filename and metadata.

        Args:
            query: Search query

        Returns:
            List of matching books
        """
        if not query or not query.strip():
            return self.books

        query_lower = query.lower().strip()
        results = []

        for book in self.books:
            # Search in title
            if query_lower in book.title.lower():
                results.append(book)
                continue

            # Search in path
            if query_lower in str(book.path).lower():
                results.append(book)
                continue

            # Search in content preview
            if query_lower in book.content_preview.lower():
                results.append(book)
                continue

        logger.info(f"Search '{query}' found {len(results)} results")
        return results

    def filter_books(self, books: List[Book], query: str) -> List[Book]:
        """Filter a list of books by query.

        Args:
            books: List of books to filter
            query: Search query

        Returns:
            Filtered list of books
        """
        if not query or not query.strip():
            return books

        query_lower = query.lower().strip()
        return [
            book
            for book in books
            if query_lower in book.title.lower()
            or query_lower in str(book.path).lower()
            or query_lower in book.content_preview.lower()
        ]
