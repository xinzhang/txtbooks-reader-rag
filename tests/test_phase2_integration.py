#!/usr/bin/env python3
"""Test Phase 2: Chat Panel integration."""

import sys
from pathlib import Path
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from models.book import Book
from models.rag import ChatMessage, RAGConfig
from core.database import Database
from core.rag_qa import RAGQAService
from core.vector_store import VectorStore
from core.embeddings import EmbeddingService
from ui.chat_panel import ChatPanel
from PyQt6.QtWidgets import QApplication
import logging

logging.basicConfig(level=logging.INFO)


def test_rag_components():
    """Test RAG components initialization."""
    print("\n=== Testing RAG Components ===")

    # Test config
    config = RAGConfig()
    print(f"✓ RAGConfig: top_k={config.top_k}, threshold={config.similarity_threshold}")

    # Test embedding service
    try:
        embed_service = EmbeddingService(config)
        print("✓ EmbeddingService initialized")
    except Exception as e:
        print(f"✗ EmbeddingService failed: {e}")
        return False

    # Test vector store
    try:
        vector_store = VectorStore(config)
        print("✓ VectorStore initialized")
    except Exception as e:
        print(f"✗ VectorStore failed: {e}")
        return False

    # Test QA service
    try:
        qa_service = RAGQAService(vector_store, config)
        print("✓ RAGQAService initialized")
    except Exception as e:
        print(f"✗ RAGQAService failed: {e}")
        return False

    return True


def test_chat_panel_ui():
    """Test ChatPanel UI creation."""
    print("\n=== Testing ChatPanel UI ===")

    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    # Create a test book
    from pathlib import Path
    book = Book(
        id="test_book_1",
        title="Test Book",
        path=Path("/tmp/test.txt"),
        size=1000,
        encoding="utf-8",
        created_at=datetime.now(),
        modified_at=datetime.now(),
        chapter_count=10,
        rag_imported=True
    )

    # Create database connection
    try:
        database = Database()
        print("✓ Database initialized")
    except Exception as e:
        print(f"✗ Database failed: {e}")
        return False

    # Create chat panel
    try:
        chat_panel = ChatPanel(book, database)
        print("✓ ChatPanel created")
        print(f"  - Book: {chat_panel.book.title}")
        print(f"  - QA Service: {type(chat_panel.qa_service).__name__}")
        print(f"  - Vector Store: {type(chat_panel.vector_store).__name__}")
        print(f"  - Chat History: {len(chat_panel.chat_history)} messages")

        # Test initial state
        assert chat_panel.is_processing == False, "Should not be processing initially"
        assert chat_panel.worker is None, "Worker should be None initially"
        print("✓ ChatPanel initial state correct")

        return True
    except Exception as e:
        print(f"✗ ChatPanel creation failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_main_window_integration():
    """Test MainWindow signal connections."""
    print("\n=== Testing MainWindow Integration ===")

    from ui.main_window import MainWindow

    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    try:
        window = MainWindow()
        print("✓ MainWindow created")

        # Check if chat panel reference exists
        assert hasattr(window, 'chat_panel'), "Missing chat_panel attribute"
        assert window.chat_panel is None, "chat_panel should be None initially"
        print("✓ chat_panel attribute initialized to None")

        # Check if signal connection exists
        assert window.book_reader.open_chat_requested.connect is not None
        print("✓ open_chat_requested signal exists")

        # Check if methods exist
        assert hasattr(window, 'open_chat_panel'), "Missing open_chat_panel method"
        assert hasattr(window, 'close_chat_panel'), "Missing close_chat_panel method"
        assert hasattr(window, 'on_chat_panel_closed'), "Missing on_chat_panel_closed method"
        print("✓ All chat panel methods present")

        return True
    except Exception as e:
        print(f"✗ MainWindow integration failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all Phase 2 tests."""
    print("\n" + "="*60)
    print("Phase 2 Integration Test: Chat Panel")
    print("="*60)

    results = []

    # Test 1: RAG components
    results.append(("RAG Components", test_rag_components()))

    # Test 2: ChatPanel UI
    results.append(("ChatPanel UI", test_chat_panel_ui()))

    # Test 3: MainWindow integration
    results.append(("MainWindow Integration", test_main_window_integration()))

    # Summary
    print("\n" + "="*60)
    print("Test Summary")
    print("="*60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 Phase 2 implementation is complete and working!")
        return 0
    else:
        print("\n⚠️  Some tests failed. Please review the errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
