"""Chat panel UI for RAG Q&A."""

from typing import List, Optional
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QTextEdit,
    QLineEdit,
    QPushButton,
    QLabel,
    QScrollArea,
    QFrame,
    QApplication,
    QToolTip,
)
from PyQt6.QtCore import Qt, pyqtSignal, QThread
from PyQt6.QtGui import QFont, QTextCursor

from models.book import Book
from models.rag import ChatMessage
from core.rag_qa import RAGQAService
from core.vector_store import VectorStore
from core.embeddings import EmbeddingService
from models.rag import RAGConfig
from utils.logger import setup_logger

logger = setup_logger(__name__)


class ChatWorker(QThread):
    """Worker thread for generating chat responses."""

    progress = pyqtSignal(str)
    finished = pyqtSignal(dict)  # Response with answer and sources
    error = pyqtSignal(str)

    def __init__(self, qa_service: RAGQAService, book_id: str, question: str, history: List[ChatMessage]):
        super().__init__()
        self.qa_service = qa_service
        self.book_id = book_id
        self.question = question
        self.history = history

    def run(self):
        """Generate answer in background thread."""
        try:
            self.progress.emit("正在檢索相關內容...")
            response = self.qa_service.answer_question(
                book_id=self.book_id,
                question=self.question,
                chat_history=self.history
            )
            self.finished.emit(response)
        except Exception as e:
            self.error.emit(str(e))


class ChatMessageWidget(QWidget):
    """Widget for displaying a single chat message."""

    def __init__(self, role: str, content: str, sources: List[dict] = None):
        super().__init__()
        self.role = role
        self.content = content
        self.sources = sources or []
        self.sources_visible = False  # Start collapsed (hidden)
        self.setup_ui()

    def setup_ui(self):
        """Set up message display UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # Header with role and copy button
        header_layout = QHBoxLayout()
        header_layout.setSpacing(8)

        role_label = QLabel("👤 用戶" if self.role == "user" else "🤖 助手")
        role_label.setStyleSheet(
            "font-weight: bold; "
            "font-size: 12px; "
            "color: #666;"
        )
        header_layout.addWidget(role_label, stretch=1)

        # Copy button
        copy_btn = QPushButton("📋 複製")
        copy_btn.setStyleSheet(
            """
            QPushButton {
                background-color: transparent;
                color: #424242;
                border: none;
                padding: 4px 12px;
                border-radius: 4px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
            """
        )
        copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        copy_btn.clicked.connect(self.copy_content)
        header_layout.addWidget(copy_btn)

        layout.addLayout(header_layout)

        # Content
        content_label = QLabel(self.content)
        content_label.setWordWrap(True)
        content_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        content_label.setStyleSheet(
            "font-size: 14px; "
            "padding: 12px; "
            "background-color: #f5f5f5; "
            "color: #212121; "
            "border-radius: 8px;"
        )
        layout.addWidget(content_label)

        # Sources section (if assistant message)
        if self.role == "assistant" and self.sources:
            # Sources header with toggle button
            sources_header_layout = QHBoxLayout()
            sources_header_layout.setSpacing(8)

            self.sources_label = QLabel("📚 參考來源：")
            self.sources_label.setStyleSheet(
                "font-weight: bold; "
                "font-size: 11px; "
                "color: #2196F3; "
                "margin-top: 8px;"
            )
            sources_header_layout.addWidget(self.sources_label, stretch=1)

            # Toggle button
            self.toggle_btn = QPushButton("▶ 展開")
            self.toggle_btn.setStyleSheet(
                """
                QPushButton {
                    background-color: transparent;
                    color: #1976D2;
                    border: none;
                    padding: 4px 12px;
                    border-radius: 4px;
                    font-size: 11px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #e3f2fd;
                }
                """
            )
            self.toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.toggle_btn.clicked.connect(self.toggle_sources)
            sources_header_layout.addWidget(self.toggle_btn)

            layout.addLayout(sources_header_layout)

            # Sources container (collapsible)
            self.sources_container = QWidget()
            self.sources_layout = QVBoxLayout(self.sources_container)
            self.sources_layout.setContentsMargins(0, 4, 0, 0)
            self.sources_layout.setSpacing(8)

            # Add source widgets
            for i, source in enumerate(self.sources):
                source_widget = self.create_source_widget(i, source)
                self.sources_layout.addWidget(source_widget)

            # Initially hide the sources container
            self.sources_container.hide()

            layout.addWidget(self.sources_container)

    def create_source_widget(self, index: int, source: dict) -> QFrame:
        """Create a single source widget."""
        source_widget = QFrame()
        source_widget.setStyleSheet(
            "background-color: #e3f2fd; "
            "border-radius: 4px; "
            "padding: 10px; "
            "margin: 4px 0;"
        )
        source_layout = QVBoxLayout(source_widget)
        source_layout.setContentsMargins(10, 6, 10, 6)
        source_layout.setSpacing(4)

        # Chapter and similarity
        header = QLabel(f"摘錄 {index+1}：{source['chapter']} | 相似度: {source['similarity']:.2f}")
        header.setStyleSheet("font-size: 11px; font-weight: bold; color: #1976D2;")
        source_layout.addWidget(header)

        # Preview with copy button
        preview_layout = QHBoxLayout()
        preview_layout.setSpacing(8)

        preview = QLabel(source['preview'])
        preview.setWordWrap(True)
        preview.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        preview.setStyleSheet("font-size: 11px; color: #424242; padding: 4px 0;")
        preview_layout.addWidget(preview, stretch=1)

        # Copy preview button
        copy_preview_btn = QPushButton("📋")
        copy_preview_btn.setFixedSize(24, 24)
        copy_preview_btn.setStyleSheet(
            """
            QPushButton {
                background-color: transparent;
                color: #1976D2;
                border: none;
                border-radius: 12px;
                font-size: 10px;
            }
            QPushButton:hover {
                background-color: #bbdefb;
            }
            """
        )
        copy_preview_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        copy_preview_btn.clicked.connect(lambda _, text=source['preview']: self.copy_text(text))
        preview_layout.addWidget(copy_preview_btn)

        source_layout.addLayout(preview_layout)

        return source_widget

    def copy_content(self):
        """Copy message content to clipboard."""
        clipboard = QApplication.clipboard()
        clipboard.setText(self.content)

        # Show brief feedback
        QToolTip.showText(self.mapToGlobal(self.rect().bottomLeft()), "✓ 已複製")

    def copy_text(self, text: str):
        """Copy text to clipboard."""
        clipboard = QApplication.clipboard()
        clipboard.setText(text)

        # Show brief feedback
        QToolTip.showText(self.mapToGlobal(self.rect().bottomLeft()), "✓ 已複製")

    def toggle_sources(self):
        """Toggle sources visibility."""
        self.sources_visible = not self.sources_visible

        if self.sources_visible:
            self.sources_container.show()
            self.toggle_btn.setText("▼ 收起")
        else:
            self.sources_container.hide()
            self.toggle_btn.setText("▶ 展開")


class ChatPanel(QWidget):
    """Right-side chat panel for Q&A."""

    send_question = pyqtSignal(str)  # Signal when user sends a question

    def __init__(self, book: Book, database):
        """Initialize chat panel.

        Args:
            book: Current book
            database: Database instance
        """
        super().__init__()
        self.book = book
        self.database = database
        self.chat_history: List[ChatMessage] = []

        # Initialize RAG components
        config = RAGConfig()
        self.embedding_service = EmbeddingService(config)
        self.vector_store = VectorStore(config)
        self.qa_service = RAGQAService(self.vector_store, config)

        self.worker: Optional[ChatWorker] = None
        self.is_processing = False

        self.setup_ui()

    def setup_ui(self):
        """Set up chat panel UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        # Header
        header = QLabel(f"💬 對話: {self.book.title}")
        header.setStyleSheet(
            "font-size: 16px; "
            "font-weight: bold; "
            "padding: 8px; "
            "background-color: #2196F3; "
            "color: white; "
            "border-radius: 8px;"
        )
        layout.addWidget(header)

        # Chat history area (scrollable)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        self.chat_area = QWidget()
        self.chat_layout = QVBoxLayout(self.chat_area)
        self.chat_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.chat_layout.setSpacing(12)

        scroll.setWidget(self.chat_area)
        layout.addWidget(scroll, stretch=1)

        # Input area
        input_layout = QHBoxLayout()
        input_layout.setSpacing(8)

        self.question_input = QLineEdit()
        self.question_input.setPlaceholderText("輸入關於這本書的問題...")
        self.question_input.setStyleSheet(
            "font-size: 14px; "
            "padding: 10px; "
            "color: #212121; "
            "background-color: white; "
            "border: 1px solid #ccc; "
            "border-radius: 6px;"
        )
        self.question_input.returnPressed.connect(self.send_question)
        input_layout.addWidget(self.question_input, stretch=1)

        self.send_btn = QPushButton("發送")
        self.send_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #0b7dda;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """
        )
        self.send_btn.clicked.connect(self.send_question)
        input_layout.addWidget(self.send_btn)

        layout.addLayout(input_layout)

    def send_question(self):
        """Send a question and display answer."""
        if self.is_processing:
            return

        question = self.question_input.text().strip()
        if not question:
            return

        # Clear input
        self.question_input.clear()

        # Add user message to chat
        self.add_message("user", question)

        # Disable input while processing
        self.set_processing(True)

        # Start background worker
        self.worker = ChatWorker(
            self.qa_service,
            self.book.id,
            question,
            self.chat_history
        )
        self.worker.finished.connect(self.on_answer_ready)
        self.worker.error.connect(self.on_answer_error)
        self.worker.start()

    def add_message(self, role: str, content: str, sources: List[dict] = None):
        """Add a message to the chat history.

        Args:
            role: Message role ("user" or "assistant")
            content: Message content
            sources: Optional source chunks
        """
        # Add to history
        msg = ChatMessage(role=role, content=content, sources=sources)
        self.chat_history.append(msg)

        # Display in UI
        msg_widget = ChatMessageWidget(role, content, sources)
        self.chat_layout.addWidget(msg_widget)

        # Scroll to bottom
        from PyQt6.QtWidgets import QScrollBar
        scroll = self.chat_area.parent().parent()  # QScrollArea
        scrollbar = scroll.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def on_answer_ready(self, response: dict):
        """Handle when answer is ready.

        Args:
            response: Response with answer and sources
        """
        self.add_message("assistant", response["answer"], response.get("sources"))
        self.set_processing(False)

    def on_answer_error(self, error_msg: str):
        """Handle when answer generation fails.

        Args:
            error_msg: Error message
        """
        self.add_message("assistant", f"❌ 生成答案時出錯：{error_msg}")
        self.set_processing(False)

    def set_processing(self, processing: bool):
        """Set processing state.

        Args:
            processing: Whether processing
        """
        self.is_processing = processing
        self.question_input.setEnabled(not processing)
        self.send_btn.setEnabled(not processing)

        if processing:
            self.send_btn.setText("生成中...")
        else:
            self.send_btn.setText("發送")
