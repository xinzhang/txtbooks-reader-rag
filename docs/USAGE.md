# 🚀 Quick Start Guide - TxtBook Reader

## Running the Application

### Method 1: Direct Python
```bash
cd /Users/xinzhang/projects/llm/vibe-codes/txt-book-reader
source .venv/bin/activate
python main.py
```

### Method 2: Using the run script
```bash
cd /Users/xinzhang/projects/llm/vibe-codes/txt-book-reader
source .venv/bin/activate
python run.py
```

## First Time Setup

1. **Launch the application** using one of the methods above
2. **Import your book folder**:
   - Click the "📁 Import" button in the left sidebar
   - Navigate to `/Users/xinzhang/books/books(1)`
   - Click "Open" to import
3. **Wait for scanning** to complete (3,070 books will take 10-30 seconds)

## Using the Application

### Reading Books

1. **Browse** the file tree in the left sidebar
2. **Click** on any book to open it
3. **Adjust** settings:
   - Click **+A** to increase font size
   - Click **-A** to decrease font size
   - Click **🌓** to toggle dark/light mode

### Searching Books

1. **Type** in the search bar at the top of the sidebar
2. **Results** update in real-time as you type
3. **Click** any result to open the book

### Reading Progress

- **Automatic**: Progress is saved automatically as you scroll
- **Resume**: When you reopen a book, it resumes from your last position
- **Database**: Progress is stored in `txtbook_reader.db`

## Features Demonstrated

### ✅ Encoding Detection
The app automatically detects Chinese text encodings:
- UTF-8
- GBK
- GB18030
- Big5

### ✅ Large File Support
Files are loaded in background threads to prevent UI freezing.

### ✅ Folder Organization
Maintains your original folder structure with expandable/collapsible folders.

### ✅ Search
Fast filename search across your entire library.

### ✅ Reading Progress
Tracks your position in each book automatically.

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Cmd+Shift+I` | Import folder |
| `Cmd+Shift+D` | Toggle dark mode |
| `Cmd+Q` | Quit application |

## File Locations

- **Database**: `txtbook_reader.db` (in project directory)
- **Logs**: Printed to console (can be redirected to file)
- **Books**: Referenced from original location (not copied)

## Troubleshooting

### Application won't start
```bash
# Check dependencies
uv sync

# Verify Python version (3.11+)
python --version
```

### Books not displaying correctly
- Check file encoding in the status bar
- The app automatically detects encoding, but you can verify in the metadata bar

### Performance issues
- Large folders (1000+ books) may take longer to scan initially
- Subsequent opens are faster due to database caching

## Testing with Your Books

The application is ready to use with your book collection at:
```
/Users/xinzhang/books/books(1)
```

Your library contains:
- **3,070 txt files**
- **Total size**: ~640MB
- **Largest file**: 1.9MB
- **Subfolders**: 豆瓣评分最高的250部书, 亚马逊TOP100电子书, downbank

## Next Steps

### Future Enhancements (Phase 2)
- Full-text search within book content
- Bookmarks and annotations
- Reading statistics
- Export reading progress

### Future Enhancements (Phase 3)
- RAG (Retrieval Augmented Generation) for semantic search
- AI-powered book Q&A
- Citation and reference system

## Project Structure

```
txt-book-reader/
├── main.py                  # Application entry point
├── run.py                   # Quick start script
├── models/
│   └── book.py             # Book and ReadingProgress dataclasses
├── core/
│   ├── encoding_detector.py # Multi-stage encoding detection
│   ├── file_manager.py      # Directory scanning and import
│   ├── book_loader.py       # Background book loading
│   ├── search_engine.py     # Search functionality
│   └── database.py          # SQLite database operations
├── ui/
│   ├── main_window.py       # Main application window
│   ├── file_explorer.py     # Left sidebar file explorer
│   └── book_reader.py       # Right book reader panel
├── utils/
│   └── logger.py           # Logging setup
└── config/
    └── settings.py         # Configuration constants
```

## Support

For issues or questions:
1. Check the logs in the console output
2. Verify file permissions on your book folder
3. Ensure Python 3.11+ is installed

---

**Enjoy reading your Chinese book collection!** 📚✨
