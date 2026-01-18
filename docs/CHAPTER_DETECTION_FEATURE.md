# Chapter Detection Feature

## Overview
Added automatic chapter detection from text files and display the chapter count in the left navigation panel.

## Implementation Details

### 1. Data Model Update ([models/book.py](../models/book.py))
- Added `chapter_count: Optional[int]` field to the `Book` dataclass
- This field stores the detected number of chapters or `None` if not detected

### 2. Chapter Detection Logic ([core/file_manager.py](../core/file_manager.py))
Added `_detect_chapters()` method that:
- Scans the first 100 lines of each text file
- Searches for patterns:
  - Traditional Chinese: `章節數：120` or `章節數: 120`
  - Simplified Chinese: `章节数：120` or `章节数: 120`
- Returns the chapter count as an integer or `None` if not found

### 3. Database Schema Update ([core/database.py](../core/database.py))
- Added `chapter_count INTEGER` column to the `books` table
- Automatic migration for existing databases (ALTER TABLE)
- Updated `save_book()` method to persist chapter count

### 4. UI Display Updates ([ui/file_explorer.py](../ui/file_explorer.py))
Updated all book display methods to show chapter count:
- **Tree View**: `📄 龍寵 (120)`
- **Flat View**: `📄 龍寵 (120)`
- **Edit View**: `龍寵 (120)` (no emoji in edit mode)
- **Search Results**: `📄 龍寵 (120)`
- **Edit Search Results**: `龍寵 (120)`

## Usage

When importing text files, the system will:
1. Automatically scan the first 100 lines
2. Detect if the file contains chapter count information
3. Display the count in parentheses next to the book title

### Example Format
If a file contains:
```
章節數：120
```

It will be displayed in the navigation as:
```
📄 龍寵 (120)
```

## Testing
Run the test script to verify functionality:
```bash
python test_chapter_detection.py
```

## Benefits
- **Instant Info**: See chapter count at a glance in the navigation
- **No Manual Entry**: Automatically detected during import
- **Backward Compatible**: Files without chapter info show normally
- **Persistent**: Chapter count saved to database for future sessions

## Files Modified
1. [models/book.py](../models/book.py) - Added chapter_count field
2. [core/file_manager.py](../core/file_manager.py) - Added detection logic
3. [core/database.py](../core/database.py) - Updated schema and save methods
4. [ui/file_explorer.py](../ui/file_explorer.py) - Updated display formatting
