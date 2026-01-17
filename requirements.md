# 📚 Chinese Book Reader - Requirements Document

## 1. System Overview

**Application Name**: TxtBook Reader (Chinese Book Reader)
**Platform**: macOS (Python-based GUI)
**Primary Purpose**: Read, search, and manage Chinese txt format books with future RAG capabilities

---

## 2. Functional Requirements

### 2.1 Core Features (Phase 1)

#### **File Explorer Panel (Left Side)**
- **Folder Navigation**
  - Tree view structure showing book directories
  - Expandable/collapsible folders
  - Visual indicators for folders vs files

- **Book Listing**
  - Display all `.txt` files in selected directory
  - Show book metadata (filename, size, file count)
  - Multi-file selection support

- **Import Function**
  - Import entire folder structure
  - Recursive scanning of subdirectories
  - Progress indicator during import
  - Validate and index only `.txt` files

#### **Book Reader Panel (Right Side)**
- **Text Display**
  - Render Chinese text correctly (UTF-8/GBK encoding detection)
  - Clean, readable typography optimized for Chinese characters
  - Line spacing and font size adjustment

- **Navigation**
  - Scroll through document
  - Page up/down
  - Progress indicator (scroll position)

- **Reading Features**
  - Fullscreen mode
  - Dark/light theme toggle
  - Font customization (size, family)

#### **Search Functionality**
- **Book Name Search**
  - Real-time filtering as you type
  - Search across all imported directories
  - Highlight matching results
  - Support Chinese pinyin and characters

### 2.2 Future Features (Phase 2 & 3)

#### **RAG Integration (Phase 2)**
- **Semantic Search**
  - Vector embeddings for book content
  - Natural language queries ("找关于历史的书")
  - Relevant passage extraction

- **Book Q&A (Phase 3)**
  - Per-book conversational interface
  - Context-aware question answering
  - Citation generation with page references

---

## 3. User Requirements

### 3.1 Primary User Needs
1. **Browse and Navigate**
   - Easy navigation through book folders
   - Visual folder hierarchy
   - Quick access to frequently read books

2. **Read Chinese Text**
   - Proper rendering of Chinese characters
   - Support for multiple encodings (UTF-8, GBK, GB2312, GB18030)
   - Comfortable reading experience with customizable fonts

3. **Search and Discover**
   - Fast search across book names
   - Filter and sort books
   - Find books by keywords

4. **Import and Manage**
   - Add new book folders easily
   - Organize existing library
   - Maintain folder structure

### 3.2 Non-Functional Requirements

#### **Performance**
- Application startup time: < 2 seconds
- File tree rendering: < 500ms for 1000+ files
- Text file loading: < 1 second for typical files (1-5MB)
- Search response: < 100ms for filtered results

#### **Usability**
- Intuitive interface matching macOS design patterns
- Keyboard shortcuts for common operations
- Responsive UI with no freezing during file operations
- Clear visual feedback for all user actions

#### **Reliability**
- Handle corrupted or non-text files gracefully
- Automatic encoding fallback with user notification
- Crash recovery with last open book restoration
- No data loss during import operations

#### **Compatibility**
- macOS 11+ (Big Sur and later)
- Support for Chinese Simplified and Traditional characters
- Handle files up to 50MB efficiently
- Support macOS dark mode natively

---

## 4. System Requirements

### 4.1 Hardware Requirements
- **Minimum**: Mac with Apple Silicon or Intel processor, 4GB RAM
- **Recommended**: 8GB RAM for smooth operation with large libraries

### 4.2 Software Requirements
- Python 3.10+
- PyQt6 or PySide6
- macOS 11+

---

## 5. Data Requirements

### 5.1 Input Data
- **File Types**: `.txt` files (Chinese text)
- **Directory Structure**: Hierarchical folder organization
- **Encodings**: UTF-8, GBK, GB2312, GB18030, Big5

### 5.2 Output Data
- Display formatted Chinese text
- Search results with highlighting
- File metadata (size, creation date, encoding)

### 5.3 Storage Requirements
- **Application Data**:
  - User preferences and settings
  - Recently opened books list
  - Reading progress (optional future feature)
- **Cache**: Temporary storage for indexed files

---

## 6. Security & Privacy

### 6.1 Data Privacy
- All data remains local on user's machine
- No external network connections (until Phase 3 RAG feature)
- No user tracking or analytics

### 6.2 File System Access
- Read-only access to book files
- No modification of original files
- User-controlled import process

---

## 7. Accessibility

### 7.1 Visual Accessibility
- Scalable font sizes
- High contrast mode support
- Clear visual indicators for selected items

### 7.2 Keyboard Accessibility
- Full keyboard navigation
- Shortcut keys for common actions
- Tab order consistency

---

## 8. Localization

### 8.1 Primary Language
- **Interface**: Simplified Chinese (中文简体)
- **Secondary**: English (optional future support)

### 8.2 Date/Number Formats
- Use system locale settings
- File sizes in human-readable format (KB, MB, GB)
- Dates in local format

---

## 9. Error Handling

### 9.1 File Access Errors
- Permission denied: Show clear error message
- File not found: Update library index
- Corrupted file: Skip with notification

### 9.2 Encoding Errors
- Automatic fallback to next encoding
- User notification when encoding detection fails
- Manual encoding selection option

### 9.3 Import Errors
- Invalid file types: Skip with warning
- Interrupted import: Support resumption
- Duplicate handling: Skip or rename option

---

*Requirements Document v1.0*
*Last Updated: 2026-01-17*
