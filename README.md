# TXT Book Reader

A professional Chinese book reader application built with PyQt6, featuring RAG (Retrieval-Augmented Generation) capabilities for intelligent book Q&A.

## Features

- **Chapter Detection**: Automatically detects chapter counts from book metadata
- **RAG Import**: Index books for semantic search and Q&A
- **Multiple View Modes**: Tree view, flat view, and edit mode
- **Reading Progress**: Automatically saves reading position
- **Customizable**: Font size, line spacing, and theme controls
- **Search**: Real-time book search with Chinese support

## Installation

### Quick Start

```bash
# Install dependencies
uv sync

# Set OpenAI API key (for RAG features)
export OPENAI_API_KEY="sk-..."

# Run the application
python main.py
```

### Requirements

- Python >= 3.11
- PyQt6
- ChromaDB
- LiteLLM
- Jieba

## Usage

1. Click "📁 Import" to select a folder with books
2. Click on a book to load it
3. Click "📖 RAG Import" to index for Q&A (requires OpenAI API key)
4. Click "💬 Open Chat" to ask questions (Phase 2 - coming soon)

## Documentation

See the `docs/` folder for detailed documentation:
- [RAG_IMPLEMENTATION_PLAN.md](docs/RAG_IMPLEMENTATION_PLAN.md) - Technical overview
- [RAG_INSTALLATION.md](docs/RAG_INSTALLATION.md) - Installation guide
- [RAG_PHASE1_COMPLETE.md](docs/RAG_PHASE1_COMPLETE.md) - Phase 1 summary

## License

MIT License
