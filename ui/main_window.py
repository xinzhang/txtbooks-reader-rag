"""Main application window."""

from pathlib import Path

from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QSplitter,
    QFileDialog,
    QMessageBox,
    QDockWidget,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QIcon

from models.book import Book
from core.file_manager import FileManager
from core.database import Database
from ui.file_explorer import FileExplorer
from ui.book_reader import BookReader
from ui.chat_panel import ChatPanel
from utils.logger import setup_logger

logger = setup_logger(__name__)


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        """Initialize main window."""
        super().__init__()
        self.database = None
        self.file_manager = None
        self.chat_panel = None  # Will be created when needed

        self.setup_database()
        self.setup_ui()
        self.create_menu_bar()
        self.setup_connections()

        logger.info("Main window initialized")

    def setup_database(self):
        """Set up database connection."""
        try:
            self.database = Database()
            self.file_manager = FileManager(self.database)
        except Exception as e:
            logger.error(f"Failed to setup database: {e}")
            QMessageBox.critical(None, "Database Error", f"Failed to initialize database:\n{e}")

    def setup_ui(self):
        """Set up UI components."""
        self.setWindowTitle("TxtBook Reader - Chinese Book Reader")
        self.setGeometry(100, 100, 1200, 800)
        self.setMinimumSize(800, 600)

        # Create central widget
        central = QWidget()
        self.setCentralWidget(central)

        # Create splitter for resizable panels
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Create panels
        self.file_explorer = FileExplorer(self.file_manager, self.database)
        self.book_reader = BookReader(self.database)

        # Add to splitter
        splitter.addWidget(self.file_explorer)
        splitter.addWidget(self.book_reader)
        splitter.setSizes([280, 920])  # Initial sizes
        splitter.setChildrenCollapsible(False)

        # Set layout
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(splitter)

        logger.info("UI setup complete")

    def create_menu_bar(self):
        """Create menu bar."""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("File")

        import_action = QAction("Import Folder...", self)
        import_action.setShortcut("Cmd+Shift+I")
        import_action.triggered.connect(self.file_explorer.import_folder)
        file_menu.addAction(import_action)

        file_menu.addSeparator()

        exit_action = QAction("Exit", self)
        exit_action.setShortcut("Cmd+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # View menu
        view_menu = menubar.addMenu("View")

        theme_action = QAction("Toggle Dark Mode", self)
        theme_action.setShortcut("Cmd+Shift+D")
        theme_action.triggered.connect(self.book_reader.toggle_theme)
        view_menu.addAction(theme_action)

        # Help menu
        help_menu = menubar.addMenu("Help")

        about_action = QAction("About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

    def setup_connections(self):
        """Set up signal connections."""
        # Connect file explorer book selection to reader
        self.file_explorer.book_selected.connect(self.on_book_selected)
        # Connect RAG import complete to refresh file explorer
        self.book_reader.rag_import_complete.connect(self.on_rag_import_complete)
        # Connect chat panel open request
        self.book_reader.open_chat_requested.connect(self.open_chat_panel)
        # Connect library import to clear current state
        self.file_explorer.library_imported.connect(self.on_library_imported)

    def on_book_selected(self, book: Book):
        """Handle book selection.

        Args:
            book: Selected book
        """
        logger.info(f"Book selected: {book.title}")
        self.book_reader.load_book(book)

    def on_rag_import_complete(self, book_id: str):
        """Handle RAG import completion.

        Args:
            book_id: ID of the book that was imported
        """
        logger.info(f"RAG import complete for book: {book_id}")

        # Reload the book from database to get updated rag_imported status
        book_data = self.database.get_book(book_id)
        if book_data:
            logger.info(f"Database shows rag_imported={book_data.get('rag_imported')} for {book_id}")

            # Update the book in FileExplorer's all_books list
            updated = False
            for book in self.file_explorer.all_books:
                if book.id == book_id:
                    old_value = book.rag_imported
                    book.rag_imported = book_data.get('rag_imported', 0) == 1
                    book.rag_imported_at = book_data.get('rag_imported_at')
                    logger.info(f"Updated book {book.title}: rag_imported {old_value} -> {book.rag_imported}")
                    updated = True
                    break

            if not updated:
                logger.warning(f"Book {book_id} not found in all_books list")

            # Refresh the current view to show the RAG tag
            logger.info(f"Refreshing view (mode: {self.file_explorer.view_mode})")
            if self.file_explorer.view_mode == "tree":
                self.file_explorer.populate_tree(self.file_explorer.current_folder)
            elif self.file_explorer.view_mode == "flat":
                self.file_explorer.show_flat_view(self.file_explorer.all_books)
            elif self.file_explorer.view_mode == "edit":
                # Don't refresh edit mode as user might be selecting items
                pass
        else:
            logger.error(f"Book {book_id} not found in database!")

    def open_chat_panel(self, book: Book):
        """Open chat panel for a book.

        Args:
            book: Book to chat with
        """
        # Check if book has been RAG imported
        if not book.rag_imported:
            QMessageBox.warning(
                self,
                "RAG Not Imported",
                f"Please import '{book.title}' to RAG first before starting a chat.\n\nClick the '📖 RAG Import' button to begin."
            )
            return

        # Close existing chat panel if open
        if self.chat_panel:
            self.close_chat_panel()

        # Create new chat panel
        logger.info(f"Opening chat panel for book: {book.title}")
        self.chat_panel = ChatPanel(book, self.database)

        # Set minimum width for chat panel
        self.chat_panel.setMinimumWidth(400)

        # Add as dock widget on the right side
        from PyQt6.QtCore import Qt
        dock = QDockWidget("💬 Chat", self)
        dock.setWidget(self.chat_panel)
        dock.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetClosable)
        dock.widget().destroyed.connect(self.on_chat_panel_closed)

        # Set initial size for dock widget
        dock.setMinimumWidth(400)
        dock.setMaximumWidth(600)

        # Add to main window (right side)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)

        logger.info("Chat panel opened")

    def close_chat_panel(self):
        """Close the current chat panel."""
        if self.chat_panel:
            logger.info("Closing chat panel")
            # Find and close the dock widget
            for dock in self.findChildren(QDockWidget):
                if dock.widget() == self.chat_panel:
                    dock.close()
                    break
            self.chat_panel = None
            logger.info("Chat panel closed")

    def on_chat_panel_closed(self):
        """Handle chat panel closed event."""
        logger.info("Chat panel closed by user")
        self.chat_panel = None

    def on_library_imported(self):
        """Handle library import event - clear current state."""
        logger.info("Library imported - clearing current state")

        # Clear the book reader
        self.book_reader.clear_book()

        # Close chat panel if open
        if self.chat_panel:
            logger.info("Closing chat panel after library import")
            self.close_chat_panel()

    def show_about(self):
        """Show about dialog."""
        QMessageBox.about(
            self,
            "About TxtBook Reader",
            """
            <h3>TxtBook Reader v1.0</h3>
            <p>A professional Chinese book reader application.</p>
            <p><b>Features:</b></p>
            <ul>
                <li>Read Chinese txt files with auto encoding detection</li>
                <li>File explorer with folder navigation</li>
                <li>Search books by filename</li>
                <li>Reading progress tracking</li>
                <li>Dark/Light theme support</li>
            </ul>
            <p>Built with PyQt6 and Python</p>
            """,
        )

    def closeEvent(self, event):
        """Handle window close event.

        Args:
            event: Close event
        """
        # Close database connection
        if self.database:
            self.database.close()
        logger.info("Application closing")
        event.accept()
