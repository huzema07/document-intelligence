# Quick Start Guide

## 5-Minute Setup

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Install Tesseract OCR

Choose your OS:

**Windows:**

```bash
# Option 1: Download installer
# https://github.com/UB-Mannheim/tesseract/wiki

# Option 2: Using Chocolatey
choco install tesseract
```

**macOS:**

```bash
brew install tesseract
```

**Linux:**

```bash
sudo apt-get install tesseract-ocr
```

### 3. Start the Server

```bash
python main.py
```

You should see:

```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup
```

### 4. Verify It Works

```bash
curl http://localhost:8000/api/v1/health
```

Response:

```json
{
  "status": "healthy",
  "service": "Document Intelligence API",
  "version": "1.0.0"
}
```

### 5. Access API Documentation

Open browser to: **http://localhost:8000/api/docs**

---

## First Upload & Query

### Step 1: Prepare a PDF File

Use any PDF file, or create a simple text file (e.g., `sample.pdf`)

### Step 2: Upload

```bash
curl -X POST "http://localhost:8000/api/v1/upload" \
  -F "file=@sample.pdf"
```

Response:

```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "file_name": "sample.pdf",
  "file_size": 250000,
  "status": "completed",
  "message": "Successfully processed document with 15 chunks"
}
```

**Copy the `document_id` for next step**

### Step 3: Ask a Question

```bash
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "document_id": "550e8400-e29b-41d4-a716-446655440000",
    "question": "What is this document about?",
    "top_k": 3
  }'
```

Response:

```json
{
  "question": "What is this document about?",
  "answer": "[Answer synthesized from document chunks]",
  "sources": [
    {
      "chunk_id": "...",
      "similarity_score": 0.85
    }
  ],
  "confidence_score": 0.82,
  "processing_time": 0.156
}
```

---

## Useful Commands

### View Uploaded Documents

```bash
curl http://localhost:8000/api/v1/documents
```

### Get Document Details

```bash
curl "http://localhost:8000/api/v1/documents/{document_id}"
```

### Get Document Chunks

```bash
curl "http://localhost:8000/api/v1/documents/{document_id}/chunks"
```

### Query Without Document Restriction

```bash
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "Your question here"}'
```

---

## Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'pytesseract'"

**Solution:** Install dependencies:

```bash
pip install -r requirements.txt
```

### Issue: "pytesseract.TesseractNotFoundError"

**Solution:** Tesseract OCR not installed. Follow installation steps above.

### Issue: "PDF parsing failed"

**Solution:** The system falls back to OCR. Ensure Tesseract is installed.

### Issue: Port 8000 Already in Use

**Solution:** Use different port:

```bash
uvicorn main:app --port 8001
```

### Issue: "No module named 'app'"

**Solution:** Run from project root directory:

```bash
cd document_intelligence
python main.py
```

---

## File Structure After First Run

```
document_intelligence/
├── app/                    # Source code
├── uploads/                # Uploaded files (auto-created)
│   └── sample.pdf
├── vector_db/              # Vector indices (auto-created)
│   ├── faiss_index
│   └── metadata.json
├── main.py
├── requirements.txt
└── ...
```

---

## Next Steps

1. **Read the Documentation:**
   - [README.md](README.md) - Full feature documentation
   - [ARCHITECTURE.md](ARCHITECTURE.md) - System design
   - [TRADEOFFS.md](TRADEOFFS.md) - Design decisions

2. **Explore the Code:**
   - `app/agents/ingestion_agent.py` - Text extraction
   - `app/agents/indexing_agent.py` - Embeddings & search
   - `app/agents/qa_agent.py` - Answer generation
   - `app/services/document_service.py` - Orchestration

3. **Try Advanced Features:**
   - Upload multiple documents
   - Ask complex questions
   - Use `top_k` parameter for precision control
   - Check confidence scores

4. **Run Tests:**

   ```bash
   pip install pytest requests
   pytest test_api.py -v
   ```

5. **Explore API Documentation:**
   - Swagger UI: http://localhost:8000/api {
     "question": "What is the Humanitarian Reset?",
     "top_k": 3
     }/docs
   - Try out endpoints interactively

---

## Development Tips

### Enable Debug Logging

```python
# In app/core/config.py
debug=True  # Already enabled
```

### Modify Chunk Settings

```python
# In app/core/config.py
chunk_size = 512      # Tokens per chunk
chunk_overlap = 50    # Token overlap
```

### Change Embedding Model

```python
# In app/core/config.py
embedding_model = "sentence-transformers/all-mpnet-base-v2"
# Or: "sentence-transformers/paraphrase-MiniLM-L6-v2"
```

### Switch to Different Port

```bash
uvicorn main:app --port 8001 --reload
```

### Run with Auto-reload

```bash
uvicorn main:app --reload
# Changes to code will auto-restart server
```

---

## Environment Variables

Create `.env` file:

```bash
cp .env.example .env
```

Edit `.env` to customize:

```
API_TITLE=Document Intelligence API
DEBUG=True
CHUNK_SIZE=512
MAX_FILE_SIZE=52428800
```

---

## Performance Tips

### For Large Documents (>20MB)

- Increase `chunk_size` to 1024 (fewer chunks)
- Use higher `top_k` for queries (5-10)
- Consider increasing overlap to 100

### For Fast Responses

- Use `top_k=1` or `top_k=3` (fewer searches)
- Smaller `chunk_size` (less data to synthesize)
- Consider async processing for production

### For Better Quality

- Increase `top_k` to 5-10 (more context)
- Increase overlap to 100+ tokens
- Use larger embedding model (mp-net)

---

## Common Curl One-Liners

### Upload and store document_id

```bash
DOC_ID=$(curl -s -X POST -F "file=@doc.pdf" \
  http://localhost:8000/api/v1/upload | grep -o '"document_id":"[^"]*' | cut -d'"' -f4)
echo "Document ID: $DOC_ID"
```

### Ask multiple questions

```bash
for q in "What is the main topic?" "Who are the authors?" "What are conclusions?"; do
  curl -X POST "http://localhost:8000/api/v1/ask" \
    -H "Content-Type: application/json" \
    -d "{\"question\": \"$q\", \"top_k\": 3}"
  echo ""
done
```

### Get high-confidence answers only

```bash
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "Your question", "top_k": 10}' | \
  grep -A 5 '"confidence_score": 1.0'
```

---

## What's Next?

- **Production Deployment:** Use Docker + Kubernetes
- **Advanced Features:** Add authentication, multi-user support
- **Better QA:** Integrate GPT-4 for answer generation
- **Scaling:** Switch to distributed vector DB (Pinecone/Weaviate)
- **Monitoring:** Add ELK stack for logging and metrics

Refer to [TRADEOFFS.md](TRADEOFFS.md) for detailed upgrade roadmap.

---

**Happy Building! 🚀**
