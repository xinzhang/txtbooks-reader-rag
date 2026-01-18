#!/usr/bin/env python3
"""Quick demo to show chapter detection in action."""

from pathlib import Path
from core.file_manager import FileManager
from core.database import Database
from models.book import BookFolder

print("="*70)
print("CHAPTER DETECTION DEMO")
print("="*70)

# Initialize
db = Database()
fm = FileManager(db)

# Scan demo folder
demo_dir = Path("demo_books")
if demo_dir.exists():
    folder = fm.scan_directory(demo_dir)

    print(f"\n📁 Scanned folder: {folder.name}")
    print(f"📊 Total books found: {folder.book_count}\n")

    print("Books and their chapter counts:")
    print("-" * 70)

    # Display all books
    for book in fm.get_all_books(folder):
        if book.chapter_count:
            print(f"  📄 {book.title:<30} → Chapters: {book.chapter_count}")
        else:
            print(f"  📄 {book.title:<30} → No chapter info")

    print("-" * 70)
    print("\n✨ In the UI, these will display as:")
    print("-" * 70)
    for book in fm.get_all_books(folder):
        if book.chapter_count:
            print(f"  📄 {book.title} ({book.chapter_count})")
        else:
            print(f"  📄 {book.title}")

else:
    print(f"\n❌ Demo folder not found: {demo_dir}")
    print("Run 'python demo_chapter_detection.py' first to create demo files.")

db.close()
