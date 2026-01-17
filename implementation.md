# 🚀 Chinese Book Reader - Implementation Plan

## 7. Implementation Phases

### **Phase 1: Core Reader** (Current Scope)
1. ✅ Basic file explorer with tree view
2. ✅ Text rendering with Chinese encoding support
3. ✅ Import folder functionality
4. ✅ Book name search
5. ✅ Basic reading features (scroll, resize, theme)

### **Phase 2: Enhanced Search** (Future)
1. ⏳ Full-text search within book contents
2. ⏳ Search result highlighting
3. ⏳ Advanced filters (size, date)

### **Phase 3: RAG Integration** (Future)
1. ⏳ Vector embeddings generation
2. ⏳ Semantic search interface
3. ⏳ Book Q&A chat interface
4. ⏳ Citation & reference system

---

## 8. Configuration File Structure

```yaml
# config.yaml
app:
  name: "TxtBook Reader"
  version: "1.0.0"
  theme: "light"  # light | dark | auto

libraries:
  default_path: "/Users/xinzhang/books/books(1)"
  auto_scan_on_startup: true

reading:
  default_font: "PingFang SC"
  default_font_size: 16
  line_spacing: 1.8
  auto_detect_encoding: true
  fallback_encodings: ["utf-8", "gbk", "gb18030", "big5"]

search:
  enable_fuzzy_match: true
  max_results: 100

advanced:
  cache_size_mb: 500
  enable_file_watcher: false
```

---

## 9. Development Setup

### 9.1 Project Initialization
```bash
# Create project directory
mkdir txt-book-reader
cd txt-book-reader

# Initialize Python project with uv
uv init

# Create folder structure
mkdir -p {ui,core,models,utils,config,resources/{icons,styles}}

# Create __init__ files
touch ui/__init__.py core/__init__.py models/__init__.py utils/__init__.py config/__init__.py
```

### 9.2 Install Dependencies
```bash
# Core dependencies
uv add pyqt6 chardet

# Optional: For future RAG features
# uv add whoosh sentence-transformers chromadb
# uv add watchdog  # For file system monitoring
```

### 9.3 Development Environment
```bash
# Activate virtual environment
source .venv/bin/activate

# Run application
python main.py
```

---

## 10. Key Features Summary

| Feature | Priority | Complexity | Estimated Time |
|---------|----------|------------|----------------|
| File tree view | P0 | Medium | 4-6 hours |
| Chinese encoding detection | P0 | High | 3-4 hours |
| Text rendering | P0 | Medium | 2-3 hours |
| Folder import | P0 | Low | 2-3 hours |
| Book name search | P0 | Low | 2-3 hours |
| Theme toggle | P1 | Low | 1-2 hours |
| Font customization | P1 | Low | 1-2 hours |
| Full-text search | P2 | Medium | 4-6 hours |
| RAG integration | P3 | High | 16-24 hours |

**Total Estimated Time (Phase 1)**: 14-21 hours

---

## Implementation Roadmap

### Step 1: Project Setup (1 hour)
**Tasks**:
- [x] Create project structure
- [x] Initialize Git repository
- [x] Set up virtual environment
- [x] Install core dependencies
- [x] Create placeholder files

**Deliverables**:
- Working project skeleton
- All folders and `__init__.py` files created
- Dependencies in `pyproject.toml`

---

### Step 2: Core Models & Utilities (2-3 hours)
**Tasks**:
- [ ] Implement `Book` dataclass
- [ ] Implement `BookFolder` dataclass
- [ ] Create `EncodingDetector` class
- [ ] Create `Logger` utility
- [ ] Create file validation utilities

**File Structure**:
```
models/
  └── book.py              # Book and BookFolder models
core/
  └── encoding_detector.py # Encoding detection logic
utils/
  ├── logger.py            # Logging setup
  └── validators.py        # File validation
```

**Key Implementation Details**:
```python
# models/book.py
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

@dataclass
class Book:
    id: str
    title: str
    path: Path
    size: int
    encoding: str
    created_at: datetime
    modified_at: datetime
    content_preview: str
    metadata: dict = None

# core/encoding_detector.py
import chardet
from pathlib import Path

class EncodingDetector:
    FALLBACK_ENCODINGS = ['utf-8', 'gbk', 'gb18030', 'big5']

    def detect(self, file_path: Path) -> str:
        # Multi-stage detection implementation
        pass
```

---

### Step 3: File Manager (3-4 hours)
**Tasks**:
- [ ] Create `FileManager` class
- [ ] Implement directory scanning
- [ ] Implement file filtering
- [ ] Add progress tracking
- [ ] Handle errors gracefully

**File Structure**:
```
core/
  └── file_manager.py      # File scanning and import logic
```

**Key Methods**:
```python
class FileManager:
    def scan_directory(self, path: Path) -> BookFolder:
        """Scan directory and return BookFolder tree"""
        pass

    def import_folder(self, path: Path, recursive: bool = True) -> List[Book]:
        """Import folder and return list of books"""
        pass

    def get_book_metadata(self, file_path: Path) -> dict:
        """Extract metadata from file"""
        pass
```

---

### Step 4: Book Loader (2-3 hours)
**Tasks**:
- [ ] Create `BookLoader` class
- [ ] Implement chunked reading for large files
- [ ] Add background threading
- [ ] Handle encoding errors
- [ ] Implement caching

**File Structure**:
```
core/
  └── book_loader.py       # Book loading and parsing
```

**Key Implementation**:
```python
from PyQt6.QtCore import QThread, pyqtSignal

class BookLoadWorker(QThread):
    progress = pyqtSignal(int)
    finished = pyqtSignal(str, str)  # content, encoding

    def __init__(self, book: Book):
        super().__init__()
        self.book = book

    def run(self):
        # Load book in background thread
        pass
```

---

### Step 5: Search Engine (2-3 hours)
**Tasks**:
- [ ] Create `SearchEngine` class
- [ ] Implement indexing
- [ ] Implement search queries
- [ ] Add debouncing
- [ ] Highlight results

**File Structure**:
```
core/
  └── search_engine.py     # Search indexing and querying
```

**Simple Implementation (Phase 1)**:
```python
class SearchEngine:
    def __init__(self):
        self.books: List[Book] = []

    def index_books(self, books: List[Book]):
        """Index books for searching"""
        self.books = books

    def search(self, query: str) -> List[Book]:
        """Simple text search (Phase 1)"""
        query_lower = query.lower()
        return [
            book for book in self.books
            if query_lower in book.title.lower()
        ]
```

---

### Step 6: UI Components (6-8 hours)

#### 6.1 Main Window (2 hours)
**File**: `ui/main_window.py`

```python
from PyQt6.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QSplitter

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TxtBook Reader")
        self.setGeometry(100, 100, 1200, 800)
        self.setup_ui()

    def setup_ui(self):
        # Create central widget
        central = QWidget()
        self.setCentralWidget(central)

        # Create splitter for resizable panels
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Add file explorer and reader
        self.file_explorer = FileExplorer()
        self.book_reader = BookReader()

        splitter.addWidget(self.file_explorer)
        splitter.addWidget(self.book_reader)
        splitter.setSizes([280, 920])  # Initial sizes

        # Set layout
        layout = QHBoxLayout(central)
        layout.addWidget(splitter)
```

#### 6.2 File Explorer (2-3 hours)
**File**: `ui/file_explorer.py`

**Components**:
- QTreeView for file tree
- Search bar
- Import button
- Status indicators

```python
class FileExplorer(QWidget):
    book_selected = pyqtSignal(Book)  # Signal when book selected

    def __init__(self):
        super().__init__()
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Toolbar
        toolbar = QHBoxLayout()
        import_btn = QPushButton("📁 Import")
        import_btn.clicked.connect(self.import_folder)
        toolbar.addWidget(import_btn)

        # Search bar
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("搜索书名...")
        self.search_bar.textChanged.connect(self.on_search)
        layout.addLayout(toolbar)
        layout.addWidget(self.search_bar)

        # File tree
        self.file_tree = QTreeView()
        layout.addWidget(self.file_tree)
```

#### 6.3 Book Reader (2-3 hours)
**File**: `ui/book_reader.py`

**Components**:
- Header with book info
- Toolbar (font size, theme, fullscreen)
- Text display area
- Status bar

```python
class BookReader(QWidget):
    def __init__(self):
        super().__init__()
        self.current_book: Optional[Book] = None
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        # Header
        self.header = QLabel("Select a book to read")
        self.header.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(self.header)

        # Toolbar
        toolbar = QHBoxLayout()
        self.font_increase_btn = QPushButton("+A")
        self.font_decrease_btn = QPushButton("-A")
        self.theme_btn = QPushButton("🌓")
        toolbar.addWidget(self.font_increase_btn)
        toolbar.addWidget(self.font_decrease_btn)
        toolbar.addWidget(self.theme_btn)
        toolbar.addStretch()
        layout.addLayout(toolbar)

        # Text display
        self.text_display = QTextEdit()
        self.text_display.setReadOnly(True)
        layout.addWidget(self.text_display)

    def load_book(self, book: Book):
        """Load and display book content"""
        self.current_book = book
        self.header.setText(f"📖 {book.title}")

        # Load in background thread
        worker = BookLoadWorker(book)
        worker.finished.connect(self.on_book_loaded)
        worker.start()
```

---

### Step 7: Styling & Theming (1-2 hours)
**File**: `resources/styles/default.qss`

**Light Theme**:
```css
/* Main window */
QMainWindow {
    background-color: #FFFFFF;
}

/* Sidebar */
QWidget#sidebar {
    background-color: #F5F5F5;
    border-right: 1px solid #E0E0E0;
}

/* Text display */
QTextEdit {
    background-color: #FFFFFF;
    color: #333333;
    font-family: "PingFang SC";
    font-size: 16px;
    line-height: 1.8;
}

/* Buttons */
QPushButton {
    background-color: #007AFF;
    color: white;
    border: none;
    padding: 8px 16px;
    border-radius: 4px;
}

QPushButton:hover {
    background-color: #0051D5;
}
```

**Dark Theme**:
```css
QMainWindow {
    background-color: #1E1E1E;
}

QWidget#sidebar {
    background-color: #252526;
    border-right: 1px solid #3E3E42;
}

QTextEdit {
    background-color: #1E1E1E;
    color: #E0E0E0;
}
```

---

### Step 8: Application Entry Point (1 hour)
**File**: `main.py`

```python
import sys
from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow
from utils.logger import setup_logger

def main():
    # Setup logging
    logger = setup_logger()

    # Create application
    app = QApplication(sys.argv)
    app.setApplicationName("TxtBook Reader")

    # Create main window
    window = MainWindow()
    window.show()

    # Run application
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
```

---

## Testing Strategy

### Unit Tests
```python
# tests/test_encoding_detector.py
import pytest
from core.encoding_detector import EncodingDetector

def test_detect_utf8():
    detector = EncodingDetector()
    encoding = detector.detect(Path("test_utf8.txt"))
    assert encoding == "utf-8"

def test_detect_gbk():
    detector = EncodingDetector()
    encoding = detector.detect(Path("test_gbk.txt"))
    assert encoding == "gbk"
```

### Integration Tests
```python
# tests/test_import_flow.py
def test_import_folder():
    manager = FileManager()
    folder = manager.scan_directory(Path("/test/books"))
    assert folder.book_count > 0
```

---

## Performance Optimization

### Memory Management
- Use weak references for book cache
- Limit cache size (LRU eviction)
- Load large files in chunks

### UI Performance
- Use background threads for file I/O
- Debounce search input
- Lazy render file tree (virtual scrolling)

---

## Deployment

### Development
```bash
python main.py
```

### Production Build (Future)
```bash
# Install PyInstaller
pip install pyinstaller

# Build app bundle
pyinstaller --windowed --onefile \
  --name "TxtBook Reader" \
  --icon=resources/icons/app.icns \
  main.py
```

---

## Future Enhancements

### Phase 2: Enhanced Search
- Full-text indexing with Whoosh
- Search within book content
- Advanced filters

### Phase 3: RAG Integration
- Vector embeddings
- Semantic search
- Book Q&A chatbot

---

## Development Guidelines

### Code Style
- Follow PEP 8
- Use type hints
- Docstrings for all public methods
- Max line length: 100

### Git Workflow
```bash
# Feature branch
git checkout -b feature/file-explorer

# Commit changes
git add .
git commit -m "feat: implement file explorer component"

# Push and create PR
git push origin feature/file-explorer
```

### Code Review Checklist
- [ ] Code follows style guidelines
- [ ] Type hints included
- [ ] Error handling implemented
- [ ] Tests added/updated
- [ ] Documentation updated

---

## Clarification Questions

To proceed with implementation, please answer:

1. **Font Preference**: Do you have a preferred Chinese font? (PingFang SC, STHeiti, etc.)

2. **Large File Handling**: What's the typical size of your txt files? (This affects pagination strategy)

3. **Search Scope**: Should search also look inside book content, or just filenames initially?

4. **Book Metadata**: Do you want to store reading progress (last position, bookmarks)?

5. **Import Behavior**: Should imported books be copied to an app library, or referenced from original location?

---

*Implementation Document v1.0*
*Last Updated: 2026-01-17*
