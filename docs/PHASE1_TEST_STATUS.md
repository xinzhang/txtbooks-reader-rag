# Phase 1 Testing Status & Quick Start

## ✅ Automated Tests - PASSED

### Unit Test Results:
```bash
$ python test_rag_phase1.py
```

**All Tests PASSED:**
- ✅ Dependencies installed (chromadb, litellm, jieba)
- ✅ All RAG modules imported successfully
- ✅ Book model created
- ✅ Chunking engine working (3 chapters → 3 chunks)
- ✅ Vector store initialized
- ✅ Embedding service working
- ✅ Full indexing: 1.7s for 3 chunks
- ✅ Vector search functional

### Database Status:
```bash
$ python test_check_index.py
```

**Current State:**
- ✅ ChromaDB database created at `./chroma_db/`
- ✅ Collection "book_chunks" exists
- ✅ 3 test chunks indexed
- ✅ Metadata properly stored (book_title, chapter, etc.)

## 🚀 Quick Start Testing

### Step 1: Set API Key
```bash
export OPENAI_API_KEY="sk-your-actual-key-here"
```

### Step 2: Run Unit Tests (Optional - Already Passed)
```bash
python test_rag_phase1.py
```

### Step 3: Start Application
```bash
python main.py
```

### Step 4: Manual Testing Walkthrough

#### 4.1 Import Demo Books
1. Click **"📁 Import"** button
2. Navigate to and select `demo_books/` folder
3. Verify books appear:
   ```
   📄 仙侠 (350)
   📄 无章节
   📄 龍寵 (120)
   ```

#### 4.2 Load a Book
1. Click on **"📄 龍寵 (120)"**
2. Verify:
   - Content displays in reader panel
   - Header shows: "📖 龍寵"
   - **📖 RAG Generate** button is green and enabled
   - **💬 Open Chat** button is blue and enabled

#### 4.3 Generate RAG Index
1. Click **"📖 RAG Generate"** button
2. Watch the progress dialog:
   - Stage 1: "Chunking 龍寵..."
   - Stage 2: "Generated X chunks. Generating embeddings..."
   - Stage 3: "Indexing chunks in vector database..."
3. Success dialog should show:
   ```
   Successfully indexed 龍寵!

   Chunks: X
   Characters: X,XXX
   Time: X.X seconds

   You can now chat with this book!
   ```

#### 4.4 Verify Index Created
1. Click **"💬 Open Chat"** button
2. Should show: "Chat panel will be available in Phase 2!"
3. Note the chunk count displayed

#### 4.5 Check Database
```bash
python test_check_index.py
```

You should see your newly indexed book in the database!

## 🧪 Test Scenarios

### Scenario 1: Book WITH Chapters (龍寵.txt, 仙侠.txt)
**Expected:**
- Chapter-based chunking
- Chunks split by "第X章" markers
- Each chapter becomes a chunk (if < 2000 chars)

### Scenario 2: Book WITHOUT Chapters (无章节.txt)
**Expected:**
- Paragraph-based chunking
- Chunks ~1000 chars each
- No chapter metadata

### Scenario 3: Error Handling - No API Key
```bash
unset OPENAI_API_KEY
python main.py
```
**Expected:**
- Click "📖 RAG Generate"
- Warning dialog about missing API key

### Scenario 4: Re-indexing
**Expected:**
- Second indexing should succeed
- Overwrites existing index
- No duplicate chunks

## 📊 Performance Benchmarks

Track your results:

| Book | Chapters | File Size | Chunks Created | Time | Chunks/s |
|------|----------|-----------|----------------|------|----------|
| 測試小說 | 3 | ~200 B | 3 | 1.7s | 1.8 |
| 龍寵 | 120 | ? | ? | ? | ? |
| 仙侠 | 350 | ? | ? | ? | ? |
| 无章节 | 0 | ? | ? | ? | ? |

**Expected Performance:**
- Small (< 1KB): < 1s
- Medium (10-100KB): 1-5s
- Large (100KB-1MB): 5-30s

## ✅ Success Criteria Checklist

Print and check off as you test:

### Unit Tests
- [x] All dependencies installed
- [x] All modules imported
- [x] Chunking engine works
- [x] Vector store initialized
- [x] Embedding service works
- [x] Indexing completes
- [x] Vector search works

### UI Tests
- [ ] Application starts without errors
- [ ] Demo books import successfully
- [ ] Chapter count displays correctly in navigation
- [ ] Book content loads and displays
- [ ] RAG buttons enabled when book loaded
- [ ] Progress dialog shows during indexing
- [ ] Success dialog shows accurate stats
- [ ] Open Chat shows chunk count
- [ ] Error messages are clear

### Functionality Tests
- [ ] Can index books with chapters
- [ ] Can index books without chapters
- [ ] Re-indexing works (no duplicates)
- [ ] Database persists between sessions
- [ ] Performance is acceptable (< 30s)

## 🐛 Troubleshooting

### Issue: "OPENAI_API_KEY not found"
**Fix:**
```bash
export OPENAI_API_KEY="sk-..."
echo $OPENAI_API_KEY  # Verify
```

### Issue: Import error for RAG modules
**Fix:**
```bash
pip install chromadb litellm jieba
```

### Issue: Indexing fails with API error
**Check:**
1. API key is valid
2. Network is working
3. OpenAI API is up: `curl https://status.openai.com/`

### Issue: Too many/few chunks created
**Adjust:** Edit `models/rag.py`:
```python
RAGConfig(
    chunk_size=1000,  # Adjust this value
)
```

## 📝 Test Log Template

Use this to track your testing:

```
Date: 2026-01-18
Tester: [Your Name]
Environment: macOS, Python 3.12

Tests Run:
- [ ] Unit tests
- [ ] UI manual tests
- [ ] Performance benchmarks
- [ ] Error handling

Issues Found:
1. [Description]
   - Severity: Low/Medium/High
   - Status: Fixed/Open

Results:
- Total books indexed: X
- Average indexing time: X.Xs
- Average chunks per book: X
- Overall status: PASS/FAIL

Notes:
[Additional observations]
```

## 🎯 Next Steps

### If All Tests Pass:
1. ✅ Phase 1 is complete!
2. Document performance metrics
3. Report any minor issues
4. Ready for Phase 2 implementation

### If Tests Fail:
1. Document the failure
2. Check console logs
3. Review error messages
4. Run: `python test_rag_phase1.py` for diagnostics

## 📚 Documentation

- [RAG_IMPLEMENTATION_PLAN.md](RAG_IMPLEMENTATION_PLAN.md) - Full technical spec
- [RAG_PHASE1_COMPLETE.md](RAG_PHASE1_COMPLETE.md) - Phase 1 summary
- [RAG_PHASE1_TESTING_GUIDE.md](RAG_PHASE1_TESTING_GUIDE.md) - Detailed testing guide

---

**Happy Testing!** 🎉

When you're ready to test, just run:
```bash
export OPENAI_API_KEY="sk-..."
python main.py
```
