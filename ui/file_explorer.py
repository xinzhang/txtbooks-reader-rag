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
    library_imported = pyqtSignal()  # Emitted when new library is imported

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
        self.current_click_handler = None  # Track which handler is connected

        self.setup_ui()
        self.setMinimumWidth(200)  # Minimum width, but no maximum

        # Load last import path on startup
        self.load_last_import_path()

    def _load_books_with_rag_status(self, books: list[Book]) -> list[Book]:
        """Load RAG status from database for all books.

        Args:
            books: List of Book objects

        Returns:
            List of Book objects with updated RAG status
        """
        logger.info(f"Loading RAG status for {len(books)} books from database...")
        for book in books:
            book_data = self.database.get_book(book.id)
            if book_data:
                rag_imported = book_data.get('rag_imported', 0) == 1
                book.rag_imported = rag_imported
                book.rag_imported_at = book_data.get('rag_imported_at')
                logger.info(f"  Book '{book.title}': rag_imported={rag_imported}")
            else:
                book.rag_imported = False
                logger.warning(f"  Book '{book.title}' not found in database")
        logger.info("RAG status loading complete")
        return books

    def format_book_title(self, book: Book) -> str:
        """Format book title with chapter count and RAG tag.

        Args:
            book: Book object

        Returns:
            Formatted title string
        """
        # Always try to load RAG status from database
        book_data = self.database.get_book(book.id)
        if book_data:
            book.rag_imported = book_data.get('rag_imported', 0) == 1
            book.rag_imported_at = book_data.get('rag_imported_at')
            if book.rag_imported:
                logger.debug(f"Loaded RAG status for {book.title}: {book.rag_imported}")
        else:
            book.rag_imported = False
            logger.debug(f"No DB record for {book.title}, rag_imported=False")

        # Base title with chapter count
        title = f"📄 {book.title}"
        if book.chapter_count:
            title += f" ({book.chapter_count})"

        # Add RAG tag if imported
        if book.rag_imported:
            title += " ✨RAG"
            logger.debug(f"Book {book.title} has RAG tag: {title}")

        return title

    def setup_ui(self):
        """Set up UI components."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        # Toolbar with import button
        toolbar = QHBoxLayout()
        self.import_btn = QPushButton("📁 Import")
        self.import_btn.clicked.connect(self.import_folder_or_cancel)
        toolbar.addWidget(self.import_btn)

        # Cancel button (hidden by default)
        self.cancel_btn = QPushButton("⏹")
        self.cancel_btn.setToolTip("Cancel Scan")
        self.cancel_btn.setFixedSize(36, 24)
        self.cancel_btn.setStyleSheet("""
            QPushButton {
                font-size: 12px;
                padding: 0px;
                border: 1px solid #555;
                border-radius: 3px;
                background-color: #3c3c3c;
                color: #ffffff;
            }
            QPushButton:hover {
                background-color: #4a4a4a;
                border-color: #666;
            }
        """)
        self.cancel_btn.clicked.connect(self.cancel_scan)
        self.cancel_btn.setVisible(False)
        toolbar.addWidget(self.cancel_btn)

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

        # Edit mode buttons (only visible in edit mode)
        edit_buttons_layout = QHBoxLayout()

        # Delete button (icon only with tooltip)
        self.delete_btn = QPushButton("🗑️")
        self.delete_btn.setToolTip("Delete Selected")
        self.delete_btn.setFixedSize(36, 24)  # Compact size: 36px wide, 24px high
        self.delete_btn.setStyleSheet("""
            QPushButton {
                font-size: 12px;
                padding: 0px;
                border: 1px solid #555;
                border-radius: 3px;
                background-color: #3c3c3c;
                color: #ffffff;
            }
            QPushButton:hover {
                background-color: #4a4a4a;
                border-color: #666;
            }
            QPushButton:disabled {
                color: #666;
                background-color: #2a2a2a;
                border-color: #444;
            }
        """)
        self.delete_btn.clicked.connect(self.delete_selected_books)
        self.delete_btn.setVisible(False)
        edit_buttons_layout.addWidget(self.delete_btn)

        # Clear selection button (icon only with tooltip)
        self.clear_btn = QPushButton("🔄")
        self.clear_btn.setToolTip("Clear Selection")
        self.clear_btn.setFixedSize(36, 24)  # Compact size: 36px wide, 24px high
        self.clear_btn.setStyleSheet("""
            QPushButton {
                font-size: 12px;
                padding: 0px;
                border: 1px solid #555;
                border-radius: 3px;
                background-color: #3c3c3c;
                color: #ffffff;
            }
            QPushButton:hover {
                background-color: #4a4a4a;
                border-color: #666;
            }
            QPushButton:disabled {
                color: #666;
                background-color: #2a2a2a;
                border-color: #444;
            }
        """)
        self.clear_btn.clicked.connect(self.clear_selection)
        self.clear_btn.setVisible(False)
        edit_buttons_layout.addWidget(self.clear_btn)

        edit_buttons_layout.addStretch()
        layout.addLayout(edit_buttons_layout)

        # File tree
        self.tree = QTreeView()
        self.tree.setModel(QStandardItemModel())
        self.tree.setHeaderHidden(True)
        self.tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tree.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)  # Default mode
        self.tree.setIndentation(20)
        self.tree.clicked.connect(self.on_item_clicked)
        self.current_click_handler = "on_item_clicked"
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

    def import_folder_or_cancel(self):
        """Import folder or cancel current scan if scanning."""
        if self.scan_worker and self.scan_worker.isRunning():
            # Currently scanning - cancel it
            self.cancel_scan()
        else:
            # Not scanning - open import dialog
            self.import_folder()

    def cancel_scan(self):
        """Cancel the current scan operation."""
        if self.scan_worker and self.scan_worker.isRunning():
            # Request cancellation through file_manager
            self.file_manager.cancel_scan()
            logger.info("Scan cancel requested, waiting for thread to finish...")

            # Don't terminate - let the thread finish gracefully
            # The scan loop will check the cancellation flag
            self.status_label.setText("Cancelling scan...")

            # Disable buttons to prevent double-click
            self.cancel_btn.setEnabled(False)
            self.import_btn.setEnabled(False)

    def scan_directory(self, path: Path):
        """Scan directory in background.

        Args:
            path: Directory path to scan
        """
        self.import_btn.setEnabled(False)
        self.import_btn.setText("📁 Importing...")
        self.cancel_btn.setVisible(True)  # Show cancel button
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
            self.clear_btn.setVisible(True)
            self.search_bar.setEnabled(True)  # Enable search in edit mode
            # Enable checkboxes in tree view
            self.tree.setModel(QStandardItemModel())
            self.tree.model().itemChanged.connect(self.on_edit_item_changed)
            # Switch to edit mode handler
            if self.current_click_handler == "on_item_clicked":
                try:
                    self.tree.clicked.disconnect(self.on_item_clicked)
                except TypeError:
                    pass  # Already disconnected
            if self.current_click_handler != "on_edit_item_clicked":
                self.tree.clicked.connect(self.on_edit_item_clicked)
                self.current_click_handler = "on_edit_item_clicked"
            # Clear selection when switching to edit mode
            self.edit_mode_selected_books.clear()
            self.last_clicked_index = None
            self.update_edit_buttons()
        else:
            self.delete_btn.setVisible(False)
            self.clear_btn.setVisible(False)
            self.search_bar.setEnabled(True)
            # Disable checkboxes and restore normal tree
            try:
                self.tree.model().itemChanged.disconnect(self.on_edit_item_changed)
            except:
                pass
            self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            # Switch to normal view handler
            if self.current_click_handler == "on_edit_item_clicked":
                try:
                    self.tree.clicked.disconnect(self.on_edit_item_clicked)
                except TypeError:
                    pass  # Already disconnected
            if self.current_click_handler != "on_item_clicked":
                self.tree.clicked.connect(self.on_item_clicked)
                self.current_click_handler = "on_item_clicked"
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
        # Hide cancel button and reset import button
        self.cancel_btn.setVisible(False)
        self.import_btn.setEnabled(True)
        self.import_btn.setText("📁 Import")

        self.current_folder = folder
        self.all_books = self.file_manager.get_all_books(folder)

        # Load RAG status from database FIRST (before saving)
        # This ensures we preserve existing RAG status
        self.all_books = self._load_books_with_rag_status(self.all_books)

        # Save only books that don't exist in database yet
        logger.info(f"Checking {len(self.all_books)} books against database...")
        saved_count = 0
        for book in self.all_books:
            existing = self.database.get_book(book.id)
            if not existing:
                # Book doesn't exist in DB, save it
                self.database.save_book(book)
                saved_count += 1
        logger.info(f"Saved {saved_count} new books to database")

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

        # Emit signal to notify main window that library was imported
        self.library_imported.emit()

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
            # Use helper to format title with RAG tag
            title = self.format_book_title(book)
            book_item = QStandardItem(title)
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
            # Use helper to format title with RAG tag
            title = self.format_book_title(book)
            book_item = QStandardItem(title)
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
            # Show all based on current view mode
            if self.view_mode == "edit":
                self.populate_edit_tree(self.current_folder)
            elif self.view_mode == "tree":
                self.populate_tree(self.current_folder)
            else:  # flat
                self.show_flat_view(self.all_books)
        else:
            # Filter results
            results = self.search_engine.search(query)
            if self.view_mode == "edit":
                self.show_edit_search_results(results)
            else:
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
            # Use helper to format title with RAG tag
            title = self.format_book_title(book)
            book_item = QStandardItem(title)
            book_item.setData(book, Qt.ItemDataRole.UserRole)
            search_item.appendRow(book_item)

        self.tree.expandAll()

    def show_edit_search_results(self, books: list[Book]):
        """Show search results in edit mode with checkboxes.

        Args:
            books: List of matching books
        """
        model = self.tree.model()
        model.clear()

        # Add matching books with checkboxes
        for book in books:
            checkbox_state = Qt.CheckState.Checked if book.id in self.edit_mode_selected_books else Qt.CheckState.Unchecked
            # Use helper to format title without emoji (edit mode)
            title = book.title
            if book.chapter_count:
                title += f" ({book.chapter_count})"
            if book.rag_imported:
                title += " ✨RAG"
            book_item = QStandardItem(title)
            book_item.setData(book, Qt.ItemDataRole.UserRole)
            book_item.setCheckable(True)
            book_item.setCheckState(checkbox_state)
            model.appendRow(book_item)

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
            # Don't clear selection - preserve it when rebuilding

        # Add subfolders first (at the top) - folders are selectable for bulk operations
        for subfolder in folder.subfolders:
            # Check if all books in this folder are selected
            folder_books = self._get_all_books_in_folder(subfolder)
            all_selected = all(book.id in self.edit_mode_selected_books for book in folder_books) if folder_books else False
            some_selected = any(book.id in self.edit_mode_selected_books for book in folder_books) if folder_books else False

            # Set checkbox state: checked if all selected, partially if some, unchecked if none
            checkbox_state = Qt.CheckState.Checked if all_selected else (Qt.CheckState.PartiallyChecked if some_selected else Qt.CheckState.Unchecked)

            folder_item = QStandardItem(f"📂 {subfolder.name}")
            folder_item.setData(subfolder, Qt.ItemDataRole.UserRole)
            folder_item.setCheckable(True)
            folder_item.setCheckState(checkbox_state)
            folder_item.setSelectable(True)  # Folders are now selectable
            parent_item.appendRow(folder_item)
            # Recursively populate subfolder
            self.populate_edit_tree(subfolder, folder_item)

        # Then add books in this folder (after subfolders)
        for book in folder.books:
            checkbox_state = Qt.CheckState.Checked if book.id in self.edit_mode_selected_books else Qt.CheckState.Unchecked
            # Display chapter count and RAG tag (no emoji in edit mode)
            title = book.title
            if book.chapter_count:
                title += f" ({book.chapter_count})"
            if book.rag_imported:
                title += " ✨RAG"
            book_item = QStandardItem(title)
            book_item.setData(book, Qt.ItemDataRole.UserRole)
            book_item.setCheckable(True)
            book_item.setCheckState(checkbox_state)
            parent_item.appendRow(book_item)

        # Expand tree
        self.tree.expandAll()

    def _get_all_books_in_folder(self, folder: BookFolder) -> list:
        """Recursively get all books in a folder.

        Args:
            folder: BookFolder to search

        Returns:
            List of all books in folder and subfolders
        """
        books = list(folder.books)
        for subfolder in folder.subfolders:
            books.extend(self._get_all_books_in_folder(subfolder))
        return books

    def on_edit_item_changed(self, item):
        """Handle checkbox state change in edit mode.

        Args:
            item: The QStandardItem that changed
        """
        from PyQt6.QtGui import QGuiApplication

        # Check if Shift is held down
        modifiers = QGuiApplication.keyboardModifiers()
        is_shift_pressed = modifiers == Qt.KeyboardModifier.ShiftModifier

        data = item.data(Qt.ItemDataRole.UserRole)
        new_state = item.checkState()

        if isinstance(data, Book):
            # Shift+Click: Handle range selection
            if is_shift_pressed and self.last_clicked_index is not None:
                # Get all books in current view
                all_book_indices = self._collect_all_book_indices()

                if all_book_indices and len(all_book_indices) > 1:
                    # Find current item's index
                    current_index = item.index()
                    try:
                        current_pos = all_book_indices.index(current_index)
                        last_pos = all_book_indices.index(self.last_clicked_index)

                        # Determine range
                        start_pos = min(last_pos, current_pos)
                        end_pos = max(last_pos, current_pos)

                        # Toggle all books in range
                        for pos in range(start_pos, end_pos + 1):
                            idx = all_book_indices[pos]
                            book_item = self.tree.model().itemFromIndex(idx)
                            book_data = book_item.data(Qt.ItemDataRole.UserRole)

                            if isinstance(book_data, Book):
                                if new_state == Qt.CheckState.Checked:
                                    self.edit_mode_selected_books.add(book_data.id)
                                    book_item.setCheckState(Qt.CheckState.Checked)
                                else:
                                    self.edit_mode_selected_books.discard(book_data.id)
                                    book_item.setCheckState(Qt.CheckState.Unchecked)

                        # Update delete button
                        self.update_edit_buttons()
                        return  # Don't process normal click

                    except (ValueError, IndexError):
                        pass  # Fall through to normal click

            # Normal click: Just this book
            if new_state == Qt.CheckState.Checked:
                self.edit_mode_selected_books.add(data.id)
            else:
                self.edit_mode_selected_books.discard(data.id)

            logger.debug(f"Book checkbox changed: {data.title} -> {new_state}")

        elif isinstance(data, BookFolder):
            # Folder checkbox changed - select/deselect all books in folder
            folder_books = self._get_all_books_in_folder(data)
            if new_state == Qt.CheckState.Checked:
                # Select all books in folder
                for book in folder_books:
                    self.edit_mode_selected_books.add(book.id)
                logger.debug(f"Folder selected: {data.name} ({len(folder_books)} books)")
            elif new_state == Qt.CheckState.Unchecked:
                # Deselect all books in folder
                for book in folder_books:
                    self.edit_mode_selected_books.discard(book.id)
                logger.debug(f"Folder deselected: {data.name} ({len(folder_books)} books)")

            # Update the tree display to reflect changes
            self.populate_edit_tree(self.current_folder)

        # Update delete button
        self.update_edit_buttons()

    def on_edit_item_clicked(self, index):
        """Handle item click in edit mode - track for Shift+Click and load book.

        Args:
            index: Clicked model index
        """
        # Store the last clicked index for Shift+Click range selection
        item = self.tree.model().itemFromIndex(index)
        if item and item.isCheckable():
            self.last_clicked_index = index

            # Load book in reader panel when clicked
            data = item.data(Qt.ItemDataRole.UserRole)
            if isinstance(data, Book):
                self.book_selected.emit(data)

    def _collect_all_book_indices(self) -> list:
        """Collect all book indices currently visible in the tree.

        Returns:
            List of book indices in display order
        """
        book_indices = []
        model = self.tree.model()

        def collect_items(parent_item):
            for row in range(parent_item.rowCount()):
                child = parent_item.child(row)
                if child:
                    data = child.data(Qt.ItemDataRole.UserRole)
                    if isinstance(data, Book):
                        book_indices.append(child.index())
                    # Recurse into children
                    if child.hasChildren():
                        collect_items(child)

        collect_items(model.invisibleRootItem())
        return book_indices

    def update_edit_buttons(self):
        """Update edit buttons state based on selection."""
        count = len(self.edit_mode_selected_books)
        if count > 0:
            self.delete_btn.setEnabled(True)
            self.clear_btn.setEnabled(True)
            self.delete_btn.setToolTip(f"Delete Selected ({count})")
        else:
            self.delete_btn.setEnabled(False)
            self.clear_btn.setEnabled(False)
            self.delete_btn.setToolTip("Delete Selected")

    def clear_selection(self):
        """Clear all selections in edit mode."""
        self.edit_mode_selected_books.clear()
        self.last_clicked_index = None
        self.populate_edit_tree(self.current_folder)
        self.update_edit_buttons()
        logger.info("Cleared all selections in edit mode")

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
        self.update_edit_buttons()

        # Refresh the library
        if self.current_library_path and self.current_library_path.exists():
            self.scan_directory(self.current_library_path)

        # Show status
        if deleted_files:
            self.status_label.setText(f"Deleted {len(deleted_files)} files")
        if failed_deletes:
            logger.warning(f"Failed to delete {len(failed_deletes)} files")