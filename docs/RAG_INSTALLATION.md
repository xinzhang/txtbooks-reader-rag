# RAG Dependencies Installation

## Quick Start with uv

### 1. Install Dependencies
```bash
# From project root
uv sync
```

This will install all dependencies including the new RAG packages:
- `chromadb>=0.5.0` - Vector database
- `litellm>=1.60.0` - Unified LLM client
- `jieba>=0.42.0` - Chinese text segmentation

### 2. Set OpenAI API Key
```bash
export OPENAI_API_KEY="sk-your-actual-key-here"
```

### 3. Run the Application
```bash
python main.py
# or
uv run python main.py
```

## Alternative: Manual Installation

If you prefer not to use uv:

```bash
pip install chromadb litellm jieba
```

## Verify Installation

Run this command to verify all RAG dependencies are installed:

```bash
python -c "import chromadb; import litellm; import jieba; print('✅ All RAG dependencies installed!')"
```

Expected output:
```
✅ All RAG dependencies installed!
```

## What's Installed

| Package | Version | Purpose |
|---------|---------|---------|
| chromadb | >=0.5.0 | Vector database for semantic search |
| litellm | >=1.60.0 | Unified LLM API client (OpenAI, etc.) |
| jieba | >=0.42.0 | Chinese text segmentation |

## Troubleshooting

### Issue: "Module not found" error
**Solution**: Make sure you ran `uv sync` from the project directory

### Issue: Version conflicts
**Solution**: Update lockfile:
```bash
uv lock --upgrade-package chromadb
uv lock --upgrade-package litellm
uv lock --upgrade-package jieba
uv sync
```

### Issue: OPENAI_API_KEY error
**Solution**: Set the environment variable:
```bash
export OPENAI_API_KEY="sk-..."
```

To make it permanent, add to your `~/.zshrc` or `~/.bashrc`:
```bash
echo 'export OPENAI_API_KEY="sk-..."' >> ~/.zshrc
source ~/.zshrc
```

## Testing the Installation

### 1. Run Unit Tests
```bash
python tests/test_rag_phase1.py
```

### 2. Check Vector Database
```bash
python tests/test_check_index.py
```

### 3. Start the Application
```bash
python main.py
```

Then:
1. Import the `demo_books/` folder
2. Load a book
3. Click "📖 RAG Import"
4. Wait for indexing to complete
5. Click "💬 Open Chat" to verify

## Cost Information

Using OpenAI's `text-embedding-3-small`:
- **Cost**: $0.02 per 1M tokens (~$0.002 per typical book)
- **Speed**: ~1-2 seconds per chapter
- **Storage**: ~10KB per 100 chunks

For a 120-chapter novel:
- Estimated cost: ~$0.002
- Estimated time: 2-4 minutes
- Storage: ~50KB

## Next Steps

Once dependencies are installed:
1. ✅ Test with unit tests
2. ✅ Import demo books
3. ✅ Try RAG import feature
4. ⏳ Wait for Phase 2 (Chat panel)

---

**Ready to use RAG!** 🚀
