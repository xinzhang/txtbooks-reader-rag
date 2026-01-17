#!/usr/bin/env python3
"""Test file import functionality."""

import sys
from pathlib import Path

sys.path.insert(0, '.')

from core.database import Database
from core.file_manager import FileManager

def main():
    print("Testing file import...")

    # Initialize
    db = Database()
    file_mgr = FileManager(db)

    # Test with a small subset of downbank
    test_path = Path("/Users/xinzhang/books/downbank")

    print(f"\nScanning: {test_path}")
    print("This may take a moment...\n")

    try:
        folder = file_mgr.scan_directory(test_path, recursive=True)
        books = file_mgr.get_all_books(folder)

        print(f"\n✓ Success!")
        print(f"  Total books: {len(books)}")
        print(f"  Subfolders: {len(folder.subfolders)}")

        # Show sample books
        print(f"\nSample books:")
        for book in books[:5]:
            print(f"  - {book.title} ({book.encoding})")

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()

    db.close()

if __name__ == "__main__":
    main()
