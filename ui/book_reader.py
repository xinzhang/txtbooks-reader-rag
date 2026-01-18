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

    rag_import_complete = pyqtSignal(str)  # book_id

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

        # RAG buttons (right side)
        self.rag_generate_btn = QPushButton("📖 RAG Import")
        self.rag_generate_btn.setToolTip("Index this book for RAG chat")
        self.rag_generate_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 5px 10px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        self.rag_generate_btn.setEnabled(False)
        self.rag_generate_btn.clicked.connect(self.generate_rag_index)

        self.open_chat_btn = QPushButton("💬 Open Chat")
        self.open_chat_btn.setToolTip("Open chat panel to ask questions")
        self.open_chat_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                padding: 5px 10px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #0b7dda;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        self.open_chat_btn.setEnabled(False)
        self.open_chat_btn.clicked.connect(self.open_chat_panel)

        toolbar.addWidget(self.rag_generate_btn)
        toolbar.addWidget(self.open_chat_btn)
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

        # Enable RAG buttons when a book is loaded
        self.rag_generate_btn.setEnabled(True)
        self.open_chat_btn.setEnabled(True)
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

    def generate_rag_index(self):
        """Import and index current book for RAG."""
        if not self.current_book or not self.current_content:
            QMessageBox.warning(self, "No Book", "Please load a book first.")
            return

        # Check for OpenAI API key
        import os
        if not os.getenv("OPENAI_API_KEY"):
            QMessageBox.warning(
                self,
                "API Key Missing",
                "OPENAI_API_KEY not found in environment.\n\n"
                "Please set it before using RAG features:\n"
                "export OPENAI_API_KEY='your-key-here'"
            )
            return

        try:
            from core.rag_chunker import RAGChunker
            from core.vector_store import VectorStore
            from models.rag import RAGConfig
            import time

            # Show progress dialog
            from PyQt6.QtWidgets import QProgressDialog
            progress = QProgressDialog(
                f"Importing {self.current_book.title} for RAG...",
                "Cancel",
                0,
                100,
                self
            )
            progress.setWindowTitle("RAG Import")
            progress.setWindowModality(Qt.WindowModality.WindowModal)
            progress.show()

            progress.setValue(10)
            progress.setLabelText(f"Chunking {self.current_book.title}...")

            # Step 1: Chunk the content
            config = RAGConfig()
            chunker = RAGChunker(config)
            chunks = chunker.chunk_book(self.current_book, self.current_content)

            progress.setValue(40)
            progress.setLabelText(f"Created {len(chunks)} chunks. Generating embeddings...")

            # Step 2: Initialize vector store
            vector_store = VectorStore(config)

            progress.setValue(50)
            progress.setLabelText("Indexing chunks in vector database...")

            # Step 3: Index chunks
            start_time = time.time()
            success = vector_store.index_book(
                self.current_book.id,
                self.current_book.title,
                chunks
            )
            elapsed = time.time() - start_time

            progress.setValue(100)

            if success:
                stats = vector_store.get_book_stats(self.current_book.id)

                # Mark book as RAG imported in database
                self.database.mark_rag_imported(self.current_book.id)

                QMessageBox.information(
                    self,
                    "RAG Import Complete",
                    f"Successfully imported {self.current_book.title}!\n\n"
                    f"Chunks: {stats['chunk_count']}\n"
                    f"Characters: {stats['total_chars']:,}\n"
                    f"Time: {elapsed:.1f} seconds\n\n"
                    f"You can now chat with this book!"
                )

                # Emit signal AFTER dialog is closed so UI refresh is visible
                self.current_book.rag_imported = True
                self.rag_import_complete.emit(self.current_book.id)

                logger.info(f"RAG import complete: {stats['chunk_count']} chunks in {elapsed:.1f}s")
            else:
                QMessageBox.critical(
                    self,
                    "Import Failed",
                    "Failed to import book. Check logs for details."
                )

            progress.close()

        except ImportError as e:
            QMessageBox.critical(
                self,
                "Missing Dependencies",
                f"RAG dependencies not installed:\n{str(e)}\n\n"
                "Run: pip install chromadb litellm jieba"
            )
        except Exception as e:
            logger.error(f"RAG import error: {e}")
            QMessageBox.critical(
                self,
                "Import Error",
                f"Failed to import book:\n{str(e)}"
            )

    def open_chat_panel(self):
        """Open chat panel for Q&A."""
        if not self.current_book:
            QMessageBox.warning(self, "No Book", "Please load a book first.")
            return

        # Check if book is indexed
        try:
            from core.vector_store import VectorStore
            from models.rag import RAGConfig

            config = RAGConfig()
            vector_store = VectorStore(config)
            stats = vector_store.get_book_stats(self.current_book.id)

            if stats['chunk_count'] == 0:
                reply = QMessageBox.question(
                    self,
                    "Book Not Imported",
                    f"This book hasn't been imported for RAG yet.\n\n"
                    f"Do you want to import it now?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply == QMessageBox.StandardButton.Yes:
                    self.generate_rag_index()
                return

            # TODO: Open chat panel (will be implemented in Phase 2)
            QMessageBox.information(
                self,
                "Chat Coming Soon",
                f"Chat panel for {self.current_book.title} will be available in Phase 2!\n\n"
                f"The book has {stats['chunk_count']} indexed chunks ready for chat."
            )

        except ImportError:
            QMessageBox.critical(
                self,
                "Missing Dependencies",
                "RAG dependencies not installed.\n\n"
                "Run: pip install chromadb litellm jieba"
            )
        except Exception as e:
            logger.error(f"Failed to open chat: {e}")
            QMessageBox.critical(
                self,
                "Error",
                f"Failed to open chat:\n{str(e)}"
            )

