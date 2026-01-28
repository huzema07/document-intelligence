# Architecture & Design Document

## System Overview

This document provides a detailed architectural overview of the Document Intelligence Backend system.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     REST API Layer (FastAPI)                │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Routes:                                              │   │
│  │ - POST /api/v1/upload                               │   │
│  │ - POST /api/v1/ask                                  │   │
│  │ - GET /api/v1/documents                             │   │
│  │ - GET /api/v1/documents/{id}                        │   │
│  │ - GET /api/v1/documents/{id}/chunks                │   │
│  └─────────────────────────────────────────────────────┘   │
└──────────────┬──────────────────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────────────────┐
│              Service Layer (Orchestrator)                   │
│  DocumentIntelligenceService                                │
│  ┌─────────────────────────────────────────────────────┐   │
│  │ Responsibilities:                                    │   │
│  │ - Coordinate agents                                 │   │
│  │ - Manage workflow                                   │   │
│  │ - Track document registry                           │   │
│  │ - Handle errors                                     │   │
│  └─────────────────────────────────────────────────────┘   │
└──────────────┬───────────────────┬──────────────────────────┘
               │                   │
      ┌────────▼────────┐  ┌───────▼──────────┐
      │ Ingestion Agent │  │ Indexing Agent   │
      │                │  │                  │
      │ Text           │  │ Embeddings       │
      │ Extraction     │  │ Vector Storage   │
      │                │  │                  │
      │ Methods:       │  │ Methods:         │
      │ - process_     │  │ - chunk_text()   │
      │   document()   │  │ - generate_      │
      │ - _extract_    │  │   embeddings()   │
      │   from_pdf()   │  │ - add_chunks_    │
      │ - _extract_    │  │   to_index()     │
      │   from_image() │  │ - search_        │
      │ - validate_    │  │   similar_       │
      │   file()       │  │   chunks()       │
      └────────────────┘  └───────┬──────────┘
                                  │
                          ┌───────▼────────┐
                          │  QA Agent      │
                          │                │
                          │ Answer Gen     │
                          │                │
                          │ Methods:       │
                          │ - answer_      │
                          │   question()   │
                          │ - _generate_   │
                          │   answer()     │
                          │ - ask_         │
                          │   multiple_    │
                          │   questions()  │
                          │ - get_answer_  │
                          │   with_        │
                          │   citations()  │
                          └────────────────┘

               │
               ▼
┌─────────────────────────────────────────────────────────────┐
│                   Data Storage Layer                        │
│  ┌──────────────────┐  ┌──────────────────┐                │
│  │   File Storage   │  │  Vector Database │                │
│  │  (uploads/)      │  │  (FAISS)         │                │
│  │                  │  │  (vector_db/)    │                │
│  │ - PDFs           │  │                  │                │
│  │ - Images         │  │ - Index          │                │
│  │ - Text files     │  │ - Metadata (JSON)│                │
│  └──────────────────┘  └──────────────────┘                │
└─────────────────────────────────────────────────────────────┘
```

## Detailed Component Descriptions

### 1. API Layer (FastAPI)

**File:** `app/api/routes.py`

**Purpose:** HTTP interface for client interactions

**Endpoints:**

| Method | Path                     | Function                       |
| ------ | ------------------------ | ------------------------------ |
| POST   | `/upload`                | Upload document for processing |
| POST   | `/ask`                   | Query documents with questions |
| GET    | `/documents`             | List all documents             |
| GET    | `/documents/{id}`        | Get document metadata          |
| GET    | `/documents/{id}/chunks` | Retrieve document chunks       |
| GET    | `/health`                | Health check                   |

**Request/Response Pattern:**

```
Client Request → Validation → Route Handler → Service Call → Response
```

**Error Handling:**

- File type validation (400)
- File size validation (413)
- Document not found (404)
- Processing errors (500)

### 2. Service Layer (DocumentIntelligenceService)

**File:** `app/services/document_service.py`

**Purpose:** Orchestrate multi-agent workflow

**Key Responsibilities:**

1. **Document Upload Pipeline:**

   ```
   File Received
   ↓
   Validate File
   ↓
   Ingestion Agent (Extract Text)
   ↓
   Indexing Agent (Chunk & Embed)
   ↓
   Store Metadata
   ↓
   Return Document ID
   ```

2. **Question Answering Pipeline:**

   ```
   Question Received
   ↓
   Validate Document ID (if specified)
   ↓
   QA Agent (Retrieve & Answer)
   ↓
   Format Response
   ↓
   Return Answer + Sources
   ```

3. **Document Registry:**
   - Tracks all processed documents
   - Stores metadata in memory
   - Maps document_id → metadata

### 3. Ingestion Agent

**File:** `app/agents/ingestion_agent.py`

**Purpose:** Extract text from various document formats

**Processing Flow:**

```
Document File
│
├─ Validate Format & Size
│
├─ If PDF:
│  ├─ Try pdfplumber (text extraction)
│  └─ Fallback: pdf2image + OCR
│
└─ If Image:
   └─ pytesseract OCR

Output: Raw Text + Metadata
```

**Key Technologies:**

- **PDFs:** pdfplumber (main), pdf2image + pytesseract (fallback)
- **Images:** pytesseract (Tesseract OCR)
- **Validation:** File type & size checks

**Error Handling:**

- Graceful fallback from PDF parsing to OCR
- Detailed error logging
- Non-blocking failures (partial extraction accepted)

### 4. Indexing Agent

**File:** `app/agents/indexing_agent.py`

**Purpose:** Create embeddings and manage vector search

**Processing Flow:**

```
Raw Text
│
├─ Chunk Text
│  ├─ Split by sentences
│  ├─ Respect chunk_size limit
│  └─ Add overlap for context
│
├─ Generate Embeddings
│  ├─ Use sentence-transformers
│  └─ 384-dimensional vectors
│
└─ Store in FAISS
   ├─ Add to index
   ├─ Store metadata
   └─ Persist to disk

Output: Indexed embeddings with metadata
```

**Chunking Strategy:**

```
Input:  "Sentence 1. Sentence 2. Sentence 3. Sentence 4."
Output:
  Chunk 0: "Sentence 1. Sentence 2."
  Chunk 1: "Sentence 2. Sentence 3."  (overlap)
  Chunk 2: "Sentence 3. Sentence 4."  (overlap)
```

**Vector Storage (FAISS):**

- Index type: IndexFlatL2 (exact search)
- Distance metric: L2 (Euclidean)
- Scalability: Up to millions of vectors
- Persistence: Serialized to disk

**Metadata Storage:**

```json
{
  "chunk_id_123": {
    "document_id": "doc_456",
    "chunk_index": 0,
    "text": "Chunk content...",
    "length": 256,
    "added_at": "2026-01-28T10:30:05"
  }
}
```

### 5. QA Agent

**File:** `app/agents/qa_agent.py`

**Purpose:** Generate answers to user questions

**Processing Flow:**

```
User Question
│
├─ Encode Question to Embedding
│
├─ Search FAISS Index
│  └─ Find k most similar chunks
│
├─ Generate Answer
│  ├─ Sort by similarity
│  └─ Synthesize from top chunks
│
└─ Calculate Confidence
   └─ Average similarity of retrieved chunks

Output: Answer + Sources + Confidence
```

**Confidence Scoring:**

```
Confidence = Average(similarity_scores) / max_similarity

Range: 0.0 to 1.0
- 0.0 = No relevant content found
- 1.0 = Perfect match
```

**Answer Synthesis (Current):**

```
Combine top 3 chunks with highest similarity
Simple concatenation with context preservation
```

**Future:** LLM-based answer generation using GPT-4

## Data Models

### Document Schema

```python
Document:
  - document_id: UUID
  - file_name: str
  - file_size: int
  - file_type: str (pdf, jpg, png)
  - upload_timestamp: datetime
  - processed_at: datetime
  - chunk_count: int
  - total_length: int
  - ingestion_metadata: dict
    - pages: int
    - extraction_method: str
    - character_count: int
```

### Chunk Schema

```python
Chunk:
  - chunk_id: str
  - document_id: UUID
  - text: str
  - chunk_index: int
  - embedding: List[float] (384 dims)
  - length: int
  - added_at: datetime
```

### Question/Answer Schema

```python
Question:
  - document_id: UUID (optional)
  - question: str
  - top_k: int

Answer:
  - question: str
  - answer: str
  - sources: List[Source]
    - chunk_id: str
    - document_id: UUID
    - text_snippet: str
    - similarity_score: float
  - confidence_score: float
  - processing_time: float
```

## Workflow Diagrams

### Upload Workflow

```
User
  │
  └─→ POST /upload {file}
       │
       ├─→ Save File to uploads/
       │
       ├─→ IngestionAgent.process_document()
       │   ├─→ Validate file
       │   ├─→ Extract text (PDF parsing or OCR)
       │   └─→ Return raw text
       │
       ├─→ IndexingAgent.chunk_text()
       │   ├─→ Split into sentences
       │   ├─→ Group into chunks
       │   └─→ Return chunk list
       │
       ├─→ IndexingAgent.generate_embeddings()
       │   └─→ Create 384-dim vectors
       │
       ├─→ IndexingAgent.add_chunks_to_index()
       │   ├─→ Add to FAISS
       │   ├─→ Store metadata
       │   └─→ Persist index
       │
       ├─→ DocumentRegistry.add()
       │
       └─→ Return {document_id, chunks, status}
```

### Query Workflow

```
User
  │
  └─→ POST /ask {question, document_id?, top_k}
       │
       ├─→ IndexingAgent.generate_embeddings([question])
       │
       ├─→ IndexingAgent.search_similar_chunks()
       │   ├─→ FAISS.search()
       │   ├─→ Convert distances to similarity
       │   └─→ Retrieve top_k chunks
       │
       ├─→ Filter by document_id (if specified)
       │
       ├─→ QAAgent._generate_answer()
       │   └─→ Synthesize from chunks
       │
       ├─→ Calculate confidence_score
       │
       └─→ Return {answer, sources, confidence, time}
```

## Configuration

**File:** `app/core/config.py`

```python
Settings:
  - API Configuration
    - api_title, api_version, debug
  - File Storage
    - upload_dir, max_file_size, allowed_extensions
  - Embedding Configuration
    - embedding_model, chunk_size, chunk_overlap
  - Vector Database
    - vector_db_path, vector_db_metadata_path
```

**Environment Variables:** (from `.env`)

```
OPENAI_API_KEY=optional
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
CHUNK_SIZE=512
CHUNK_OVERLAP=50
MAX_FILE_SIZE=52428800
```

## Logging & Monitoring

**File:** `app/core/logger.py`

**Log Levels:**

- INFO: Important events (startup, document processing)
- WARNING: Non-blocking issues (extraction fallbacks)
- ERROR: Failures requiring attention

**Log Files:**

- `logs_YYYYMMDD.log` - Daily rotating logs
- `stdout` - Real-time console output

## Error Handling Strategy

### By Layer

**API Layer:**

```
HTTPException (400/404/413/500)
└─ Structured error response
   ├─ error: message
   ├─ detail: description
   └─ status_code: HTTP code
```

**Service Layer:**

```
Try-Except with logging
└─ Return error dict
   ├─ success: false
   └─ error: message
```

**Agent Layer:**

```
Try-Except with logging
└─ Return error dict or raise Exception
```

### Error Recovery

**File Validation Failures:**

```
Validation Error → Log Warning → Return 400
```

**Text Extraction Failures:**

```
PDF Parse Failure → Try OCR → Return either result
```

**Embedding Generation Failures:**

```
FAISS Error → Log Error → Return error response
```

## Performance Considerations

### Chunking

- **Default:** 512 tokens per chunk
- **Overlap:** 50 tokens
- **Trade-off:** Larger chunks → fewer embeddings but less precision

### Embeddings

- **Model:** all-MiniLM-L6-v2
- **Dimensions:** 384
- **Speed:** ~10,000 texts/second (CPU)
- **Memory:** ~150MB model size

### Vector Search

- **FAISS Index Type:** IndexFlatL2
- **Search Time:** O(n) with batch processing
- **Scalability:** Up to 1B vectors with hardware

### Caching Opportunities

1. Query embeddings (similar questions)
2. Chunk similarity rankings (popular docs)
3. Document metadata (frequently accessed)

## Security Considerations

### Current Implementation

- ✓ File type validation
- ✓ File size limits
- ✓ Error message sanitization
- ✓ Logging (audit trail)

### Future Enhancements

- [ ] API key authentication
- [ ] Rate limiting
- [ ] User authentication
- [ ] Document access control
- [ ] Encryption at rest
- [ ] HTTPS/TLS

## Scalability Roadmap

### Phase 1: Single Server (Current)

- Local file storage
- In-memory document registry
- Single FAISS index
- Synchronous processing

### Phase 2: Distributed (100+ documents)

- Database for metadata (PostgreSQL)
- Async processing (Celery)
- Sharded FAISS indices

### Phase 3: Enterprise (Millions of documents)

- S3/Azure Blob for files
- Multiple FAISS indices per collection
- GPU-accelerated embeddings
- Kubernetes deployment

## Testing Strategy

### Unit Tests

- Individual agent functionality
- Chunking logic
- Embedding generation

### Integration Tests

- Complete upload workflow
- Query pipeline
- Error scenarios

### Load Tests

- Multi-concurrent uploads
- Batch queries
- Vector search performance

### See:\*\* `test_api.py` for test implementation

---

**Last Updated:** 2026-01-28
**Version:** 1.0.0
