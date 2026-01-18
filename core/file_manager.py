"""File management and scanning functionality."""

import re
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

            # Detect chapter count from first 100 lines
            chapter_count = self._detect_chapters(file_path, encoding)

            # Create book (don't load RAG status here due to threading)
            book = Book(
                id=str(file_path),
                title=file_path.stem,  # Filename without extension
                path=file_path,
                size=size,
                encoding=encoding,
                created_at=created_at,
                modified_at=modified_at,
                content_preview=preview,
                chapter_count=chapter_count,
            )

            # Note: RAG status loaded during display, not during file scanning
            # to avoid threading issues with SQLite
            logger.debug(f"Created book: {book.title} (chapters: {chapter_count})")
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

    def _detect_chapters(self, file_path: Path, encoding: str, max_lines: int = 100) -> Optional[int]:
        """Detect chapter count from the first N lines of a file.

        Looks for patterns like "章節數：120" or "章节数：120" in the file.

        Args:
            file_path: Path to file
            encoding: File encoding
            max_lines: Maximum number of lines to check

        Returns:
            Chapter count as integer, or None if not found
        """
        try:
            with open(file_path, "r", encoding=encoding, errors="ignore") as f:
                # Read first max_lines lines
                lines = []
                for i, line in enumerate(f):
                    if i >= max_lines:
                        break
                    lines.append(line.strip())

                # Join lines and search for chapter count pattern
                content = "\n".join(lines)

                # Pattern: "章節數" or "章芽数" followed by optional spaces and colon,
                # then optional spaces, then digits
                patterns = [
                    r"章節數\s*[:：]\s*(\d+)",  # Traditional Chinese
                    r"章节数\s*[:：]\s*(\d+)",  # Simplified Chinese
                ]

                for pattern in patterns:
                    match = re.search(pattern, content)
                    if match:
                        chapter_count = int(match.group(1))
                        logger.info(f"Detected {chapter_count} chapters in {file_path.name}")
                        return chapter_count

                logger.debug(f"No chapter count detected in {file_path.name}")
                return None

        except Exception as e:
            logger.debug(f"Failed to detect chapters in {file_path}: {e}")
            return None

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
