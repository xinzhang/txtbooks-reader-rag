"""Book reader panel component."""

from typing import Optional

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QStatusBar,
    QMessageBox,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QTextCursor

from models.book import Book
from core.book_loader import BookLoader, BookLoadWorker
from core.database import Database
from utils.logger import setup_logger

logger = setup_logger(__name__)


class BookReader(QWidget):
    """Book reader panel component."""

    def __init__(self, database: Database):
        """Initialize book reader.

        Args:
            database: Database instance
        """
        super().__init__()
        self.database = database
        self.current_book: Optional[Book] = None
        self.current_content = ""
        self.book_loader = BookLoader()
        self.load_worker: Optional[BookLoadWorker] = None
        self.is_dark_mode = False
        self.font_size = 16
        self.font_family = "PingFang SC"
        self.line_spacing = 12  # Default value

        self.setup_ui()

    def setup_ui(self):
        """Set up UI components."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        # Header with book info
        self.header = QLabel("📖 Select a book to read")
        self.header.setStyleSheet(
            f"font-size: 18px; font-weight: bold; padding: 8px;"
        )
        self.header.setWordWrap(True)
        layout.addWidget(self.header)

        # Metadata bar
        self.metadata_bar = QLabel("")
        self.metadata_bar.setStyleSheet("font-size: 12px; color: #666; padding: 4px;")
        layout.addWidget(self.metadata_bar)

        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        self.font_increase_btn = QPushButton("+A")
        self.font_increase_btn.setToolTip("Increase font size")
        self.font_increase_btn.clicked.connect(self.increase_font_size)

        self.font_decrease_btn = QPushButton("-A")
        self.font_decrease_btn.setToolTip("Decrease font size")
        self.font_decrease_btn.clicked.connect(self.decrease_font_size)

        self.theme_btn = QPushButton("🌓")
        self.theme_btn.setToolTip("Toggle dark/light mode")
        self.theme_btn.clicked.connect(self.toggle_theme)

        self.line_spacing_increase_btn = QPushButton("+∥")
        self.line_spacing_increase_btn.setToolTip("Increase line spacing")
        self.line_spacing_increase_btn.setFixedWidth(50)
        self.line_spacing_increase_btn.clicked.connect(self.increase_line_spacing)

        self.line_spacing_decrease_btn = QPushButton("-∥")
        self.line_spacing_decrease_btn.setToolTip("Decrease line spacing")
        self.line_spacing_decrease_btn.setFixedWidth(50)
        self.line_spacing_decrease_btn.clicked.connect(self.decrease_line_spacing)

        toolbar.addWidget(self.font_increase_btn)
        toolbar.addWidget(self.font_decrease_btn)
        toolbar.addWidget(self.line_spacing_increase_btn)
        toolbar.addWidget(self.line_spacing_decrease_btn)
        toolbar.addWidget(self.theme_btn)
        toolbar.addStretch()
        layout.addLayout(toolbar)

        # Text display area
        self.text_display = QTextEdit()
        self.text_display.setReadOnly(True)
        self.text_display.setFont(QFont(self.font_family, self.font_size))
        self.text_display.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)
        self.update_text_display_style()
        # Track scroll position
        self.text_display.verticalScrollBar().valueChanged.connect(
            self.on_scroll_position_changed
        )
        layout.addWidget(self.text_display)

        # Status bar
        self.status_bar = QStatusBar()
        self.status_bar.showMessage("Ready")
        layout.addWidget(self.status_bar)

    def load_book(self, book: Book, start_position: int = 0):
        """Load and display a book.

        Args:
            book: Book to load
            start_position: Character position to start from
        """
        self.current_book = book
        self.header.setText(f"📖 {book.title}")
        self.metadata_bar.setText(
            f"{self.format_size(book.size)} | {book.encoding.upper()} | "
            f"{book.modified_at.strftime('%Y-%m-%d')}"
        )
        self.status_bar.showMessage("Loading...")

        # Cancel any existing worker
        if self.load_worker and self.load_worker.isRunning():
            self.load_worker.terminate()
            self.load_worker.wait()

        # Check if this book has saved preferences
        prefs = self.database.get_book_preferences(book.id)
        if prefs:
            # Restore saved preferences
            self.font_size = prefs.get("font_size", 16)
            self.line_spacing = prefs.get("line_spacing", 12)
            start_position = prefs.get("last_position", 0)
            logger.info(f"Restored preferences for {book.title}: font={self.font_size}, spacing={self.line_spacing}, pos={start_position}")
        else:
            # Reset to defaults for new book or no saved prefs
            self.font_size = 16
            self.line_spacing = 12
            logger.info(f"Using defaults for {book.title}: font=16, spacing=12")

        # Update UI with current settings
        self.update_font()

        # Load in background thread
        self.load_worker = self.book_loader.load_book(book, start_position)
        self.load_worker.finished.connect(self.on_book_loaded)
        self.load_worker.error.connect(self.on_book_load_error)
        self.load_worker.progress.connect(self.on_load_progress)
        self.load_worker.finished.connect(self._cleanup_worker)
        self.load_worker.error.connect(self._cleanup_worker)
        self.load_worker.start()

    def _cleanup_worker(self):
        """Clean up worker thread after completion."""
        if self.load_worker:
            self.load_worker.wait()
            self.load_worker = None

    def on_book_loaded(self, content: str, encoding: str):
        """Handle book load completion.

        Args:
            content: Book content
            encoding: Detected encoding
        """
        self.current_content = content
        self.text_display.setPlainText(content)

        # Apply line spacing after content is loaded
        self.update_text_display_style()

        # Update status
        total_chars = len(content)
        self.status_bar.showMessage(
            f"Loaded {total_chars:,} characters | Encoding: {encoding.upper()}"
        )

        # Restore reading progress
        if self.current_book:
            progress = self.database.get_reading_progress(self.current_book.id)
            if progress and progress.last_position > 0:
                self.scroll_to_position(progress.last_position)
                self.status_bar.showMessage(
                    f"Resumed from {progress.percentage_complete:.1f}% | "
                    f"{progress.last_position:,} / {total_chars:,} characters"
                )

        logger.info(f"Book loaded: {self.current_book.title if self.current_book else 'Unknown'}")

    def on_book_load_error(self, error_msg: str):
        """Handle book load error.

        Args:
            error_msg: Error message
        """
        QMessageBox.critical(self, "Load Error", f"Failed to load book:\n{error_msg}")
        self.status_bar.showMessage("Load failed")
        logger.error(f"Book load error: {error_msg}")

    def on_load_progress(self, progress: int):
        """Handle load progress.

        Args:
            progress: Progress percentage
        """
        self.status_bar.showMessage(f"Loading... {progress}%")

    def on_scroll_position_changed(self, position: int):
        """Handle scroll position change.

        Args:
            position: New scroll position
        """
        # Save reading progress with preferences
        if self.current_book and self.current_content:
            # Calculate approximate character position from scroll position
            scrollbar = self.text_display.verticalScrollBar()
            total = scrollbar.maximum()
            percentage = position / total if total > 0 else 0
            char_position = int(len(self.current_content) * percentage)

            # Save with preferences (font size, line spacing)
            self.database.save_book_preferences(
                self.current_book.id,
                self.font_size,
                self.line_spacing,
                char_position,
                len(self.current_content)
            )

    def scroll_to_position(self, position: int):
        """Scroll to character position.

        Args:
            position: Character position
        """
        if not self.current_content:
            return

        # Calculate scroll percentage
        percentage = position / len(self.current_content) if len(self.current_content) > 0 else 0
        scrollbar = self.text_display.verticalScrollBar()
        scroll_position = int(scrollbar.maximum() * percentage)
        scrollbar.setValue(scroll_position)

    def increase_font_size(self):
        """Increase font size."""
        if self.font_size < 32:
            self.font_size += 2
            self.update_font()

    def decrease_font_size(self):
        """Decrease font size."""
        if self.font_size > 10:
            self.font_size -= 2
            self.update_font()

    def update_font(self):
        """Update text display font."""
        font = QFont(self.font_family, self.font_size)
        self.text_display.setFont(font)
        self.status_bar.showMessage(f"Font size: {self.font_size}px", 2000)

    def increase_line_spacing(self):
        """Increase line spacing."""
        if self.line_spacing < 20:
            self.line_spacing += 1
            self.update_text_display_style()
            self.status_bar.showMessage(f"Line spacing: {self.line_spacing}", 2000)

    def decrease_line_spacing(self):
        """Decrease line spacing."""
        if self.line_spacing > 10:
            self.line_spacing -= 1
            self.update_text_display_style()
            self.status_bar.showMessage(f"Line spacing: {self.line_spacing}", 2000)

    def update_text_display_style(self):
        """Update text display style based on current settings."""
        if self.is_dark_mode:
            bg_color = "#1E1E1E"
            text_color = "#E0E0E0"
            border_color = "#3E3E42"
        else:
            bg_color = "#FFFFFF"
            text_color = "#333333"
            border_color = "#E0E0E0"

        # Set line height using blocks (line-height CSS doesn't work well in QTextEdit)
        self.text_display.setStyleSheet(
            f"""
            QTextEdit {{
                padding: 20px;
                background-color: {bg_color};
                color: {text_color};
                border: 1px solid {border_color};
            }}
        """
        )

        # Save current scroll position
        scrollbar = self.text_display.verticalScrollBar()
        current_scroll_pos = scrollbar.value()

        # Use QTextBlockFormat for line spacing
        cursor = self.text_display.textCursor()
        format = cursor.blockFormat()
        format.setLineHeight(self.line_spacing * 10, 1)  # Proportional spacing
        cursor.select(QTextCursor.SelectionType.Document)
        cursor.mergeBlockFormat(format)
        cursor.clearSelection()
        self.text_display.setTextCursor(cursor)

        # Restore scroll position
        scrollbar.setValue(current_scroll_pos)

    def toggle_theme(self):
        """Toggle between dark and light mode."""
        self.is_dark_mode = not self.is_dark_mode
        self.apply_theme()
        theme_name = "Dark" if self.is_dark_mode else "Light"
        self.status_bar.showMessage(f"{theme_name} mode enabled", 2000)

    def apply_theme(self):
        """Apply current theme."""
        self.update_text_display_style()

    def format_size(self, size_bytes: int) -> str:
        """Format file size in human-readable format.

        Args:
            size_bytes: Size in bytes

        Returns:
            Formatted size string
        """
        for unit in ["B", "KB", "MB", "GB"]:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"
