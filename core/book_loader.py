"""Book loading functionality with background threading."""

from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QThread, pyqtSignal, QObject

from models.book import Book
from core.encoding_detector import EncodingDetector
from utils.logger import setup_logger

logger = setup_logger(__name__)


class BookLoadWorker(QThread):
    """Worker thread for loading books."""

    progress = pyqtSignal(int)  # Progress percentage
    finished = pyqtSignal(str, str)  # content, encoding
    error = pyqtSignal(str)  # error message

    def __init__(self, book: Book, start_position: int = 0):
        """Initialize book loader.

        Args:
            book: Book to load
            start_position: Character position to start reading from
        """
        super().__init__()
        self.book = book
        self.start_position = start_position
        self.encoding_detector = EncodingDetector()
        self.chunk_size = 102400  # 100KB chunks

    def run(self):
        """Load book content in background thread."""
        try:
            logger.info(f"Loading book: {self.book.title}")

            # Detect encoding
            encoding = self.book.encoding or self.encoding_detector.detect(self.book.path)

            # Read file content
            with open(self.book.path, "r", encoding=encoding, errors="ignore") as f:
                # Seek to start position if specified
                if self.start_position > 0:
                    f.seek(self.start_position)
                    content = f.read()
                else:
                    content = f.read()

            logger.info(f"Loaded {len(content)} characters from {self.book.title}")
            self.finished.emit(content, encoding)

        except Exception as e:
            logger.error(f"Failed to load book {self.book.title}: {e}")
            self.error.emit(f"Failed to load book: {str(e)}")


class BookLoader(QObject):
    """Manages book loading operations."""

    def __init__(self):
        """Initialize book loader."""
        super().__init__()
        self.current_worker: Optional[BookLoadWorker] = None

    def load_book(self, book: Book, start_position: int = 0) -> BookLoadWorker:
        """Load a book in a background thread.

        Args:
            book: Book to load
            start_position: Character position to start from

        Returns:
            BookLoadWorker instance
        """
        logger.info(f"Starting load for: {book.title}")
        self.current_worker = BookLoadWorker(book, start_position)
        return self.current_worker

    def cancel(self):
        """Cancel current loading operation."""
        if self.current_worker and self.current_worker.isRunning():
            self.current_worker.terminate()
            self.current_worker.wait()
            logger.info("Book loading cancelled")
