"""File management and scanning functionality."""

from pathlib import Path
from typing import List, Optional
from datetime import datetime

from models.book import Book, BookFolder
from core.encoding_detector import EncodingDetector
from core.database import Database
from utils.logger import setup_logger

logger = setup_logger(__name__)


class FileManager:
    """Manages file scanning and book import."""

    def __init__(self, database: Database):
        """Initialize file manager.

        Args:
            database: Database instance for storing book data
        """
        self.database = database
        self.encoding_detector = EncodingDetector()
        self.supported_extensions = {".txt"}
        self._cancelled = False  # Cancellation flag

    def cancel_scan(self):
        """Cancel the current scan operation."""
        self._cancelled = True
        logger.info("Scan cancellation requested")

    def reset_cancel(self):
        """Reset cancellation flag for next scan."""
        self._cancelled = False

    def scan_directory(self, path: Path, recursive: bool = True) -> BookFolder:
        """Scan directory and create folder structure.

        Args:
            path: Root directory path
            recursive: Whether to scan subdirectories

        Returns:
            BookFolder instance with all books
        """
        self._cancelled = False  # Reset cancellation flag
        logger.info(f"Scanning directory: {path}")

        if not path.exists() or not path.is_dir():
            logger.error(f"Invalid directory: {path}")
            raise ValueError(f"Not a valid directory: {path}")

        return self._scan_folder(path, recursive)

    def _scan_folder(self, folder_path: Path, recursive: bool) -> BookFolder:
        """Recursively scan a folder.

        Args:
            folder_path: Path to folder
            recursive: Whether to scan subfolders

        Returns:
            BookFolder instance
        """
        folder = BookFolder(path=folder_path, name=folder_path.name)

        # Check for cancellation
        if self._cancelled:
            logger.info("Scan cancelled by user")
            return folder

        try:
            # Scan for files and directories
            for item in sorted(folder_path.iterdir()):
                # Check for cancellation before each item
                if self._cancelled:
                    logger.info("Scan cancelled by user")
                    return folder

                if item.is_file() and item.suffix.lower() in self.supported_extensions:
                    # Create book from file
                    book = self._create_book_from_file(item)
                    if book:
                        folder.books.append(book)
                        # Note: Database save removed to avoid threading issues
                        # Books will be saved when needed (e.g., when opened)

                elif item.is_dir() and recursive:
                    # Skip hidden directories
                    if not item.name.startswith("."):
                        subfolder = self._scan_folder(item, recursive)
                        # Always add subfolder (even if empty), so users can see structure
                        folder.subfolders.append(subfolder)

        except PermissionError as e:
            logger.warning(f"Permission denied: {folder_path}")
        except Exception as e:
            logger.error(f"Error scanning folder {folder_path}: {e}")

        logger.info(
            f"Scanned {folder.name}: {len(folder.books)} books, "
            f"{len(folder.subfolders)} subfolders"
        )
        return folder

    def _create_book_from_file(self, file_path: Path) -> Optional[Book]:
        """Create a Book instance from a file.

        Args:
            file_path: Path to txt file

        Returns:
            Book instance or None if creation fails
        """
        try:
            # Get file stats
            stat = file_path.stat()
            size = stat.st_size
            created_at = datetime.fromtimestamp(stat.st_ctime)
            modified_at = datetime.fromtimestamp(stat.st_mtime)

            # Detect encoding
            encoding = self.encoding_detector.detect(file_path)

            # Generate content preview (first 500 chars)
            preview = self._get_content_preview(file_path, encoding)

            # Create book
            book = Book(
                id=str(file_path),
                title=file_path.stem,  # Filename without extension
                path=file_path,
                size=size,
                encoding=encoding,
                created_at=created_at,
                modified_at=modified_at,
                content_preview=preview,
            )

            # Note: Database save removed to avoid threading issues
            # Books will be saved when needed (e.g., when opened)
            logger.debug(f"Created book: {book.title}")
            return book

        except Exception as e:
            logger.error(f"Failed to create book from {file_path}: {e}")
            return None

    def _get_content_preview(self, file_path: Path, encoding: str, max_length: int = 500) -> str:
        """Get content preview from file.

        Args:
            file_path: Path to file
            encoding: File encoding
            max_length: Maximum characters to read

        Returns:
            Content preview string
        """
        try:
            with open(file_path, "r", encoding=encoding, errors="ignore") as f:
                content = f.read(max_length)
                return content.strip()
        except Exception as e:
            logger.debug(f"Failed to read preview from {file_path}: {e}")
            return ""

    def import_folder(self, path: Path, recursive: bool = True) -> BookFolder:
        """Import a folder and return the folder structure.

        Args:
            path: Path to import
            recursive: Scan subdirectories

        Returns:
            BookFolder with all imported books
        """
        logger.info(f"Importing folder: {path}")
        folder = self.scan_directory(path, recursive)
        logger.info(f"Import complete: {folder.book_count} books")
        return folder

    def get_all_books(self, folder: BookFolder) -> List[Book]:
        """Get all books from a folder recursively.

        Args:
            folder: BookFolder instance

        Returns:
            List of all books
        """
        books = list(folder.books)
        for subfolder in folder.subfolders:
            books.extend(self.get_all_books(subfolder))
        return books
