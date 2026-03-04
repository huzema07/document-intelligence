from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from fastapi.responses import JSONResponse, RedirectResponse
import os
import aiofiles
from pathlib import Path
from app.core.logger import logger
from app.core.config import settings
from app.models.schemas import (
    UploadResponse, QuestionRequest, QuestionResponse,
    ErrorResponse, UploadRequest
)
from app.services.document_service import get_service
from datetime import datetime

router = APIRouter(prefix="/api/v1", tags=["document_intelligence"])


@router.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    """
    Upload a document (PDF or Image) for processing.
    
    The file will be:
    1. Validated
    2. Extracted (text/OCR)
    3. Chunked and embedded
    4. Stored in vector database
    
    Returns:
        UploadResponse with document_id and processing status
    """
    logger.info(f"Received upload request for file: {file.filename}")

    try:
        # Validate file type
        file_ext = Path(file.filename).suffix.lower().strip(".")
        if file_ext not in settings.allowed_extensions:
            logger.warning(f"Unsupported file type: {file_ext}")
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type. Allowed: {', '.join(settings.allowed_extensions)}"
            )

        # Save uploaded file
        file_path = settings.upload_dir / file.filename
        file_size = 0
        
        async with aiofiles.open(file_path, "wb") as buffer:
            content = await file.read()
            file_size = len(content)
            await buffer.write(content)
        
        logger.info(f"File saved to {file_path}, size: {file_size} bytes")

        # Check file size
        if file_size > settings.max_file_size:
            file_path.unlink()  # Delete the file
            logger.warning(f"File size exceeds limit: {file_size}")
            raise HTTPException(
                status_code=413,
                detail=f"File size exceeds maximum allowed ({settings.max_file_size} bytes)"
            )

        # Process document through pipeline
        service = get_service()
        result = service.upload_and_process_document(str(file_path), file.filename)

        if not result["success"]:
            logger.error(f"Document processing failed: {result['error']}")
            raise HTTPException(
                status_code=500,
                detail=result["error"]
            )

        logger.info(f"Document processed successfully: {result['document_id']}")

        return UploadResponse(
            document_id=result["document_id"],
            file_name=file.filename,
            file_size=result["file_size"],
            upload_timestamp=datetime.fromisoformat(result["upload_timestamp"]),
            status="completed",
            message=result["message"]
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading document: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/ask")
async def ask_info():
    return RedirectResponse(url="/api/docs#/document_intelligence/ask_question_api_v1_ask_post")


@router.post("/ask", response_model=QuestionResponse)
async def ask_question(request: QuestionRequest):
    """
    Ask a question about indexed documents.
    
    The question will be:
    1. Processed to find relevant document chunks
    2. Synthesized into an answer
    3. Returned with source references
    
    Args:
        QuestionRequest containing:
        - document_id: Optional ID to limit search scope
        - question: The question to answer
        - top_k: Number of relevant chunks to retrieve (default 3)
    
    Returns:
        QuestionResponse with answer and sources
    """
    logger.info(f"Received question: {request.question}")

    try:
        service = get_service()
        result = service.answer_question(
            question=request.question,
            document_id=request.document_id if hasattr(request, 'document_id') else None,
            top_k=request.top_k
        )

        if not result["success"]:
            logger.warning(f"Question answering failed: {result.get('error', 'Unknown error')}")
            raise HTTPException(
                status_code=404,
                detail=result.get("answer", "Could not answer question")
            )

        logger.info(f"Question answered successfully with {len(result['sources'])} sources")

        return QuestionResponse(
            question=request.question,
            answer=result["answer"],
            sources=result["sources"],
            confidence_score=result["confidence_score"],
            processing_time=result["processing_time"]
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing question: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents")
async def list_documents():
    """
    List all uploaded and processed documents.
    
    Returns:
        List of documents with metadata
    """
    try:
        service = get_service()
        result = service.list_documents()
        logger.info(f"Retrieved {result['total_documents']} documents")
        return result

    except Exception as e:
        logger.error(f"Error listing documents: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents/{document_id}")
async def get_document(document_id: str):
    """
    Get metadata for a specific document.
    
    Args:
        document_id: UUID of the document
        
    Returns:
        Document metadata
    """
    try:
        service = get_service()
        result = service.get_document_info(document_id)

        if not result["success"]:
            logger.warning(f"Document not found: {document_id}")
            raise HTTPException(status_code=404, detail=result["error"])

        logger.info(f"Retrieved document info: {document_id}")
        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting document: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents/{document_id}/chunks")
async def get_document_chunks(document_id: str):
    """
    Get all chunks for a specific document.
    
    Args:
        document_id: UUID of the document
        
    Returns:
        List of chunks with metadata
    """
    try:
        service = get_service()
        result = service.get_document_chunks(document_id)

        if not result["success"]:
            logger.warning(f"Could not retrieve chunks for document: {document_id}")
            raise HTTPException(status_code=404, detail=result["error"])

        logger.info(f"Retrieved {result['chunk_count']} chunks for document {document_id}")
        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting document chunks: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Document Intelligence API",
        "version": "1.0.0"
    }
