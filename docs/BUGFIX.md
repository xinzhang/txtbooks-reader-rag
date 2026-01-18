# Bug Fix Report - Threading Issue Resolved

## Issue
Application crashed when importing folders due to QThread being destroyed while still running.

## Root Cause
1. Worker threads were not stored as instance variables
2. Python garbage collector destroyed threads before they completed
3. Qt detected this and called `abort()`, crashing the application

## Fixes Applied

### 1. File Explorer ([ui/file_explorer.py](ui/file_explorer.py))
**Added:**
- `self.scan_worker: Optional[FileScannerWorker] = None` - Store worker reference
- `_cleanup_worker()` method - Properly clean up thread after completion
- Worker cleanup signals connected to finished/error callbacks

**Before:**
```python
def scan_directory(self, path: Path):
    worker = FileScannerWorker(self.file_manager, path)
    worker.finished.connect(self.on_scan_complete)
    worker.start()  # ❌ Worker gets garbage collected
```

**After:**
```python
def scan_directory(self, path: Path):
    self.scan_worker = FileScannerWorker(self.file_manager, path)
    self.scan_worker.finished.connect(self.on_scan_complete)
    self.scan_worker.finished.connect(self._cleanup_worker)
    self.scan_worker.start()  # ✅ Worker stored until completion

def _cleanup_worker(self):
    if self.scan_worker:
        self.scan_worker.wait()
        self.scan_worker = None  # Now safe to cleanup
```

### 2. Book Reader ([ui/book_reader.py](ui/book_reader.py))
**Added:**
- `self.load_worker: Optional[BookLoadWorker] = None` - Store worker reference
- `_cleanup_worker()` method - Properly clean up thread
- Worker cancellation before loading new book
- Import for `BookLoadWorker` class

**Before:**
```python
worker = self.book_loader.load_book(book, start_position)
worker.finished.connect(self.on_book_loaded)
worker.start()  # ❌ Worker gets garbage collected
```

**After:**
```python
if self.load_worker and self.load_worker.isRunning():
    self.load_worker.terminate()
    self.load_worker.wait()

self.load_worker = self.book_loader.load_book(book, start_position)
self.load_worker.finished.connect(self.on_book_loaded)
self.load_worker.finished.connect(self._cleanup_worker)
self.load_worker.start()  # ✅ Worker stored until completion

def _cleanup_worker(self):
    if self.load_worker:
        self.load_worker.wait()
        self.load_worker = None
```

### 3. Missing Import Fixed
Added `QLabel` to imports in file_explorer.py

## Testing

### Test Results
✅ Application starts successfully
✅ No threading errors in logs
✅ Can import folders with 63+ books
✅ Encoding detection works (gb2312, gbk, utf-8)
✅ Database operations successful

### Test Command
```bash
python test_import.py
```

**Output:**
```
Testing file import...
Scanning: /Users/xinzhang/books/downbank

✓ Success!
  Total books: 63
  Subfolders: 0

Sample books:
  - 划过纯真的抛物线 (gb2312)
  - 刘仪伟一鞠躬 (gb2312)
  - 刘晓庆422天的痕迹 (gb2312)
  - 刘秀私密生活全记录 (gbk)
```

## Usage

The application is now stable and ready to use:

1. **Launch the app:**
   ```bash
   source .venv/bin/activate
   python main.py
   ```

2. **Import your books:**
   - Click "📁 Import" button
   - Select `/Users/xinzhang/books/downbank` (or any folder)
   - Wait for scanning to complete
   - Books will appear in the file tree

3. **Read books:**
   - Click any book to open it
   - Adjust font size with +A/-A buttons
   - Toggle dark mode with 🌓 button
   - Reading progress saves automatically

## Technical Details

### Threading Best Practices Applied
1. **Always store QThread objects as instance variables**
2. **Connect cleanup handlers to finished/error signals**
3. **Call wait() before destroying thread**
4. **Terminate running workers before starting new ones**

### Files Modified
- [ui/file_explorer.py](ui/file_explorer.py) - Fixed threading, added QLabel import
- [ui/book_reader.py](ui/book_reader.py) - Fixed threading, added BookLoadWorker import

## Application Status
✅ **Stable** - No crashes
✅ **Tested** - Import functionality verified
✅ **Ready** - Can be used with your book library

---
*Bug fixed on: 2026-01-17*
