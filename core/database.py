"""SQLite database for tracking user behavior and reading progress."""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from models.book import ReadingProgress
from utils.logger import setup_logger

logger = setup_logger(__name__)


class Database:
    """SQLite database for storing application data."""

    def __init__(self, db_path: Path = Path("txtbook_reader.db")):
        """Initialize database connection.

        Args:
            db_path: Path to database file
        """
        self.db_path = db_path
        self.conn = None
        self.connect()
        self.create_tables()

    def connect(self):
        """Create database connection."""
        try:
            self.conn = sqlite3.connect(str(self.db_path))
            self.conn.row_factory = sqlite3.Row
            logger.info(f"Connected to database: {self.db_path}")
        except sqlite3.Error as e:
            logger.error(f"Failed to connect to database: {e}")
            raise

    def create_tables(self):
        """Create database tables."""
        cursor = self.conn.cursor()

        # Books table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS books (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                path TEXT UNIQUE NOT NULL,
                size INTEGER,
                encoding TEXT,
                created_at TIMESTAMP,
                modified_at TIMESTAMP,
                content_preview TEXT
            )
        """
        )

        # Reading progress table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS reading_progress (
                book_id TEXT PRIMARY KEY,
                last_position INTEGER DEFAULT 0,
                last_read_time TIMESTAMP,
                total_characters INTEGER DEFAULT 0,
                percentage_complete REAL DEFAULT 0.0,
                FOREIGN KEY (book_id) REFERENCES books (id)
            )
        """
        )

        # Bookmarks table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS bookmarks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id TEXT NOT NULL,
                position INTEGER NOT NULL,
                name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (book_id) REFERENCES books (id)
            )
        """
        )

        # Settings table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """
        )

        self.conn.commit()
        logger.info("Database tables created")

    def save_book(self, book) -> bool:
        """Save or update a book in the database.

        Args:
            book: Book instance

        Returns:
            True if successful
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO books
                (id, title, path, size, encoding, created_at, modified_at, content_preview)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    book.id,
                    book.title,
                    str(book.path),
                    book.size,
                    book.encoding,
                    book.created_at,
                    book.modified_at,
                    book.content_preview,
                ),
            )
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            logger.error(f"Failed to save book: {e}")
            return False

    def get_book(self, book_id: str) -> Optional[dict]:
        """Get a book by ID.

        Args:
            book_id: Book ID

        Returns:
            Book data or None
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT * FROM books WHERE id = ?", (book_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        except sqlite3.Error as e:
            logger.error(f"Failed to get book: {e}")
            return None

    def save_reading_progress(self, book_id: str, position: int, total_characters: int) -> bool:
        """Save reading progress for a book.

        Args:
            book_id: Book ID
            position: Current reading position (character count)
            total_characters: Total characters in book

        Returns:
            True if successful
        """
        try:
            percentage = (position / total_characters * 100) if total_characters > 0 else 0
            cursor = self.conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO reading_progress
                (book_id, last_position, last_read_time, total_characters, percentage_complete)
                VALUES (?, ?, ?, ?, ?)
            """,
                (book_id, position, datetime.now(), total_characters, percentage),
            )
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            logger.error(f"Failed to save reading progress: {e}")
            return False

    def get_reading_progress(self, book_id: str) -> Optional[ReadingProgress]:
        """Get reading progress for a book.

        Args:
            book_id: Book ID

        Returns:
            ReadingProgress instance or None
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT * FROM reading_progress WHERE book_id = ?", (book_id,))
            row = cursor.fetchone()

            if row:
                # Get bookmarks for this book
                cursor.execute(
                    "SELECT position, name, created_at FROM bookmarks WHERE book_id = ? ORDER BY created_at",
                    (book_id,),
                )
                bookmarks = [dict(row) for row in cursor.fetchall()]

                return ReadingProgress(
                    book_id=row["book_id"],
                    last_position=row["last_position"],
                    last_read_time=datetime.fromisoformat(row["last_read_time"])
                    if row["last_read_time"]
                    else None,
                    total_characters=row["total_characters"],
                    percentage_complete=row["percentage_complete"],
                    bookmarks=bookmarks,
                )
            return None
        except sqlite3.Error as e:
            logger.error(f"Failed to get reading progress: {e}")
            return None

    def add_bookmark(self, book_id: str, position: int, name: str = "") -> bool:
        """Add a bookmark for a book.

        Args:
            book_id: Book ID
            position: Character position in book
            name: Optional bookmark name

        Returns:
            True if successful
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                "INSERT INTO bookmarks (book_id, position, name) VALUES (?, ?, ?)",
                (book_id, position, name),
            )
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            logger.error(f"Failed to add bookmark: {e}")
            return False

    def get_recent_books(self, limit: int = 10) -> List[dict]:
        """Get recently read books.

        Args:
            limit: Maximum number of books to return

        Returns:
            List of book data
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                """
                SELECT b.*, rp.last_read_time, rp.percentage_complete
                FROM books b
                LEFT JOIN reading_progress rp ON b.id = rp.book_id
                WHERE rp.last_read_time IS NOT NULL
                ORDER BY rp.last_read_time DESC
                LIMIT ?
            """,
                (limit,),
            )
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"Failed to get recent books: {e}")
            return []

    def save_setting(self, key: str, value: str) -> bool:
        """Save a setting value.

        Args:
            key: Setting key
            value: Setting value (will be stored as string)

        Returns:
            True if successful
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO settings (key, value, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
                """,
                (key, str(value)),
            )
            self.conn.commit()
            logger.debug(f"Saved setting: {key} = {value}")
            return True
        except sqlite3.Error as e:
            logger.error(f"Failed to save setting: {e}")
            return False

    def get_setting(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Get a setting value.

        Args:
            key: Setting key
            default: Default value if key doesn't exist

        Returns:
            Setting value or default
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
            row = cursor.fetchone()
            return row["value"] if row else default
        except sqlite3.Error as e:
            logger.error(f"Failed to get setting: {e}")
            return default

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")
