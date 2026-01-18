# Finding Error Logs

## Log Location

All application logs are written to:
```
logs/app.log
```

## How to View Logs

### Option 1: Use the log viewer script
```bash
python show_logs.py
```

This will show:
- Recent logs (last 50 lines)
- All error messages
- RAG-related logs

### Option 2: View directly
```bash
# See all logs
cat logs/app.log

# See last 50 lines
tail -50 logs/app.log

# Follow logs in real-time
tail -f logs/app.log

# See only errors
grep -i "error\|exception\|traceback" logs/app.log
```

### Option 3: Use the shell script
```bash
./view_logs.sh
```

## What Gets Logged

The application logs:
- ✅ Application startup/shutdown
- ✅ Book loading
- ✅ File scanning
- ✅ RAG indexing progress
- ✅ Chunking operations
- ✅ Vector store operations
- ✅ **All errors with full tracebacks**

## Example Log Output

```
2026-01-18 13:45:12 - txtbook_reader - INFO - Application started
2026-01-18 13:45:15 - core.file_manager - INFO - Scanning directory: demo_books
2026-01-18 13:45:15 - core.file_manager - INFO - Detected 120 chapters in 龍寵.txt
2026-01-18 13:45:20 - ui.book_reader - INFO - RAG import complete: 120 chunks in 3.5s
2026-01-18 13:45:25 - core.vector_store - ERROR - Failed to generate embeddings: API key invalid
```

## Troubleshooting RAG Import Errors

### 1. Check if logs exist
```bash
ls -la logs/
```

If no logs, the app hasn't been run yet or failed to start.

### 2. View logs
```bash
python show_logs.py
```

### 3. Look for these specific errors:

#### "OPENAI_API_KEY not found"
**Solution**: Set your API key
```bash
export OPENAI_API_KEY="sk-..."
```

#### "Failed to generate embeddings"
**Possible causes**:
- Invalid API key
- Network issues
- OpenAI API is down

**Check**:
```bash
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer $OPENAI_API_KEY"
```

#### "ImportError: No module named 'chromadb'"
**Solution**: Install dependencies
```bash
uv sync
```

#### "Chunking failed"
**Check**: Book file encoding and format

### 4. Get full error details
```bash
grep -A 10 "ERROR\|Exception" logs/app.log
```

This shows the error plus 10 lines of context (including traceback).

## Log File Details

- **Location**: `logs/app.log`
- **Format**: Text file with timestamps
- **Encoding**: UTF-8
- **Rotation**: Not configured (log file grows indefinitely)
- **Size**: Typical size < 1MB

## If No Logs File

If `logs/app.log` doesn't exist:

1. **Check if logs directory exists**:
   ```bash
   ls -la logs/
   ```

2. **Run the application**:
   ```bash
   uv run python main.py
   ```

3. **Trigger the error** (e.g., click RAG Import button)

4. **Check logs again**:
   ```bash
   cat logs/app.log
   ```

## Share Logs for Support

If you need help debugging, share the logs:

```bash
# Copy logs to clipboard (macOS)
cat logs/app.log | pbcopy

# Or save to a file for sharing
cp logs/app.log logs/app_$(date +%Y%m%d_%H%M%S).log
```

Then paste the content in your issue or support request.

## Quick Commands

```bash
# View all errors
grep -i error logs/app.log

# View recent logs
tail -100 logs/app.log

# Search for RAG-related logs
grep -i "rag\|chunk\|embedding" logs/app.log

# View in real-time (follow)
tail -f logs/app.log
```

---

**Still stuck?** Run the diagnostic script:
```bash
python tests/diagnose_rag.py
```
