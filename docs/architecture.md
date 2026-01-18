# 🏗️ Chinese Book Reader - Architecture Document

## 3. Technical Architecture

### 3.1 Technology Stack

#### **GUI Framework**
**Recommendation: PyQt6 or PySide6**
- ✅ Native macOS look and feel
- ✅ Excellent Unicode/Chinese text support
- ✅ Rich text rendering engine
- ✅ Cross-platform compatibility
- ✅ Professional widget set

**Alternative: CustomTkinter**
- ✅ Lightweight
- ✅ Modern UI
- ⚠️ Less professional appearance

#### **Core Libraries**
```
PyQt6/PySide6           # GUI framework
chardet                 # Encoding detection (GBK/UTF-8/GB18030)
watchdog                # File system monitoring (optional)
Whoosh                  # Full-text search index (Phase 1)
sentence-transformers   # RAG embeddings (Phase 2)
chromadb                # Vector database (Phase 2)
```

### 3.2 System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Presentation Layer                    │
│  ┌──────────────────┐         ┌─────────────────────┐  │
│  │  File Explorer   │         │    Book Reader      │  │
│  │  - TreeView      │         │    - QTextEdit      │  │
│  │  - SearchBar     │         │    - Toolbar        │  │
│  │  - ImportButton  │         │    - StatusBar      │  │
│  └──────────────────┘         └─────────────────────┘  │
└─────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────┐
│                      Business Layer                      │
│  ┌──────────────┐  ┌─────────────┐  ┌──────────────┐  │
│  │FileManager   │  │SearchEngine │  │ReaderEngine  │  │
│  │- scan()      │  │- index()    │  │- load()      │  │
│  │- import()    │  │- query()    │  │- render()    │  │
│  └──────────────┘  └─────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────┐
│                       Data Layer                         │
│  ┌──────────────┐  ┌─────────────┐  ┌──────────────┐  │
│  │FileSystem    │  │IndexDB      │  │ConfigStore   │  │
│  │(txt files)   │  │(Whoosh)     │  │(JSON/YAML)   │  │
│  └──────────────┘  └─────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
```

### 3.3 Module Structure

```
txt-book-reader/
├── main.py                      # Application entry point
├── config/
│   ├── __init__.py
│   └── settings.py              # Configuration constants
├── ui/
│   ├── __init__.py
│   ├── main_window.py           # Main application window
│   ├── file_explorer.py         # Left panel (file tree)
│   ├── book_reader.py           # Right panel (text viewer)
│   ├── search_bar.py            # Search component
│   └── widgets/                 # Custom UI components
│       ├── __init__.py
│       └── book_tree.py
├── core/
│   ├── __init__.py
│   ├── file_manager.py          # File scanning & import
│   ├── encoding_detector.py     # Chinese encoding detection
│   ├── book_loader.py           # Load & parse txt files
│   └── search_engine.py         # Search indexing
├── models/
│   ├── __init__.py
│   └── book.py                  # Book data model
├── utils/
│   ├── __init__.py
│   ├── logger.py                # Logging utilities
│   └── validators.py            # File validation
└── resources/
    ├── icons/                   # UI icons
    └── styles/
        └── default.qss          # Qt stylesheet
```

---

## 4. Data Models

### 4.1 Book Model
```python
@dataclass
class Book:
    id: str                      # Unique identifier
    title: str                   # Filename
    path: Path                   # Full file path
    size: int                    # File size in bytes
    encoding: str                # Detected encoding (UTF-8, GBK, etc.)
    created_at: datetime         # File creation time
    modified_at: datetime        # Last modified time
    content_preview: str         # First 500 chars for preview
    metadata: dict               # Additional metadata
```

### 4.2 Folder Structure Model
```python
@dataclass
class BookFolder:
    path: Path                   # Folder path
    name: str                    # Display name
    subfolders: List[BookFolder] # Nested folders
    books: List[Book]            # Books in this folder
    book_count: int              # Total books (recursive)
```

### 4.3 Application State Model
```python
@dataclass
class AppState:
    library_path: Path           # Root library directory
    folders: List[BookFolder]    # Indexed folder structure
    current_book: Optional[Book] # Currently open book
    search_query: str            # Current search query
    theme: str                   # 'light' or 'dark'
    recent_books: List[Book]     # Recently opened books
```

---

## 5. Key Technical Challenges & Solutions

### 5.1 Chinese Text Encoding Detection
**Problem**: Chinese files can be GBK, GB2312, GB18030, UTF-8, or Big5

**Solution**:
```python
# Multi-stage detection
1. Check BOM (Byte Order Mark)
2. Use chardet library with confidence threshold
3. Fallback: Try common encodings (UTF-8 → GBK → GB18030)
4. Validate by checking for valid Chinese character ranges
```

**Implementation Approach**:
```python
class EncodingDetector:
    FALLBACK_ENCODINGS = ['utf-8', 'gbk', 'gb18030', 'big5', 'gb2312']

    def detect(self, file_path: Path) -> str:
        # Stage 1: Check BOM
        encoding = self._check_bom(file_path)
        if encoding:
            return encoding

        # Stage 2: Use chardet
        encoding = self._chardet_detect(file_path)
        if encoding and self._validate_encoding(file_path, encoding):
            return encoding

        # Stage 3: Try fallback encodings
        for enc in self.FALLBACK_ENCODINGS:
            if self._validate_encoding(file_path, enc):
                return enc

        raise EncodingError("Unable to detect file encoding")
```

### 5.2 Performance with Large Files
**Problem**: Some txt files may be very large (10MB+)

**Solution**:
- **Lazy Loading**: Read file in chunks (e.g., 100KB pages)
- **Memory-Mapped Files**: Use `mmap` for random access
- **Background Threading**: Load files in worker threads
- **Caching**: Cache recently opened books in memory

**Implementation Approach**:
```python
class BookLoader:
    CHUNK_SIZE = 102400  # 100KB chunks

    def load_book(self, book: Book):
        # Use QThread for background loading
        worker = BookLoadWorker(book)
        worker.finished.connect(self._on_book_loaded)
        worker.start()

    def read_chunk(self, file_path: Path, offset: int, size: int):
        with open(file_path, 'rb') as f:
            f.seek(offset)
            return f.read(size)
```

### 5.3 Search Performance
**Problem**: Fast search across thousands of files

**Solution (Phase 1)**:
- **Whoosh Full-Text Search Index**: Index book filenames and metadata
- **Real-time Filtering**: Debounced search with < 100ms response
- **Incremental Results**: Show partial results while typing

**Implementation Approach**:
```python
class SearchEngine:
    def __init__(self):
        self.index = self._create_index()

    def index_books(self, books: List[Book]):
        writer = self.index.writer()
        for book in books:
            writer.add_document(
                title=book.title,
                path=str(book.path),
                content=book.content_preview
            )
        writer.commit()

    def search(self, query: str) -> List[Book]:
        with self.index.searcher() as searcher:
            query_parser = QueryParser("title", self.index.schema)
            results = searcher.search(query_parser.parse(query))
            return [self._book_from_hit(hit) for hit in results]
```

**Solution (Phase 2 - RAG)**:
- **Vector Embeddings**: Use sentence-transformers for semantic search
- **ChromaDB**: Vector database for similarity search
- **Hybrid Search**: Combine keyword and semantic search

### 5.4 Thread Safety
**Problem**: UI updates from background threads

**Solution**:
- Use Qt's signal/slot mechanism for thread communication
- Keep UI operations on main thread
- Worker threads for file I/O and encoding detection

**Implementation Pattern**:
```python
class FileScannerWorker(QThread):
    progress = pyqtSignal(int)
    finished = pyqtSignal(list)

    def run(self):
        books = []
        for i, file_path in enumerate(self.files_to_scan):
            book = self._scan_file(file_path)
            books.append(book)
            self.progress.emit(i + 1)
        self.finished.emit(books)
```

### 5.5 Memory Management
**Problem**: Managing large number of books in memory

**Solution**:
- **Lazy Loading**: Only load book contents when opened
- **LRU Cache**: Cache only recently accessed books
- **Weak References**: Use weak references for book metadata
- **Pagination**: Load large files in pages

---

## 6. Component Interaction Diagrams

### 6.1 File Import Flow
```
User clicks Import Button
    ↓
UI: Folder Selection Dialog
    ↓
FileManager: Scan Directory
    ↓
EncodingDetector: Detect File Encodings
    ↓
SearchEngine: Index Books
    ↓
UI: Update File Tree
    ↓
UI: Show Import Complete
```

### 6.2 Book Reading Flow
```
User clicks Book in File Tree
    ↓
UI: Show Loading Indicator
    ↓
BookLoader: Load File (Background Thread)
    ↓
EncodingDetector: Detect Encoding
    ↓
BookLoader: Read & Decode Content
    ↓
UI: Render Text (Main Thread)
    ↓
UI: Update Status Bar
```

### 6.3 Search Flow
```
User types in Search Bar
    ↓
Debounce: Wait 300ms
    ↓
SearchEngine: Query Index
    ↓
SearchEngine: Filter Results
    ↓
UI: Highlight Matches
    ↓
UI: Update File Tree
```

---

## 7. Error Handling Architecture

### 7.1 Error Categories
1. **File System Errors**: Permission denied, file not found
2. **Encoding Errors**: Unable to detect encoding, invalid encoding
3. **UI Errors**: Rendering failures, layout issues
4. **Performance Errors**: Timeout, memory exceeded

### 7.2 Error Handling Strategy
```python
class AppError(Exception):
    """Base exception for application errors"""
    pass

class FileSystemError(AppError):
    """File system related errors"""
    pass

class EncodingError(AppError):
    """Encoding detection errors"""
    pass

class ErrorHandler:
    def handle_error(self, error: Exception, context: dict):
        # Log error
        logger.error(f"{context}: {error}")

        # Show user-friendly message
        self._show_error_message(error)

        # Attempt recovery
        self._attempt_recovery(error, context)
```

---

## 8. Testing Strategy

### 8.1 Unit Tests
- Encoding detection with various Chinese encodings
- File scanning and validation
- Search indexing and querying
- Book model serialization

### 8.2 Integration Tests
- End-to-end file import flow
- Book loading and rendering
- Search functionality
- UI component interaction

### 8.3 Performance Tests
- Large file handling (50MB+ files)
- Large library performance (10000+ books)
- Search response time
- Memory usage profiling

---

## 9. Deployment Architecture

### 9.1 Development Environment
```bash
# Virtual environment setup
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run application
python main.py
```

### 9.2 Production Build (Future)
- Use `PyInstaller` or `cx_Freeze` for packaging
- Create macOS app bundle (.app)
- Code signing for distribution
- Notarization for macOS 11+

---

## 10. Scalability Considerations

### 10.1 Current Limitations
- Single-user application
- Local file system only
- No cloud sync

### 10.2 Future Scalability
- Support for network file systems
- Cloud storage integration
- Multi-device sync
- Database backend for large libraries

---

*Architecture Document v1.0*
*Last Updated: 2026-01-17*
