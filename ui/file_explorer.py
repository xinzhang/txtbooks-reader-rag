"""File explorer sidebar component."""

from pathlib import Path
from typing import Optional

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QTreeView,
    QLineEdit,
    QPushButton,
    QLabel,
    QFileDialog,
    QMessageBox,
    QAbstractItemView,
    QProgressBar,
    QRadioButton,
    QButtonGroup,
)
from PyQt6.QtCore import Qt, pyqtSignal, QThread
from PyQt6.QtGui import QFileSystemModel, QStandardItemModel, QStandardItem

from models.book import Book, BookFolder
from core.file_manager import FileManager
from core.search_engine import SearchEngine
from core.database import Database
from utils.logger import setup_logger

logger = setup_logger(__name__)


class BookTreeModel(QStandardItemModel):
    """Tree model for displaying books."""

    def __init__(self):
        super().__init__()
        self.book_map = {}  # Map item to Book


class FileScannerWorker(QThread):
    """Worker thread for scanning directories."""

    progress = pyqtSignal(str)
    finished = pyqtSignal(BookFolder)
    error = pyqtSignal(str)

    def __init__(self, file_manager: FileManager, path: Path):
        super().__init__()
        self.file_manager = file_manager
        self.path = path

    def run(self):
        """Scan directory in background thread."""
        try:
            self.progress.emit(f"Scanning {self.path.name}...")
            folder = self.file_manager.import_folder(self.path, recursive=True)
            self.finished.emit(folder)
        except Exception as e:
            self.error.emit(str(e))


class FileExplorer(QWidget):
    """File explorer sidebar component."""

    book_selected = pyqtSignal(object)  # Book

    def __init__(self, file_manager: FileManager, database: Database):
        """Initialize file explorer.

        Args:
            file_manager: FileManager instance
            database: Database instance
        """
        super().__init__()
        self.file_manager = file_manager
        self.database = database
        self.search_engine = SearchEngine()
        self.current_folder: Optional[BookFolder] = None
        self.all_books: list[Book] = []
        self.scan_worker: Optional[FileScannerWorker] = None
        self.current_library_path: Optional[Path] = None
        self.view_mode = "tree"  # "tree" or "flat"

        self.setup_ui()
        self.setMinimumWidth(250)
        self.setMaximumWidth(400)

        # Load last import path on startup
        self.load_last_import_path()

    def setup_ui(self):
        """Set up UI components."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # Toolbar with import button
        toolbar = QHBoxLayout()
        self.import_btn = QPushButton("📁 Import")
        self.import_btn.clicked.connect(self.import_folder)
        toolbar.addWidget(self.import_btn)
        toolbar.addStretch()
        layout.addLayout(toolbar)

        # View mode switcher
        view_switcher = QHBoxLayout()
        self.tree_view_btn = QRadioButton("Tree View")
        self.flat_view_btn = QRadioButton("Flat View")
        self.tree_view_btn.setChecked(True)
        self.tree_view_btn.toggled.connect(self.on_view_mode_changed)
        self.flat_view_btn.toggled.connect(self.on_view_mode_changed)
        view_switcher.addWidget(self.tree_view_btn)
        view_switcher.addWidget(self.flat_view_btn)
        view_switcher.addStretch()
        layout.addLayout(view_switcher)

        # Search bar
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("搜索书名... (Search books)")
        self.search_bar.textChanged.connect(self.on_search)
        layout.addWidget(self.search_bar)

        # File tree
        self.tree = QTreeView()
        self.tree.setModel(QStandardItemModel())
        self.tree.setHeaderHidden(True)
        self.tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tree.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tree.setIndentation(20)
        self.tree.clicked.connect(self.on_item_clicked)
        layout.addWidget(self.tree)

        # Status label
        self.status_label = QLabel("No books imported")
        layout.addWidget(self.status_label)

        # Progress bar (hidden by default)
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%p% - %v files")
        layout.addWidget(self.progress_bar)

    def import_folder(self):
        """Open folder dialog and import."""
        folder_path = QFileDialog.getExistingDirectory(
            self, "Select Book Folder", str(Path.home())
        )

        if folder_path:
            path = Path(folder_path)
            # Check if this is a different folder
            if self.current_library_path and path != self.current_library_path:
                reply = QMessageBox.question(
                    self,
                    "Clear Library?",
                    f"Import a different folder?\n\nThis will clear all current reading progress and settings.\n\nCurrent: {self.current_library_path.name}\nNew: {path.name}",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if reply == QMessageBox.StandardButton.Yes:
                    # Clear database for new library
                    self.database.clear_library_data()
                else:
                    return

            self.scan_directory(path)

    def scan_directory(self, path: Path):
        """Scan directory in background.

        Args:
            path: Directory path to scan
        """
        self.import_btn.setEnabled(False)
        self.status_label.setText(f"Scanning {path.name}...")
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)

        # Save this as current library
        self.current_library_path = path
        self.database.save_setting("last_import_path", str(path))

        # Create worker thread and keep reference
        self.scan_worker = FileScannerWorker(self.file_manager, path)
        self.scan_worker.finished.connect(self.on_scan_complete)
        self.scan_worker.error.connect(self.on_scan_error)
        self.scan_worker.progress.connect(self.on_scan_progress)
        self.scan_worker.finished.connect(self._cleanup_worker)
        self.scan_worker.error.connect(self._cleanup_worker)
        self.scan_worker.start()

    def on_view_mode_changed(self):
        """Handle view mode toggle."""
        if self.tree_view_btn.isChecked():
            self.view_mode = "tree"
        else:
            self.view_mode = "flat"

        # Refresh display
        if self.current_folder:
            if self.view_mode == "tree":
                self.populate_tree(self.current_folder)
            else:
                self.show_flat_view(self.all_books)

    def on_scan_progress(self, message: str):
        """Handle scan progress updates.

        Args:
            message: Progress message
        """
        self.status_label.setText(message)

    def load_last_import_path(self):
        """Load and automatically import the last used path."""
        last_path = self.database.get_setting("last_import_path")
        if last_path:
            path = Path(last_path)
            if path.exists():
                logger.info(f"Auto-loading last import path: {path}")
                self.scan_directory(path)
            else:
                logger.warning(f"Last import path no longer exists: {path}")

    def _cleanup_worker(self):
        """Clean up worker thread after completion."""
        if self.scan_worker:
            self.scan_worker.wait()
            self.scan_worker = None

    def on_scan_complete(self, folder: BookFolder):
        """Handle scan completion.

        Args:
            folder: Scanned folder structure
        """
        self.current_folder = folder
        self.all_books = self.file_manager.get_all_books(folder)
        self.search_engine.index_books(self.all_books)

        # Update UI based on view mode
        if self.view_mode == "tree":
            self.populate_tree(folder)
        else:
            self.show_flat_view(self.all_books)

        self.status_label.setText(f"{len(self.all_books)} books")
        self.progress_bar.setVisible(False)
        self.import_btn.setEnabled(True)

        logger.info(f"Scan complete: {len(self.all_books)} books")

    def on_scan_error(self, error_msg: str):
        """Handle scan error.

        Args:
            error_msg: Error message
        """
        QMessageBox.critical(self, "Import Error", f"Failed to import folder:\n{error_msg}")
        self.status_label.setText("Import failed")
        self.progress_bar.setVisible(False)
        self.import_btn.setEnabled(True)

    def populate_tree(self, folder: BookFolder, parent_item=None):
        """Populate tree with folder structure.

        Args:
            folder: BookFolder to display
            parent_item: Parent tree item (for recursion)
        """
        model = self.tree.model() if parent_item is None else parent_item.model()

        if parent_item is None:
            model.clear()
            parent_item = model.invisibleRootItem()

        # Add subfolders first (at the top)
        for subfolder in folder.subfolders:
            folder_item = QStandardItem(f"📂 {subfolder.name}")
            folder_item.setData(subfolder, Qt.ItemDataRole.UserRole)
            parent_item.appendRow(folder_item)
            # Recursively populate subfolder
            self.populate_tree(subfolder, folder_item)

        # Then add books in this folder (after subfolders)
        for book in folder.books:
            book_item = QStandardItem(f"📄 {book.title}")
            book_item.setData(book, Qt.ItemDataRole.UserRole)
            parent_item.appendRow(book_item)

        # Expand tree
        self.tree.expandAll()

    def show_flat_view(self, books: list[Book]):
        """Show all books in a flat list.

        Args:
            books: List of books to display
        """
        model = self.tree.model()
        model.clear()

        # Add all books in a flat list
        for book in sorted(books, key=lambda b: b.title):
            book_item = QStandardItem(f"📄 {book.title}")
            book_item.setData(book, Qt.ItemDataRole.UserRole)
            model.appendRow(book_item)

    def on_search(self, query: str):
        """Handle search input.

        Args:
            query: Search query
        """
        if not self.current_folder:
            return

        if not query.strip():
            # Show all
            self.populate_tree(self.current_folder)
        else:
            # Filter results
            results = self.search_engine.search(query)
            self.show_search_results(results)

    def show_search_results(self, books: list[Book]):
        """Show search results in tree.

        Args:
            books: List of matching books
        """
        model = self.tree.model()
        model.clear()

        # Create search results folder
        search_item = QStandardItem(f"🔍 Search Results ({len(books)})")
        model.appendRow(search_item)

        # Add matching books
        for book in books:
            book_item = QStandardItem(f"📄 {book.title}")
            book_item.setData(book, Qt.ItemDataRole.UserRole)
            search_item.appendRow(book_item)

        self.tree.expandAll()

    def on_item_clicked(self, index):
        """Handle tree item click.

        Args:
            index: Clicked model index
        """
        model = self.tree.model()
        item = model.itemFromIndex(index)
        data = item.data(Qt.ItemDataRole.UserRole)

        if isinstance(data, Book):
            self.book_selected.emit(data)