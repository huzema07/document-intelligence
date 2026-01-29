from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class UploadRequest(BaseModel):
    """Request schema for document upload"""
    file_name: str


class UploadResponse(BaseModel):
    """Response schema for document upload"""
    document_id: str
    file_name: str
    file_size: int
    upload_timestamp: datetime
    status: str
    message: str


class QuestionRequest(BaseModel):
    """Request schema for asking questions"""
    question: str
    document_id: Optional[str] = None
    top_k: int = 3  # Number of relevant chunks to retrieve


class QuestionResponse(BaseModel):
    """Response schema for questions"""
    question: str
    answer: str
    sources: List[dict]  # List of relevant document chunks
    confidence_score: float
    processing_time: float


class DocumentMetadata(BaseModel):
    """Document metadata stored in vector DB"""
    document_id: str
    file_name: str
    file_type: str
    upload_timestamp: datetime
    processed_at: datetime
    chunk_count: int
    total_length: int


class ChunkData(BaseModel):
    """Data structure for document chunks"""
    chunk_id: str
    document_id: str
    text: str
    chunk_index: int
    embedding: Optional[List[float]] = None


class ErrorResponse(BaseModel):
    """Standard error response"""
    error: str
    detail: str
    status_code: int
