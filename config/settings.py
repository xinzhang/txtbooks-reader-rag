"""Application configuration."""

from pathlib import Path


# App metadata
APP_NAME = "TxtBook Reader"
APP_VERSION = "1.0.0"

# File settings
SUPPORTED_EXTENSIONS = {".txt"}
MAX_FILE_SIZE_MB = 50
CHUNK_SIZE = 102400  # 100KB chunks for large files

# Reading settings
DEFAULT_FONT = "PingFang SC"
DEFAULT_FONT_SIZE = 16
MIN_FONT_SIZE = 10
MAX_FONT_SIZE = 32
LINE_SPACING = 1.8

# Encoding settings
AUTO_DETECT_ENCODING = True
FALLBACK_ENCODINGS = ["utf-8", "gbk", "gb18030", "big5", "gb2312"]

# Database settings
DATABASE_NAME = "txtbook_reader.db"
DATABASE_PATH = Path.home() / ".txtbook_reader" / DATABASE_NAME

# Search settings
SEARCH_DEBOUNCE_MS = 300
MAX_SEARCH_RESULTS = 100

# UI settings
DEFAULT_WINDOW_WIDTH = 1200
DEFAULT_WINDOW_HEIGHT = 800
MIN_WINDOW_WIDTH = 800
MIN_WINDOW_HEIGHT = 600
SIDEBAR_WIDTH = 280
SIDEBAR_MIN_WIDTH = 200
SIDEBAR_MAX_WIDTH = 400

# Cache settings
CACHE_SIZE_MB = 500
MAX_RECENT_BOOKS = 10
