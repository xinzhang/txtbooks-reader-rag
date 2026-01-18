# 🎨 Chinese Book Reader - UI/UX Design Document

## 6. UI/UX Design

### 6.1 Window Layout
```
┌──────────────────────────────────────────────────────────┐
│  TxtBook Reader                    [_] [□] [×]           │
├──────────────────────────────────────────────────────────┤
│  📁 Import  🔍 [Search books...]    ⚙️ Settings           │
├───────────────┬──────────────────────────────────────────┤
│               │                                          │
│ 📂 books(1)   │     📖 《活着就为改变世界》              │
│  ├─ 豆瓣250   │     ────────────────────────────         │
│  │   ├─ 三体  │                                          │
│  │   └─ ...   │     [Book content displayed here]        │
│  ├─ 亚马逊TOP │                                          │
│  └─ downbank  │     这是一本关于史蒂夫·乔布斯传记...     │
│               │                                          │
│ 🔍 Search:    │     [Scrollable text area]               │
│ [________]    │                                          │
│               │                                          │
│ 127 books     │     Line 1 of 3,456                      │
├───────────────┴──────────────────────────────────────────┤
│ Ready | UTF-8 | Book: 活着就为改变世界.txt                │
└──────────────────────────────────────────────────────────┘
```

### 6.2 Color Scheme (Light/Dark Modes)
**Light Mode**:
- Background: `#FFFFFF`
- Sidebar: `#F5F5F5`
- Text: `#333333`
- Accent: `#007AFF` (Apple blue)
- Border: `#E0E0E0`
- Selection: `#007AFF` with 20% opacity

**Dark Mode**:
- Background: `#1E1E1E`
- Sidebar: `#252526`
- Text: `#E0E0E0`
- Accent: `#0A84FF`
- Border: `#3E3E42`
- Selection: `#0A84FF` with 20% opacity

### 6.3 Typography
- **Font**: "PingFang SC", "Microsoft YaHei", or system default Chinese font
- **Size**: 14-18px (user adjustable)
- **Line Height**: 1.8 for better Chinese text readability
- **Font Weight**: Regular (400) for body, Medium (500) for UI elements

---

## Component Design Specifications

### 6.4 File Explorer Panel (Left Sidebar)

#### **Visual Design**
- **Width**: 280px (resizable, min 200px, max 400px)
- **Background**: Sidebar color (light/dark mode)
- **Border**: Right border 1px
- **Padding**: 8px

#### **File Tree Component**
```
┌─ File Tree ─────────────────────────────┐
│                                         │
│ 📂 books(1)                             │
│   📂 豆瓣评分最高的250部书               │
│     📄 三体.txt                          │
│     📄 活着就为改变世界.txt              │
│   📂 亚马逊TOP100电子书                  │
│     📂 亚马逊TOP100                      │
│       📄 史蒂夫·乔布斯传.txt             │
│                                         │
└─────────────────────────────────────────┘
```

**Features**:
- **Folder Icons**: Use system folder icons
- **File Icons**: Document icon for txt files
- **Selection**: Blue highlight on selected item
- **Hover**: Subtle background color change
- **Expand/Collapse**: Chevron indicators (▶ / ▼)
- **Indentation**: 20px per nesting level

**Interactions**:
- Single click: Select item
- Double click: Open book (file) or toggle folder
- Right click: Context menu (Open, Reveal in Finder, Get Info)
- Arrow keys: Navigate tree
- Enter key: Open selected item

#### **Search Bar (in Sidebar)**
```
┌─ Search ───────────────────────────────┐
│ 🔍 [Search books...]                   │
└────────────────────────────────────────┘
```

**Features**:
- **Placeholder**: "搜索书名..."
- **Debounce**: 300ms delay before search
- **Clear Button**: X button to clear search
- **Real-time Filtering**: Update tree as you type
- **Keyboard Shortcut**: ⌘+F focus search bar

### 6.5 Book Reader Panel (Right Main Area)

#### **Visual Design**
- **Background**: Main background color
- **Padding**: 20px
- **Max Width**: 800px (centered)
- **Line Spacing**: 1.8x font size

#### **Header Bar**
```
┌─ Book Header ──────────────────────────┐
│ 📖 活着就为改变世界                    │
│ 史蒂夫·乔布斯传 | 2.3 MB | UTF-8        │
├────────────────────────────────────────┤
│ [+A] [-A] [🌓] [⛶]                     │
└────────────────────────────────────────┘
```

**Features**:
- **Title**: Book filename (without extension)
- **Metadata Bar**: Author (if available), file size, encoding
- **Toolbar**:
  - `+A` / `-A`: Increase/decrease font size
  - `🌓`: Toggle dark/light mode
  - `⛶`: Toggle fullscreen

#### **Text Display Area**
```
┌─ Content ──────────────────────────────┐
│                                         │
│  这是一本关于史蒂夫·乔布斯传记的书...    │
│                                         │
│  第一章：童年时代                        │
│                                         │
│  史蒂夫·乔布斯于1955年出生于加利福尼亚... │
│                                         │
│  [Continued text...]                    │
│                                         │
└─────────────────────────────────────────┘
```

**Features**:
- **Font**: PingFang SC, 16px default
- **Line Height**: 1.8
- **Paragraph Spacing**: 8px
- **Justification**: Left-aligned (better for Chinese)
- **Scroll**: Smooth scrolling with momentum
- **Text Selection**: Standard text selection with copy
- **Context Menu**: Copy, Lookup, Share

**Reading Features**:
- **Scroll Position**: Remember last position
- **Progress Indicator**: "Line 1 of 3,456" in status bar
- **Fullscreen**: Hide all UI except text (ESC to exit)
- **Focus Mode**: Fade out UI after 3 seconds of inactivity

### 6.6 Status Bar

```
┌─ Status Bar ────────────────────────────┐
│ Ready | UTF-8 | Book: 活着就为改变世界  │
└──────────────────────────────────────────┘
```

**Features**:
- **Left**: Current status ("Ready", "Loading...", "Indexed 127 books")
- **Center**: Detected encoding
- **Right**: Current book name

### 6.7 Import Dialog

```
┌─ Import Books ─────────────────────────┐
│                                         │
│  Select folder to import:               │
│                                         │
│  [📁 Choose Folder...]                  │
│                                         │
│  ☑ Include subfolders                  │
│  ☑ Only .txt files                     │
│  ☐ Move files to library               │
│                                         │
│  ┌─────────────────────────────────┐   │
│  │ Progress: Scanning...          │   │
│  │ ████████░░░░░░░░░░░ 45%        │   │
│  │ Found: 234 files               │   │
│  └─────────────────────────────────┘   │
│                                         │
│           [Cancel]  [Import]            │
│                                         │
└─────────────────────────────────────────┘
```

**Features**:
- **Folder Selection**: Native macOS folder picker
- **Options**:
  - Include subfolders (default: checked)
  - Only .txt files (default: checked, disabled)
  - Move files to library (default: unchecked)
- **Progress**: Real-time progress during import
- **Cancellable**: Allow cancel during import

---

## Interaction Design

### 6.8 Keyboard Shortcuts

| Action | Shortcut | Description |
|--------|----------|-------------|
| Open Book | ⌘+O | File open dialog |
| Import Folder | ⌘+Shift+I | Import folder dialog |
| Search | ⌘+F | Focus search bar |
| Increase Font | ⌘++ | Larger text |
| Decrease Font | ⌘+- | Smaller text |
| Toggle Dark Mode | ⌘+Shift+D | Switch theme |
| Fullscreen | ⌘+Control+F | Toggle fullscreen |
| Quit | ⌘+Q | Quit application |
| Preferences | ⌘+, | Open settings |

### 6.9 User Workflows

#### **Workflow 1: Import and Read**
```
1. User clicks "Import" button
2. Selects book folder
3. App scans and indexes files
4. File tree shows imported structure
5. User clicks on book
6. Book opens in reader panel
7. User adjusts font size/theme as needed
8. User reads content with scrolling
```

#### **Workflow 2: Search and Open**
```
1. User types in search bar
2. File tree filters in real-time
3. Matching books are highlighted
4. User clicks on desired book
5. Book opens in reader panel
```

#### **Workflow 3: Browse Library**
```
1. User explores folder tree
2. Expands folders of interest
3. Scans through book list
4. Double-clicks book to open
5. Book opens in reader panel
```

---

## Responsive Design

### 6.10 Window Size States

#### **Minimum Size** (800x600)
- Sidebar collapses to 200px
- Reader panel adjusts to remaining space
- Toolbar remains accessible

#### **Recommended Size** (1200x800)
- Optimal layout for reading
- Sidebar at default 280px
- Comfortable text width

#### **Fullscreen**
- Sidebar: Hidden (toggle with ⌘+Shift+H)
- Reader: Full screen with centered content
- Controls: Auto-hide, show on hover

---

## Accessibility Design

### 6.11 Visual Accessibility
- **Font Scaling**: Support 12px to 32px font sizes
- **High Contrast Mode**: Option for higher contrast colors
- **Focus Indicators**: Clear focus rings for keyboard navigation
- **Color Blindness**: Ensure information not solely color-dependent

### 6.12 Keyboard Accessibility
- **Full Keyboard Control**: All features accessible via keyboard
- **Logical Tab Order**: Natural navigation flow
- **Shortcut Hints**: Show shortcuts in tooltips
- **Mnemonics**: Underlined letters in buttons

### 6.13 Screen Reader Support
- **Semantic Labels**: Proper labels for all UI elements
- **Aria Attributes**: ARIA labels for complex widgets
- **Status Announcements**: Progress and state changes announced
- **Tree Navigation**: Proper tree view semantics

---

## Animation & Transitions

### 6.14 Micro-interactions
- **Button Hover**: 200ms fade background change
- **Selection**: 150ms fade to highlight color
- **Folder Expand**: 200ms slide animation
- **Search**: 300ms debounce, 150ms fade in results
- **Theme Switch**: 300ms crossfade between themes

### 6.15 Loading States
- **Import Progress**: Smooth progress bar animation
- **Book Loading**: Spinner or skeleton screen
- **Search**: Subtle "searching..." indicator

---

## Icon Design

### 6.16 Icon Set
Use system icons (SF Symbols) where possible:
- **Folder**: `folder.fill`
- **File**: `doc.text.fill`
- **Search**: `magnifyingglass`
- **Import**: `square.and.arrow.down`
- **Settings**: `gearshape`
- **Fullscreen**: `arrow.up.left.and.arrow.down.right`
- **Sun**: `sun.max.fill`
- **Moon**: `moon.fill`

Custom icons if needed:
- Book reader icon for app
- Encoding status icons
- Navigation arrows

---

## Error States & Feedback

### 6.17 Error Messages
```
┌─ Error ────────────────────────────────┐
│  ⚠️  Unable to open file               │
│                                         │
│  The file "book.txt" could not be read  │
│  because the encoding could not be      │
│  detected.                              │
│                                         │
│  [Try Another Encoding]  [Cancel]       │
└─────────────────────────────────────────┘
```

### 6.18 Success Feedback
- **Toast Notifications**: "Imported 127 books successfully"
- **Status Bar Updates**: "Ready", "Loading...", "Complete"
- **Progress Indicators**: During import and file operations

---

## Design System

### 6.19 Spacing Scale
- **XS**: 4px
- **S**: 8px
- **M**: 16px
- **L**: 24px
- **XL**: 32px
- **XXL**: 48px

### 6.20 Border Radius
- **Small**: 4px (buttons, inputs)
- **Medium**: 8px (panels, cards)
- **Large**: 12px (dialogs)

### 6.21 Shadows
- **Subtle**: `0 1px 3px rgba(0,0,0,0.1)`
- **Medium**: `0 4px 6px rgba(0,0,0,0.1)`
- **Strong**: `0 10px 20px rgba(0,0,0,0.15)`

---

## Future Enhancements

### 6.22 Advanced Reader Features (Phase 2)
- **Bookmarks**: Save and jump to positions
- **Highlights**: Mark and annotate text
- **Reading Progress**: Visual progress bar
- **Table of Contents**: Auto-generated from headers

### 6.23 Advanced UI (Phase 3)
- **Split View**: Compare two books side by side
- **Book Info Panel**: Metadata and statistics
- **Cover Images**: Display book covers if available
- **Library Grid**: Grid view alternative to tree view

---

*Design Document v1.0*
*Last Updated: 2026-01-17*
