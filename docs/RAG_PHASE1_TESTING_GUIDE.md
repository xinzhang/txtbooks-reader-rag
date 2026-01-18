# Phase 1 Testing Guide

## Prerequisites

### 1. Set OpenAI API Key
```bash
export OPENAI_API_KEY="sk-your-key-here"
```

To verify it's set:
```bash
echo $OPENAI_API_KEY
```

### 2. Verify Dependencies
```bash
python -c "import chromadb; import litellm; import jieba; print('✅ All dependencies OK')"
```

## Test Plan

### Test 1: Run Unit Tests
```bash
python test_rag_phase1.py
```

**Expected Results**:
- ✅ All dependencies installed
- ✅ All modules imported
- ✅ Chunking: 3 chapters → 3 chunks
- ✅ Vector store initialized
- ✅ Embedding service working
- ✅ Full indexing: ~1.7s for 3 chunks
- ✅ Vector search finds relevant chunks

### Test 2: Manual UI Testing

#### Step 1: Start Application
```bash
python main.py
```

#### Step 2: Import Demo Books
1. Click "📁 Import" button
2. Select the `demo_books/` folder
3. Verify books appear in navigation:
   - 📄 仙侠 (350)
   - 📄 无章节
   - 📄 龍寵 (120)

#### Step 3: Load a Book
1. Click on "龍寵 (120)" in the navigation
2. Verify:
   - Book content displays in reader panel
   - Header shows: "📖 龍寵"
   - Metadata bar shows file info
   - **📖 RAG Generate** button is enabled (green)
   - **💬 Open Chat** button is enabled (blue)

#### Step 4: Generate RAG Index
1. Click "📖 RAG Generate" button
2. You should see:
   - Progress dialog: "RAG Indexing"
   - Status: "Chunking 龍寵..."
   - Status: "Generated X chunks. Generating embeddings..."
   - Status: "Indexing chunks in vector database..."
3. After completion, dialog shows:
   ```
   Successfully indexed 龍寵!

   Chunks: X
   Characters: X,XXX
   Time: X.X seconds

   You can now chat with this book!
   ```

#### Step 5: Verify Index Created
1. Click "💬 Open Chat" button
2. Should see message:
   ```
   Chat panel for 龍寵 will be available in Phase 2!

   The book has X indexed chunks ready for chat.
   ```

### Test 3: Different Book Types

#### Test 3a: Book WITH Chapters (龍寵.txt)
- **Content**: Has "章節數：120" marker
- **Expected**: Chapter-based chunking
- **Result**: Chunks split by "第X章" markers

#### Test 3b: Book WITH Chapters (仙侠.txt)
- **Content**: Has "章节数：350" marker (simplified Chinese)
- **Expected**: Chapter-based chunking
- **Result**: Chunks split by chapter markers

#### Test 3c: Book WITHOUT Chapters (无章节.txt)
- **Content**: No chapter count marker
- **Expected**: Paragraph-based chunking
- **Result**: Chunks split by paragraphs (~1000 chars each)

### Test 4: Error Handling

#### Test 4a: No API Key
```bash
# Unset API key temporarily
unset OPENAI_API_KEY
python main.py
```
1. Load a book
2. Click "📖 RAG Generate"
3. **Expected**: Warning dialog:
   ```
   API Key Missing

   OPENAI_API_KEY not found in environment.

   Please set it before using RAG features:
   export OPENAI_API_KEY='your-key-here'
   ```

#### Test 4b: Index Without Loading Book
1. Start app (don't load any book)
2. Click "💬 Open Chat" (should be disabled)
3. **Expected**: Button should be disabled/grayed out

#### Test 4c: Re-index Same Book
1. Load "龍寵"
2. Click "📖 RAG Generate" (first time)
3. Wait for success
4. Click "📖 RAG Generate" again (second time)
5. **Expected**: Should succeed (overwrites existing index)

### Test 5: Vector Database Verification

#### Check ChromaDB Storage
```bash
# After indexing, check the database
ls -la chroma_db/
```

**Expected output**:
```
chroma.sqlite3  # Metadata
[n.uuid]/       # Vector data folder
```

#### Run Database Check Script
```python
# create: test_check_index.py
from chromadb.config import Settings
import chromadb

client = chromadb.PersistentClient(path="./chroma_db")
collection = client.get_collection("book_chunks")

# Get all chunks
count = collection.count()
print(f"Total chunks in database: {count}")

# Get sample chunk
if count > 0:
    results = collection.get(limit=1, include=['documents', 'metadatas'])
    print(f"\nSample chunk:")
    print(f"  ID: {results['ids'][0]}")
    print(f"  Book: {results['metadatas'][0]['book_title']}")
    print(f"  Chapter: {results['metadatas'][0].get('chapter', 'N/A')}")
    print(f"  Text: {results['documents'][0][:100]}...")
```

Run it:
```bash
python test_check_index.py
```

### Test 6: Performance Benchmarks

Index each demo book and record results:

| Book | Chapters | Chunks | Time (s) | Chunks/s |
|------|----------|--------|----------|----------|
| 龍寵 | 120 | ? | ? | ? |
| 仙侠 | 350 | ? | ? | ? |
| 无章节 | 0 | ? | ? | ? |

**Expected performance**:
- Small book (< 1KB): < 1s
- Medium book (10-100KB): 1-5s
- Large book (100KB-1MB): 5-30s

## Success Criteria

### ✅ Phase 1 is Working If:
1. [ ] All unit tests pass
2. [ ] Books can be loaded and displayed
3. [ ] RAG Generate button works
4. [ ] Indexing completes without errors
5. [ ] Progress dialog shows accurate status
6. [ ] ChromaDB files are created in `chroma_db/`
7. [ ] Different book types are handled correctly
8. [ ] Error messages are helpful
9. [ ] Re-indexing works (no duplicates)
10. [ ] Performance is acceptable (< 30s for typical books)

## Troubleshooting

### Issue: "OPENAI_API_KEY not found"
**Solution**: Set the environment variable:
```bash
export OPENAI_API_KEY="sk-..."
```

### Issue: "Missing dependencies"
**Solution**: Install dependencies:
```bash
pip install chromadb litellm jieba
```

### Issue: Indexing fails with API error
**Possible causes**:
- Invalid API key
- Network issues
- OpenAI API down

**Check**:
```bash
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer $OPENAI_API_KEY"
```

### Issue: Chunking creates too many/few chunks
**Adjustment**: Edit `models/rag.py`:
```python
RAGConfig(
    chunk_size=1000,  # Adjust this
    chunk_overlap=100,
)
```

### Issue: Search returns no results
**Possible causes**:
- Similarity threshold too high
- Query not relevant to content

**Adjustment**: Edit `models/rag.py`:
```python
RAGConfig(
    similarity_threshold=0.5,  # Lower threshold
)
```

## Next Steps After Testing

If all tests pass:
1. ✅ Phase 1 is complete!
2. Ready for Phase 2 implementation
3. Document any issues found
4. Report performance metrics

If tests fail:
1. Document the failure
2. Check logs in console output
3. Review error messages
4. Fix issues and re-test

## Testing Checklist

Print this checklist and check off items as you test:

- [ ] API key configured
- [ ] Dependencies verified
- [ ] Unit tests pass
- [ ] Application starts without errors
- [ ] Demo books imported successfully
- [ ] Chapter count displays correctly
- [ ] Book content loads and displays
- [ ] RAG Generate button enabled when book loaded
- [ ] Indexing completes successfully
- [ ] Progress dialog shows correct stages
- [ ] Success dialog shows accurate stats
- [ ] ChromaDB database created
- [ ] Can index multiple books
- [ ] Re-indexing works
- [ ] Open Chat button shows correct chunk count
- [ ] Error messages are clear and helpful
- [ ] Performance acceptable (< 30s)

---

**Good luck with testing!** 🎯
