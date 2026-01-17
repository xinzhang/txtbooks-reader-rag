# TxtBook Reader 📚

A professional Chinese book reader application built with Python and PyQt6.

## Features

- 📖 **Read Chinese txt files** with automatic encoding detection (UTF-8, GBK, GB18030, Big5)
- 📁 **File explorer** with folder tree navigation
- 🔍 **Search** books by filename and metadata
- 📊 **Reading progress tracking** with SQLite database
- 🌓 **Dark/Light theme** support
- ⚡ **Fast loading** with background threading
- 🔤 **Customizable fonts** (size and family)

## Installation

### Requirements

- macOS 11+ (Big Sur or later)
- Python 3.11+

### Setup

1. Clone the repository:
```bash
cd txt-book-reader
```

2. Install dependencies:
```bash
uv sync
```

3. Run the application:
```bash
python main.py
```

## Usage

### Import Books

1. Click the "📁 Import" button
2. Select a folder containing your txt books
3. The app will scan and index all txt files

### Read Books

1. Browse the file tree in the left sidebar
2. Click on a book to open it in the reader panel
3. Use the toolbar buttons to:
   - **+A / -A**: Increase/decrease font size
   - **🌓**: Toggle dark/light mode

### Search

- Type in the search bar to filter books by filename
- Results update in real-time as you type

### Keyboard Shortcuts

- **Cmd+Shift+I**: Import folder
- **Cmd+Shift+D**: Toggle dark mode
- **Cmd+Q**: Quit application

## Project Structure

```
txt-book-reader/
├── main.py              # Application entry point
├── models/              # Data models (Book, BookFolder)
├── core/                # Business logic
│   ├── encoding_detector.py  # Chinese encoding detection
│   ├── file_manager.py        # File scanning and import
│   ├── book_loader.py         # Book loading with threading
│   ├── search_engine.py       # Search functionality
│   └── database.py            # SQLite database
├── ui/                  # User interface
│   ├── main_window.py   # Main window
│   ├── file_explorer.py # Left sidebar
│   └── book_reader.py   # Right reader panel
├── utils/               # Utilities
└── config/              # Configuration
```

## Technical Details

### Encoding Detection

The app uses a multi-stage approach to detect Chinese text encodings:

1. **BOM detection**: Check for Byte Order Mark
2. **chardet library**: Statistical encoding detection
3. **Fallback**: Try common encodings (UTF-8 → GBK → GB18030 → Big5)

### Database

Reading progress is stored in a SQLite database (`txtbook_reader.db`):

- Books table: Book metadata
- Reading progress table: Last position, percentage complete
- Bookmarks table: User bookmarks (future feature)

### Performance

- Files are loaded in background threads to keep UI responsive
- Large files are handled with chunked reading (100KB chunks)
- Database indexes for fast queries

## Configuration

Edit `config/settings.py` to customize:

- Default font and size
- Encoding fallbacks
- Cache size
- UI dimensions

## Future Enhancements

- [ ] Full-text search within book content
- [ ] Bookmarks and annotations
- [ ] RAG integration for semantic search
- [ ] Book Q&A with LLM
- [ ] Export reading statistics

## License

MIT License

## Credits

Built with ❤️ using PyQt6 and Python
