# Edit View Feature - v1.3

## Overview
The Edit View feature provides a powerful batch file management interface for deleting multiple books at once. This feature is designed for efficient library cleanup and management.

## Features

### 1. Edit View Mode
- **Access**: Click the "Edit View" radio button in the view switcher (next to Tree View and Flat View)
- **Visual Indicators**:
  - Books display with checkbox icons: `☐` (unchecked) or `☑` (checked)
  - Folders are shown but not selectable (displayed as `📂 folder name`)
  - Red delete button appears at the top: `🗑️ Delete Selected`

### 2. Multi-Selection Methods

#### Click to Toggle
- Click any book to toggle its selection state
- Checkbox icon updates: `☐` → `☑` or `☑` → `☐`

#### Shift+Click for Range Selection
- Click one book to set the start point
- Hold `Shift` and click another book to select all books in between
- This is useful for quickly selecting consecutive books

### 3. Delete Functionality

#### Delete Button Behavior
- **No selection**: Button shows "🗑️ Delete Selected" and is disabled (grayed out)
- **With selection**: Button shows "🗑️ Delete Selected (N)" where N is the count
- Button is red with white text for visibility

#### Deletion Process
When you click the delete button:
1. **Immediate deletion** - No confirmation dialog (as requested)
2. **Files deleted from disk** - Actual `.txt` files are removed from your storage
3. **Database cleanup** - All associated data is removed:
   - Book metadata
   - Reading progress
   - Book preferences (font size, line spacing, etc.)
   - Bookmarks
4. **Library refresh** - The file tree is automatically rescanned to reflect changes

#### Status Updates
- Status label shows "Deleted N files" after successful deletion
- Failed deletions are logged but don't stop the process
- Examples of failures:
  - File doesn't exist on disk
  - Permission issues
  - File in use by another process

### 4. UI Behavior

#### Mode Switching
- **Switching to Edit View**:
  - Search bar becomes disabled (edit mode doesn't support search)
  - Delete button becomes visible
  - Tree switches to multi-selection mode
  - Previous selections are cleared

- **Switching away from Edit View**:
  - Delete button is hidden
  - Search bar is re-enabled
  - Tree returns to single-selection mode
  - All selections are cleared

#### Tree Structure
- Folders are displayed at the top (not selectable)
- Books are displayed below folders in tree hierarchy
- Tree is auto-expanded to show all content
- Folders help organize but can't be deleted in Edit View

## Technical Implementation

### Database Changes
Two new methods in `core/database.py`:

```python
def delete_book(book_id: str) -> bool:
    """Delete a single book and all associated data"""

def delete_books(book_ids: list[str]) -> bool:
    """Delete multiple books in batch"""
```

### UI Components

#### File Explorer (`ui/file_explorer.py`)
- **State tracking**:
  - `edit_mode_selected_books: set[str]` - Tracks selected book IDs
  - `last_clicked_index` - For Shift+Click range selection
  - `view_mode = "edit"` - New view mode

- **Key methods**:
  - `populate_edit_tree()` - Builds tree with checkboxes
  - `on_edit_item_clicked()` - Handles clicks and Shift+Click
  - `delete_selected_books()` - Performs deletion
  - `update_delete_button()` - Updates button text/count
  - `_collect_book_indices()` - Helper for range selection

### Selection Logic
1. **Single click**: Toggle checkbox state
2. **Shift+Click**: Select range between last click and current click
3. **Book indices**: Flat list of all book positions for range calculation
4. **Visual feedback**: Checkbox icons update immediately

### File Deletion
```python
# Delete from disk
book.path.unlink()  # Remove actual file

# Delete from database
database.delete_books(book_ids)  # Remove metadata

# Refresh library
scan_directory(current_library_path)  # Rebuild tree
```

## Usage Example

### Scenario: Delete multiple books from a series

1. **Open Edit View**
   - Click "Edit View" radio button
   - Wait for tree to rebuild with checkboxes

2. **Select books**
   - Click first book: `☐ Book 1` → `☑ Book 1`
   - Hold `Shift` and click last book: `☐ Book 10` → `☑ Book 10`
   - All books 1-10 are now selected

3. **Verify selection**
   - Delete button shows: `🗑️ Delete Selected (10)`
   - Tree shows checkboxes with `☑` icons

4. **Delete**
   - Click `🗑️ Delete Selected (10)`
   - Files are immediately deleted from disk
   - Database records are removed
   - Library refreshes automatically
   - Status shows: "Deleted 10 files"

## Safety Notes

⚠️ **Permanent Deletion**
- Files are deleted from disk - **NO RECOVERY MECHANISM**
- No confirmation dialog (by design)
- No trash/recycle bin intermediate step

✅ **Best Practices**
- Use Edit View for cleanup of unwanted books
- Verify your selection before clicking delete
- Consider backing up important books before deletion

🔒 **What Gets Deleted**
- The actual `.txt` file from your filesystem
- Reading progress and preferences
- Bookmarks
- Database metadata

## Future Enhancements (Potential)

- **Undo functionality**: Restore recently deleted books
- **Recycle bin**: Move to temporary folder before permanent deletion
- **Confirmation dialog**: Optional confirmation before deletion
- **Filter by**: Select all by author, date, size, etc.
- **Preview**: Show book details before selection

## Files Modified

1. `core/database.py` - Added `delete_book()` and `delete_books()` methods
2. `ui/file_explorer.py` - Added Edit View mode, checkbox UI, deletion logic

## Testing

The Edit View feature has been implemented and tested with:
- ✅ 548 books across multiple folders
- ✅ Click to toggle selection
- ✅ Shift+Click range selection
- ✅ Delete button with count
- ✅ File deletion from disk
- ✅ Database cleanup
- ✅ Library refresh

The application successfully deletes books and updates the file tree in real-time.

---
*Edit View Feature v1.3 | Batch file deletion | Multi-selection with checkboxes*