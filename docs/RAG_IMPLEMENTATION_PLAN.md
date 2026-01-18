# RAG Implementation Plan

## Technical Decisions

### Embedding Model
- **Choice**: OpenAI `text-embedding-3-small`
- **Reasoning**: Cost-effective, fast, good quality for Chinese text
- **Cost**: $0.00002/1K tokens (~$0.02 for 1M tokens)
- **Dimension**: 1536

### Chunking Strategy
- **Primary**: Chapter-based chunking
- **Chunk Size**: 1000 characters (Chinese text)
- **Overlap**: 100 characters between chunks
- **Fallback**: Paragraph-based splitting if no chapter markers

**Algorithm**:
1. If book has chapter_count:
   - Split by chapter markers (第一章, 第二章, etc.)
   - If chapter > 2000 chars, split by paragraphs into 1000-char chunks
2. If no chapter markers:
   - Split by paragraphs
   - Merge paragraphs until ~1000 chars
   - Add 100-char overlap between chunks

### Retrieval Strategy
- **Hybrid Approach**: Top-K + Similarity Threshold
- **Top-K**: 5 most relevant chunks
- **Threshold**: 0.7 similarity score
- **Max Context**: Top 5 chunks that meet threshold

### Chat Context
- **Conversation History**: Yes (last 10 messages)
- **Book Context**: Current book only
- **Multi-book**: No (single book context)

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Book Reader Panel                        │
├─────────────────────────────────────────────────────────────┤
│  [📖 RAG Generate] [💬 Open Chat]  │                       │
│  ┌─────────────────────────────────────────┐                │
│  │                                         │                │
│  │         Book Content Display            │                │
│  │                                         │                │
│  └─────────────────────────────────────────┘                │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    Chat Panel (Right)                        │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────┐                │
│  │  Q: What happens in chapter 3?          │                │
│  │  A: In chapter 3, the protagonist...    │                │
│  │     [Source: Chapter 3, para 2]         │                │
│  └─────────────────────────────────────────┘                │
│  ┌─────────────────────────────────────────┐                │
│  │  [Ask question about book...]           │                │
│  └─────────────────────────────────────────┘                │
└─────────────────────────────────────────────────────────────┘
```

## Technology Stack

### Core Dependencies
```python
chromadb                # Vector database (local, embedded)
litellm                 # Unified LLM client (OpenAI, local, etc.)
sentence-transformers    # Alternative local embeddings (optional)
jieba                   # Chinese text segmentation
numpy                   # Numerical operations
```

### Data Storage
```
./chroma_db/             # ChromaDB persistent storage
├── chroma.sqlite3       # Metadata
└── [collection_id]/     # Vector data

./rag_cache/             # Cached embeddings
├── {book_id}.pkl        # Per-book cache
```

## Data Models

### Chunk Metadata
```python
@dataclass
class DocumentChunk:
    chunk_id: str                    # Unique ID
    book_id: str                     # Source book
    chapter: Optional[str]           # Chapter name/number
    chunk_index: int                 # Position in book
    text: str                        # Chunk content (1000 chars)
    start_char: int                  # Start position
    end_char: int                    # End position
    embedding: Optional[List[float]] # Vector embedding
```

### Chat Message
```python
@dataclass
class ChatMessage:
    role: str                        # "user" or "assistant"
    content: str                     # Message content
    timestamp: datetime
    sources: Optional[List[dict]]    # Referenced chunks
```

## Phase 1: Core RAG Implementation

### 1.1 UI Changes
- [ ] Add "📖 RAG Generate" button to book reader panel
- [ ] Add "💬 Open Chat" button to book reader panel
- [ ] Loading indicator during indexing

### 1.2 Chunking Engine
**File**: `core/rag_chunker.py`

```python
class RAGChunker:
    def chunk_book(self, book: Book, content: str) -> List[DocumentChunk]:
        """
        Chunk book content using chapter-aware strategy.

        Args:
            book: Book object
            content: Full text content

        Returns:
            List of DocumentChunk objects
        """

    def _split_by_chapters(self, content: str) -> List[Tuple[str, str]]:
        """Split content by chapter markers."""

    def _split_paragraphs(self, text: str, chunk_size: int = 1000) -> List[str]:
        """Split text into paragraph-based chunks."""
```

### 1.3 Vector Store
**File**: `core/vector_store.py`

```python
class VectorStore:
    def __init__(self, persist_dir: str = "./chroma_db"):
        """Initialize ChromaDB client."""

    def index_book(self, book: Book, chunks: List[DocumentChunk]) -> bool:
        """Index book chunks with OpenAI embeddings."""

    def search(self, book_id: str, query: str, top_k: int = 5,
               threshold: float = 0.7) -> List[DocumentChunk]:
        """Search for relevant chunks."""

    def delete_book(self, book_id: str) -> bool:
        """Remove book from vector store."""
```

### 1.4 Embedding Service
**File**: `core/embeddings.py`

```python
class EmbeddingService:
    def __init__(self, model: str = "text-embedding-3-small"):
        """Initialize OpenAI embedding client."""

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for texts."""

    def embed_query(self, query: str) -> List[float]:
        """Generate embedding for search query."""
```

## Phase 2: Chat Implementation

### 2.1 Chat Panel UI
**File**: `ui/chat_panel.py`

```python
class ChatPanel(QWidget):
    """Right-side chat panel for Q&A."""

    def __init__(self, vector_store: VectorStore, book: Book):
        """Initialize chat panel."""

    def add_message(self, role: str, content: str, sources: List[dict] = None):
        """Add message to chat history."""

    def send_question(self, question: str):
        """Send question and display answer."""
```

### 2.2 RAG QA Service
**File**: `core/rag_qa.py`

```python
class RAGQAService:
    def __init__(self, vector_store: VectorStore, llm_model: str = "gpt-4o-mini"):
        """Initialize RAG QA service."""

    def answer_question(self, book_id: str, question: str,
                       chat_history: List[ChatMessage]) -> str:
        """
        Answer question using RAG.

        1. Retrieve relevant chunks
        2. Build context from chunks
        3. Generate answer with LLM
        4. Return answer with citations
        """

    def _build_prompt(self, question: str, context: str,
                     chat_history: List[ChatMessage]) -> str:
        """Build prompt with context and history."""
```

### 2.3 Main Window Integration
**File**: `ui/main_window.py`

```python
class MainWindow(QMainWindow):
    def __init__(self):
        # Add chat panel as dock widget
        self.chat_panel = None

    def open_chat_panel(self):
        """Open chat panel on right side."""

    def close_chat_panel(self):
        """Close chat panel."""
```

## Phase 3: Enhancements

### 3.1 Citations
- Display which chunks were used
- Link to original text position
- Highlight relevant paragraphs

### 3.2 Multi-Book Support (Optional)
- Extend vector store for multiple books
- Filter search by book_id
- Cross-book search option

### 3.3 Local LLM Support
- Add Ollama integration
- Support local models (Llama 3, Qwen, etc.)
- Model selection in settings

### 3.4 Advanced Features
- Chunk re-ranking
- Query expansion
- Follow-up question suggestions
- Export chat history

## File Structure

```
txt-book-reader/
├── core/
│   ├── rag_chunker.py       # Chunking engine
│   ├── vector_store.py      # ChromaDB wrapper
│   ├── embeddings.py        # OpenAI embeddings
│   └── rag_qa.py           # RAG QA service
├── ui/
│   ├── chat_panel.py       # Chat UI component
│   └── main_window.py      # Updated main window
├── models/
│   └── rag.py              # RAG data models
├── chroma_db/              # Vector DB storage (auto-created)
└── rag_cache/              # Embedding cache (auto-created)
```

## Configuration

### Environment Variables
```bash
# .env file
OPENAI_API_KEY=sk-xxx              # OpenAI API key
EMBEDDING_MODEL=text-embedding-3-small  # Embedding model
LLM_MODEL=gpt-4o-mini              # Chat model
CHUNK_SIZE=1000                     # Chunk size in chars
CHUNK_OVERLAP=100                   # Overlap in chars
TOP_K=5                            # Retrieval count
SIMILARITY_THRESHOLD=0.7           # Minimum similarity
```

## Performance Considerations

### Indexing Speed
- 1000-char chunks: ~1-2 seconds per chapter
- 120-chapter book: ~2-4 minutes total
- Optimized with batching: 10 chunks per API call

### Memory Usage
- ChromaDB: ~100MB for 1000 chunks
- Embeddings cache: ~10MB per book
- Total: <200MB for typical library

### Cost Estimation
- Embeddings: $0.02 per 1M tokens
- 120-chapter book (~300K chars): ~100K tokens
- Cost: ~$0.002 per book ($0.20 for 100 books)
- Chat (gpt-4o-mini): ~$0.01 per question

## Security & Privacy

- All processing done locally (except API calls)
- No data sent to third parties (except OpenAI)
- API keys stored in environment variables
- Vector DB encrypted at rest (optional)
