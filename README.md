# Document Intelligence Backend

A sophisticated AI-powered document intelligence system demonstrating multi-agent workflows, REST APIs, and intelligent file orchestration.

## Table of Contents

- [Overview](#overview)
- [System Architecture](#system-architecture)
- [Agent Responsibilities](#agent-responsibilities)
- [API Endpoints](#api-endpoints)
- [Setup Instructions](#setup-instructions)
- [Usage Examples](#usage-examples)
- [Design Decisions](#design-decisions)
- [Future Improvements](#future-improvements)

## Overview

This backend system allows users to:

1. Upload PDF documents and images
2. Automatically extract text using OCR and PDF parsing
3. Process documents through an intelligent multi-agent pipeline
4. Ask natural language questions about uploaded content
5. Retrieve answers with source citations

**Key Features:**

- Multi-agent architecture with clear separation of concerns
- Vector-based semantic search using FAISS
- Support for both text-based PDFs and scanned images (OCR)
- Efficient document chunking with overlap for context preservation
- Confidence scoring for answer quality
- Full REST API with comprehensive error handling

## System Architecture

```
┌─────────────────┐
│   Client/REST   │
│      API        │
└────────┬────────┘
         │
    ┌────▼────────────────────────────┐
    │  DocumentIntelligenceService    │
    │  (Orchestrator)                 │
    │  - Coordinates agents           │
    │  - Manages workflow             │
    │  - Tracks documents             │
    └─┬──────────────────────────────┬┘
      │                              │
   ┌──▼──────────────┐    ┌─────────▼────────────┐
   │ Ingestion Agent │    │  Indexing Agent      │
   │                │    │  - Text Chunking     │
   │ - PDF parsing  │    │  - Embeddings        │
   │ - OCR (images) │    │  - FAISS storage     │
   │ - Text extract │    │  - Similarity search │
   └─────────────────    └─────────┬────────────┘
                                   │
                            ┌──────▼──────────┐
                            │  QA Agent       │
                            │  - Answer gen   │
                            │  - Citation     │
                            │  - Confidence   │
                            └────────────────┘

┌────────────────────────────────────────┐
│         Data Storage Layer             │
├────────────────────────────────────────┤
│ ✓ File uploads (uploads/)              │
│ ✓ FAISS indices (vector_db/)           │
│ ✓ Metadata (JSON)                      │
└────────────────────────────────────────┘
```

### Data Flow

1. **Upload Phase:**
   - User uploads file → API validates → File stored locally

2. **Processing Phase:**
   - Ingestion Agent extracts text (PDF parsing + OCR)
   - Indexing Agent chunks text and generates embeddings
   - Embeddings stored in FAISS with metadata

3. **Query Phase:**
   - User asks question → Query embedded
   - Similarity search finds relevant chunks
   - QA Agent synthesizes answer with citations

## Agent Responsibilities

### 1. Ingestion Agent (`app/agents/ingestion_agent.py`)

**Responsibility:** Extract text from documents

**Key Methods:**

- `process_document(file_path)` - Main entry point for text extraction
- `_extract_from_pdf(file_path)` - PDF text extraction using pdfplumber
- `_extract_pdf_via_ocr(file_path)` - Fallback OCR for scanned PDFs
- `_extract_from_image(file_path)` - Image text extraction using Tesseract
- `validate_file(file_path)` - File format and size validation

**Handles:**

- ✓ PDF documents (both text and scanned)
- ✓ Image files (JPG, PNG)
- ✓ File validation
- ✓ Error handling with graceful degradation

**Output:** Raw text with extraction metadata

### 2. Indexing Agent (`app/agents/indexing_agent.py`)

**Responsibility:** Create embeddings and manage vector storage

**Key Methods:**

- `chunk_text(text, document_id)` - Split text into overlapping chunks
- `generate_embeddings(texts)` - Create vector embeddings using sentence-transformers
- `add_chunks_to_index(chunks, document_id)` - Store embeddings in FAISS
- `search_similar_chunks(query, k)` - Semantic similarity search
- `get_document_chunks(document_id)` - Retrieve document's chunks

**Technology:**

- **Chunking:** Sentence-based with configurable overlap
- **Embeddings:** sentence-transformers/all-MiniLM-L6-v2 (384-dimensional)
- **Vector DB:** FAISS (CPU-based, scalable to millions of vectors)

**Output:** Indexed embeddings ready for semantic search

### 3. QA Agent (`app/agents/qa_agent.py`)

**Responsibility:** Answer questions based on indexed content

**Key Methods:**

- `answer_question(question, document_id, top_k)` - Main QA pipeline
- `_generate_answer(question, chunks)` - Synthesize answer from context
- `ask_multiple_questions(questions)` - Batch question processing
- `get_answer_with_citations(question)` - Formatted answer with sources

**Features:**

- Retrieves top-k most relevant chunks
- Synthesizes coherent answers from multiple sources
- Provides confidence scoring based on similarity
- Generates source citations

**Output:** Structured answer with confidence scores and citations

## API Endpoints

### Base URL

```
http://localhost:8000/api/v1
```

### 1. Upload Document

```http
POST /upload
Content-Type: multipart/form-data

Body:
  file: <binary file data>
```

**Request:**

- `file`: PDF or image file (max 50MB)

**Response:**

```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "file_name": "document.pdf",
  "file_size": 1024000,
  "upload_timestamp": "2026-01-28T10:30:00",
  "status": "completed",
  "message": "Successfully processed document with 15 chunks"
}
```

**Status Codes:**

- `200` - Success
- `400` - Invalid file type
- `413` - File too large
- `500` - Processing error

### 2. Ask Question

```http
POST /ask
Content-Type: application/json

{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "question": "What are the main points discussed?",
  "top_k": 3
}
```

**Request Fields:**

- `document_id` (optional): UUID - Limit search to specific document
- `question` (required): string - The question to answer
- `top_k` (optional): integer - Number of relevant chunks to retrieve (default: 3)

**Response:**

```json
{
  "question": "What are the main points discussed?",
  "answer": "The document discusses... [synthesized answer]",
  "sources": [
    {
      "chunk_id": "550e8400-e29b-41d4-a716-446655440000_chunk_0",
      "document_id": "550e8400-e29b-41d4-a716-446655440000",
      "text_snippet": "This document covers...",
      "similarity_score": 0.85
    }
  ],
  "confidence_score": 0.82,
  "processing_time": 0.245
}
```

### 3. List Documents

```http
GET /documents
```

**Response:**

```json
{
  "success": true,
  "total_documents": 2,
  "documents": [
    {
      "document_id": "550e8400-e29b-41d4-a716-446655440000",
      "file_name": "document.pdf",
      "file_size": 1024000,
      "file_type": "pdf",
      "upload_timestamp": "2026-01-28T10:30:00",
      "processed_at": "2026-01-28T10:30:05",
      "chunk_count": 15,
      "total_length": 8500
    }
  ]
}
```

### 4. Get Document Info

```http
GET /documents/{document_id}
```

**Response:**

```json
{
  "success": true,
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "file_name": "document.pdf",
  "file_size": 1024000,
  "file_type": "pdf",
  "upload_timestamp": "2026-01-28T10:30:00",
  "processed_at": "2026-01-28T10:30:05",
  "chunk_count": 15,
  "total_length": 8500,
  "ingestion_metadata": {
    "pages": 5,
    "extraction_method": "pdfplumber",
    "character_count": 8500
  }
}
```

### 5. Get Document Chunks

```http
GET /documents/{document_id}/chunks
```

**Response:**

```json
{
  "success": true,
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "chunk_count": 15,
  "chunks": [
    {
      "chunk_id": "550e8400-e29b-41d4-a716-446655440000_chunk_0",
      "document_id": "550e8400-e29b-41d4-a716-446655440000",
      "text": "First paragraph of document...",
      "chunk_index": 0,
      "length": 512,
      "added_at": "2026-01-28T10:30:05"
    }
  ]
}
```

### 6. Health Check

```http
GET /health
```

**Response:**

```json
{
  "status": "healthy",
  "service": "Document Intelligence API",
  "version": "1.0.0"
}
```

## Setup Instructions

### Prerequisites

- Python 3.9+
- pip or conda
- Tesseract OCR (for image processing)

### 1. Install Tesseract OCR

**Windows:**

```bash
# Download installer from https://github.com/UB-Mannheim/tesseract/wiki
# Or use chocolatey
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

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

```bash
cp .env.example .env
# Edit .env with your settings (optional, defaults are provided)
```

### 5. Run the Server

```bash
python main.py
```

Or using uvicorn directly:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 6. Access API Documentation

- Swagger UI: http://localhost:8000/api/docs
- ReDoc: http://localhost:8000/api/redoc

## Usage Examples

### Example 1: Upload and Query a Document

#### Step 1: Upload Document

```bash
curl -X POST "http://localhost:8000/api/v1/upload" \
  -H "accept: application/json" \
  -F "file=@sample.pdf"
```

**Response:**

```json
{
  "document_id": "a1b2c3d4-e5f6-47g8-h9i0-j1k2l3m4n5o6",
  "file_name": "sample.pdf",
  "file_size": 250000,
  "upload_timestamp": "2026-01-28T10:30:00",
  "status": "completed",
  "message": "Successfully processed document with 20 chunks"
}
```

#### Step 2: Ask a Question

```bash
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "document_id": "a1b2c3d4-e5f6-47g8-h9i0-j1k2l3m4n5o6",
    "question": "What is the main topic of the document?",
    "top_k": 5
  }'
```

**Response:**

```json
{
  "question": "What is the main topic of the document?",
  "answer": "The document discusses... [answer synthesized from chunks]",
  "sources": [
    {
      "chunk_id": "a1b2c3d4-e5f6-47g8-h9i0-j1k2l3m4n5o6_chunk_2",
      "document_id": "a1b2c3d4-e5f6-47g8-h9i0-j1k2l3m4n5o6",
      "text_snippet": "This document covers...",
      "similarity_score": 0.89
    },
    {
      "chunk_id": "a1b2c3d4-e5f6-47g8-h9i0-j1k2l3m4n5o6_chunk_5",
      "document_id": "a1b2c3d4-e5f6-47g8-h9i0-j1k2l3m4n5o6",
      "text_snippet": "Key concepts include...",
      "similarity_score": 0.87
    }
  ],
  "confidence_score": 0.88,
  "processing_time": 0.156
}
```

### Example 2: List All Uploaded Documents

```bash
curl -X GET "http://localhost:8000/api/v1/documents" \
  -H "accept: application/json"
```

### Example 3: Get Document Info

```bash
curl -X GET "http://localhost:8000/api/v1/documents/a1b2c3d4-e5f6-47g8-h9i0-j1k2l3m4n5o6" \
  -H "accept: application/json"
```

### Example 4: Query Across All Documents

```bash
curl -X POST "http://localhost:8000/api/v1/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Summarize all documents",
    "top_k": 10
  }'
```

Note: Omit `document_id` to search across all uploaded documents.

## Design Decisions

### 1. Multi-Agent Architecture

**Decision:** Separate agents for Ingestion, Indexing, and QA

**Rationale:**

- **Separation of Concerns:** Each agent has a single, well-defined responsibility
- **Reusability:** Agents can be used independently or orchestrated differently
- **Testability:** Easy to test each agent in isolation
- **Scalability:** Each agent can be optimized or parallelized independently
- **Maintainability:** Changes to one agent don't affect others

### 2. FAISS for Vector Storage

**Decision:** Use FAISS (CPU-based) instead of external vector DB

**Rationale:**

- **Simplicity:** No external dependencies or network calls
- **Cost Effective:** No cloud services required
- **Performance:** Suitable for documents up to millions of vectors
- **Portability:** Indexes stored locally, easy to backup/share
- **Future-Ready:** Can be swapped with Pinecone/Weaviate for scale

**Trade-off:** CPU-only (can add GPU support via `faiss-gpu`)

### 3. Sentence-Transformers for Embeddings

**Decision:** Use sentence-transformers/all-MiniLM-L6-v2

**Rationale:**

- **Quality:** Strong semantic understanding without fine-tuning
- **Speed:** Lightweight (380MB) and fast inference
- **Dimension:** 384-dimensional embeddings (good balance)
- **No API Calls:** Works locally, no OpenAI dependency
- **Proven:** Used in production by many systems

**Alternative:** Could use OpenAI embeddings for higher quality (API cost)

### 4. Synchronous Processing

**Decision:** Implement synchronous (blocking) pipeline

**Rationale:**

- **Simplicity:** Easier to implement and debug
- **Atomicity:** Complete processing before returning to user
- **Immediate Feedback:** Users know status right away
- **Error Handling:** Clear error propagation

**Future:** Async processing with job queues for very large files (100MB+)

### 5. Local File Storage

**Decision:** Store uploaded files locally in `/uploads` directory

**Rationale:**

- **No External Dependencies:** S3/Azure not required
- **Development Friendly:** Easy to inspect files locally
- **Privacy:** Files never sent to cloud
- **Cost:** No cloud storage costs

**Trade-off:** Single-server deployment; for multi-server setup, would need S3/NFS

### 6. Configurable Chunk Strategy

**Decision:** Sentence-based chunking with overlap

**Rationale:**

- **Natural Boundaries:** Sentences are semantic units
- **Overlap Preservation:** Context across chunk boundaries
- **Configurability:** Easy to adjust chunk_size and overlap
- **Quality:** Maintains sentence structure in embeddings

**Alternative Considered:** Token-based chunking (more precise but harder to read)

### 7. Confidence Scoring

**Decision:** Calculate confidence from similarity scores

**Rationale:**

- **User Trust:** Scores indicate answer reliability
- **Simple:** Based on embedding similarity (0-1 range)
- **Interpretable:** Higher score = more confident
- **Comparable:** Easy to set thresholds or filter results

## Future Improvements

### 1. Advanced Answer Generation

**Current:** Simple synthesis from top chunks
**Future:**

- Integrate OpenAI GPT-4 for sophisticated answer generation
- Fine-tune models on domain-specific data
- Implement multi-turn conversation with context

### 2. Asynchronous Processing

**Current:** Synchronous pipeline blocks until complete
**Future:**

- Use Celery + Redis for background tasks
- Return job IDs, allow users to poll status
- Enable processing of very large files (100MB+)
- Implement batch operations

### 3. Hybrid Search

**Current:** Pure semantic search via embeddings
**Future:**

- Combine BM25 (keyword) + semantic search
- Implement re-ranking for quality
- Support phrase queries and exact matches
- Add filters (date, author, category)

### 4. Multi-Modal Support

**Current:** Text + Images (OCR)
**Future:**

- Process tables and charts with vision models
- Extract structured data from documents
- Support audio transcription
- Video document indexing

### 5. Persistent Storage

**Current:** In-memory document registry
**Future:**

- PostgreSQL for document metadata
- Full-text search on extracted content
- User authentication and document access control
- Audit logs and versioning

### 6. Advanced Chunking

**Current:** Fixed-size sentence-based chunks
**Future:**

- Adaptive chunking based on content structure
- Preserve document hierarchy (sections, subsections)
- Smart splitting for code and tables
- Language-aware chunking for multilingual documents

### 7. Quality Metrics

**Current:** Basic confidence scoring
**Future:**

- Human feedback loop for answer quality
- BLEU/ROUGE metrics for answer evaluation
- User ratings and feedback storage
- A/B testing infrastructure

### 8. Caching & Performance

**Current:** Every query generates new embeddings
**Future:**

- Cache query embeddings
- Implement LRU cache for frequent queries
- Batch embedding generation
- Compression of vector indices

### 9. Scalability

**Current:** Single server, local FAISS
**Future:**

- Distributed vector indices (FAISS with sharding)
- Load balancing across servers
- Stream processing for large files
- Kubernetes deployment

### 10. Monitoring & Observability

**Current:** Basic file logging
**Future:**

- ELK stack (Elasticsearch, Logstash, Kibana)
- Prometheus metrics and Grafana dashboards
- Distributed tracing (Jaeger)
- Performance profiling and alerts

## Error Handling

The API returns structured error responses:

```json
{
  "error": "Invalid File Type",
  "detail": "Unsupported file type: xlsx",
  "status_code": 400
}
```

**Common Errors:**

- `400` - Bad request (invalid file type, malformed JSON)
- `404` - Resource not found (document doesn't exist)
- `413` - Payload too large (file exceeds size limit)
- `500` - Server error (processing failure)

## Project Structure

```
document_intelligence/
├── app/
│   ├── agents/
│   │   ├── ingestion_agent.py      # Text extraction
│   │   ├── indexing_agent.py       # Embeddings & vector storage
│   │   └── qa_agent.py             # Question answering
│   ├── api/
│   │   └── routes.py               # REST endpoints
│   ├── core/
│   │   ├── config.py               # Configuration
│   │   └── logger.py               # Logging setup
│   ├── models/
│   │   └── schemas.py              # Pydantic models
│   ├── services/
│   │   └── document_service.py     # Orchestrator service
│   └── __init__.py
├── uploads/                         # Uploaded files (auto-created)
├── vector_db/                       # FAISS indices (auto-created)
├── main.py                          # FastAPI application entry
├── requirements.txt                 # Python dependencies
├── .env.example                     # Configuration template
├── .gitignore                       # Git ignore rules
└── README.md                        # This file
```

## License

This project is provided as-is for educational and demonstration purposes.

## Questions & Support

For questions about the architecture, implementation details, or improvements, refer to the comments in the source code and docstrings throughout the project.
