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
        self.view_mode = "tree"  # "tree", "flat", or "edit"
        self.edit_mode_selected_books = set()  # Set of selected book IDs in edit mode
        self.last_clicked_index = None  # For shift-click selection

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
        self.edit_view_btn = QRadioButton("Edit View")
        self.tree_view_btn.setChecked(True)
        self.tree_view_btn.toggled.connect(self.on_view_mode_changed)
        self.flat_view_btn.toggled.connect(self.on_view_mode_changed)
        self.edit_view_btn.toggled.connect(self.on_view_mode_changed)
        view_switcher.addWidget(self.tree_view_btn)
        view_switcher.addWidget(self.flat_view_btn)
        view_switcher.addWidget(self.edit_view_btn)
        view_switcher.addStretch()
        layout.addLayout(view_switcher)

        # Search bar
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("搜索书名... (Search books)")
        self.search_bar.textChanged.connect(self.on_search)
        layout.addWidget(self.search_bar)

        # Delete button (only visible in edit mode)
        self.delete_btn = QPushButton("🗑️ Delete Selected")
        self.delete_btn.setStyleSheet("background-color: #ff4444; color: white; font-weight: bold; padding: 8px;")
        self.delete_btn.clicked.connect(self.delete_selected_books)
        self.delete_btn.setVisible(False)
        layout.addWidget(self.delete_btn)

        # File tree
        self.tree = QTreeView()
        self.tree.setModel(QStandardItemModel())
        self.tree.setHeaderHidden(True)
        self.tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tree.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)  # Default mode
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
        elif self.flat_view_btn.isChecked():
            self.view_mode = "flat"
        else:  # edit_view_btn
            self.view_mode = "edit"

        # Show/hide delete button and search bar based on mode
        if self.view_mode == "edit":
            self.delete_btn.setVisible(True)
            self.search_bar.setEnabled(False)
            self.tree.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
            self.tree.clicked.disconnect(self.on_item_clicked)
            self.tree.clicked.connect(self.on_edit_item_clicked)
            # Clear selection when switching to edit mode
            self.edit_mode_selected_books.clear()
            self.last_clicked_index = None
        else:
            self.delete_btn.setVisible(False)
            self.search_bar.setEnabled(True)
            self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            self.tree.clicked.disconnect(self.on_edit_item_clicked)
            self.tree.clicked.connect(self.on_item_clicked)
            # Clear edit mode selection
            self.edit_mode_selected_books.clear()
            self.last_clicked_index = None

        # Refresh display
        if self.current_folder:
            if self.view_mode == "tree":
                self.populate_tree(self.current_folder)
            elif self.view_mode == "flat":
                self.show_flat_view(self.all_books)
            else:  # edit mode
                self.populate_edit_tree(self.current_folder)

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

    def populate_edit_tree(self, folder: BookFolder, parent_item=None):
        """Populate tree with checkboxes for edit mode.

        Args:
            folder: BookFolder to display
            parent_item: Parent tree item (for recursion)
        """
        model = self.tree.model() if parent_item is None else parent_item.model()

        if parent_item is None:
            model.clear()
            parent_item = model.invisibleRootItem()
            # Reset selection
            self.edit_mode_selected_books.clear()

        # Add subfolders first (at the top)
        for subfolder in folder.subfolders:
            folder_item = QStandardItem(f"📂 {subfolder.name}")
            folder_item.setData(subfolder, Qt.ItemDataRole.UserRole)
            folder_item.setSelectable(False)  # Folders not selectable in edit mode
            parent_item.appendRow(folder_item)
            # Recursively populate subfolder
            self.populate_edit_tree(subfolder, folder_item)

        # Then add books in this folder (after subfolders)
        for book in folder.books:
            checkbox_state = Qt.CheckState.Checked if book.id in self.edit_mode_selected_books else Qt.CheckState.Unchecked
            book_item = QStandardItem(f"{'☑' if book.id in self.edit_mode_selected_books else '☐'} {book.title}")
            book_item.setData(book, Qt.ItemDataRole.UserRole)
            book_item.setCheckable(True)
            book_item.setCheckState(checkbox_state)
            parent_item.appendRow(book_item)

        # Expand tree
        self.tree.expandAll()

    def on_edit_item_clicked(self, index):
        """Handle item click in edit mode with Shift+Click support.

        Args:
            index: Clicked model index
        """
        from PyQt6.QtGui import QGuiApplication
        from PyQt6.QtCore import QItemSelectionModel

        model = self.tree.model()
        item = model.itemFromIndex(index)
        data = item.data(Qt.ItemDataRole.UserRole)

        # Only handle books, not folders
        if not isinstance(data, Book):
            return

        keyboard_modifiers = QGuiApplication.keyboardModifiers()

        # Handle Shift+Click for range selection
        if keyboard_modifiers == Qt.KeyboardModifier.ShiftModifier and self.last_clicked_index is not None:
            # Get all book indices in the model
            book_indices = []
            self._collect_book_indices(model.invisibleRootItem(), [], book_indices)

            if book_indices:
                # Find positions of last clicked and current index
                try:
                    last_pos = book_indices.index(self.last_clicked_index)
                    current_pos = book_indices.index(index)
                except ValueError:
                    last_pos = 0
                    current_pos = book_indices.index(index) if index in book_indices else 0

                # Select range
                start = min(last_pos, current_pos)
                end = max(last_pos, current_pos)

                # Clear current selection
                self.tree.selectionModel().clearSelection()

                # Select all items in range
                for i in range(start, end + 1):
                    book_index = book_indices[i]
                    book_data = model.itemFromIndex(book_index).data(Qt.ItemDataRole.UserRole)
                    if isinstance(book_data, Book):
                        self.tree.selectionModel().select(book_index, QItemSelectionModel.SelectionFlag.Select)
                        self.edit_mode_selected_books.add(book_data.id)

        # Regular click - toggle selection
        else:
            # Toggle checkbox state
            if item.isCheckable():
                new_state = Qt.CheckState.Unchecked if item.checkState() == Qt.CheckState.Checked else Qt.CheckState.Checked
                item.setCheckState(new_state)

                # Update checkbox icon
                icon = '☑' if new_state == Qt.CheckState.Checked else '☐'
                item.setText(f"{icon} {data.title}")

                # Update selected books set
                if new_state == Qt.CheckState.Checked:
                    self.edit_mode_selected_books.add(data.id)
                else:
                    self.edit_mode_selected_books.discard(data.id)

        # Update delete button text
        self.update_delete_button()

        # Store last clicked index for Shift+Click
        self.last_clicked_index = index

    def _collect_book_indices(self, parent_item, path, book_indices):
        """Recursively collect all book indices in the model.

        Args:
            parent_item: Parent item to start from
            path: Current path (for recursion)
            book_indices: List to fill with book indices
        """
        for row in range(parent_item.rowCount()):
            child = parent_item.child(row)
            index = child.index()
            data = child.data(Qt.ItemDataRole.UserRole)

            if isinstance(data, Book):
                book_indices.append(index)

            # Recurse into folders
            if parent_item.child(row, 0):
                self._collect_book_indices(parent_item.child(row), path + [row], book_indices)

    def update_delete_button(self):
        """Update delete button text with selection count."""
        count = len(self.edit_mode_selected_books)
        if count > 0:
            self.delete_btn.setText(f"🗑️ Delete Selected ({count})")
            self.delete_btn.setEnabled(True)
        else:
            self.delete_btn.setText("🗑️ Delete Selected")
            self.delete_btn.setEnabled(False)

    def delete_selected_books(self):
        """Delete selected books from disk and database."""
        if not self.edit_mode_selected_books:
            return

        # Collect selected books
        books_to_delete = []
        for book_id in self.edit_mode_selected_books:
            # Find book in all_books
            for book in self.all_books:
                if book.id == book_id:
                    books_to_delete.append(book)
                    break

        if not books_to_delete:
            return

        # Delete from disk
        deleted_files = []
        failed_deletes = []
        for book in books_to_delete:
            try:
                if book.path.exists():
                    book.path.unlink()
                    deleted_files.append(book.title)
                    logger.info(f"Deleted file: {book.path}")
                else:
                    logger.warning(f"File not found: {book.path}")
                    failed_deletes.append(book.title)
            except Exception as e:
                logger.error(f"Failed to delete {book.path}: {e}")
                failed_deletes.append(book.title)

        # Delete from database
        book_ids = [book.id for book in books_to_delete]
        self.database.delete_books(book_ids)

        # Clear selection
        self.edit_mode_selected_books.clear()
        self.last_clicked_index = None
        self.update_delete_button()

        # Refresh the library
        if self.current_library_path and self.current_library_path.exists():
            self.scan_directory(self.current_library_path)

        # Show status
        if deleted_files:
            self.status_label.setText(f"Deleted {len(deleted_files)} files")
        if failed_deletes:
            logger.warning(f"Failed to delete {len(failed_deletes)} files")