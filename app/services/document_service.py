import os
import uuid
from pathlib import Path
from datetime import datetime
from typing import Optional
from app.core.logger import logger
from app.core.config import settings
from app.agents.ingestion_agent import IngestionAgent
from app.agents.indexing_agent import IndexingAgent
from app.agents.qa_agent import QAAgent


class DocumentIntelligenceService:
    """
    Orchestrator service that coordinates all three agents (Ingestion, Indexing, QA).
    Manages the workflow for document processing and question answering.
    """

    def __init__(self):
        """Initialize all agents"""
        logger.info("Initializing DocumentIntelligenceService")
        self.ingestion_agent = IngestionAgent()
        self.indexing_agent = IndexingAgent()
        self.qa_agent = QAAgent(self.indexing_agent)
        self.document_registry = {}  # Keep track of processed documents
        logger.info("DocumentIntelligenceService initialized")

    def upload_and_process_document(self, file_path: str, file_name: str) -> dict:
        """
        Orchestrate the complete document processing pipeline.
        
        Pipeline:
        1. Ingestion Agent - Extract text from file
        2. Indexing Agent - Chunk text and create embeddings
        3. Store document metadata
        
        Args:
            file_path: Path to the uploaded file
            file_name: Original file name
            
        Returns:
            Processing result with document ID
        """
        logger.info(f"Starting document processing pipeline for {file_name}")
        document_id = str(uuid.uuid4())
        
        try:
            # Step 1: Validate file
            validation_result = self.ingestion_agent.validate_file(file_path)
            if not validation_result["valid"]:
                logger.error(f"File validation failed: {validation_result['error']}")
                return {
                    "success": False,
                    "document_id": document_id,
                    "file_name": file_name,
                    "error": validation_result["error"],
                    "status": "failed"
                }

            # Step 2: Ingest document (extract text)
            logger.info("Running Ingestion Agent")
            ingestion_result = self.ingestion_agent.process_document(file_path)
            
            if not ingestion_result["success"]:
                logger.error(f"Ingestion failed: {ingestion_result['error']}")
                return {
                    "success": False,
                    "document_id": document_id,
                    "file_name": file_name,
                    "error": ingestion_result["error"],
                    "status": "failed"
                }

            extracted_text = ingestion_result["text"]
            ingestion_metadata = ingestion_result["metadata"]

            # Step 3: Index document (chunk and embed)
            logger.info("Running Indexing Agent")
            chunks = self.indexing_agent.chunk_text(extracted_text, document_id)
            indexing_result = self.indexing_agent.add_chunks_to_index(chunks, document_id)

            if not indexing_result["success"]:
                logger.error(f"Indexing failed: {indexing_result['error']}")
                return {
                    "success": False,
                    "document_id": document_id,
                    "file_name": file_name,
                    "error": indexing_result["error"],
                    "status": "failed"
                }

            # Step 4: Register document
            self.document_registry[document_id] = {
                "file_name": file_name,
                "file_size": validation_result["file_size"],
                "file_type": validation_result["file_type"],
                "upload_timestamp": datetime.now().isoformat(),
                "processed_at": datetime.now().isoformat(),
                "chunk_count": len(chunks),
                "total_length": len(extracted_text),
                "ingestion_metadata": ingestion_metadata
            }

            logger.info(f"Document {document_id} processed successfully")

            return {
                "success": True,
                "document_id": document_id,
                "file_name": file_name,
                "file_size": validation_result["file_size"],
                "chunk_count": len(chunks),
                "total_vectors": indexing_result["total_vectors"],
                "status": "completed",
                "upload_timestamp": self.document_registry[document_id]["upload_timestamp"],
                "message": f"Successfully processed document with {len(chunks)} chunks"
            }

        except Exception as e:
            logger.error(f"Unexpected error processing document: {str(e)}")
            return {
                "success": False,
                "document_id": document_id,
                "file_name": file_name,
                "error": str(e),
                "status": "failed"
            }

    def answer_question(
        self,
        question: str,
        document_id: Optional[str] = None,
        top_k: int = 3
    ) -> dict:
        """
        Orchestrate the question answering workflow.
        
        Workflow:
        1. Validate inputs
        2. Use QA Agent to generate answer from indexed documents
        
        Args:
            question: The question to answer
            document_id: Optional specific document to search in
            top_k: Number of relevant chunks to retrieve
            
        Returns:
            Answer with sources and metadata
        """
        logger.info(f"Processing question: {question} (document_id: {document_id})")

        try:
            # Validate document if specified
            if document_id and document_id not in self.document_registry:
                logger.warning(f"Document {document_id} not found in registry")
                return {
                    "success": False,
                    "question": question,
                    "answer": f"Document {document_id} not found",
                    "sources": [],
                    "confidence_score": 0.0,
                    "processing_time": 0.0,
                    "error": "Document not found"
                }

            # Use QA Agent to answer
            result = self.qa_agent.answer_question(question, document_id, top_k)
            result["document_id"] = document_id
            return result

        except Exception as e:
            logger.error(f"Error answering question: {str(e)}")
            return {
                "success": False,
                "question": question,
                "answer": f"Error: {str(e)}",
                "sources": [],
                "confidence_score": 0.0,
                "processing_time": 0.0,
                "error": str(e)
            }

    def get_document_info(self, document_id: str) -> dict:
        """Get metadata for a specific document"""
        if document_id not in self.document_registry:
            return {
                "success": False,
                "error": f"Document {document_id} not found"
            }

        return {
            "success": True,
            "document_id": document_id,
            **self.document_registry[document_id]
        }

    def list_documents(self) -> dict:
        """List all processed documents"""
        documents = [
            {
                "document_id": doc_id,
                **doc_info
            }
            for doc_id, doc_info in self.document_registry.items()
        ]

        return {
            "success": True,
            "total_documents": len(documents),
            "documents": documents
        }

    def get_document_chunks(self, document_id: str) -> dict:
        """Get all chunks for a specific document"""
        if document_id not in self.document_registry:
            return {
                "success": False,
                "error": f"Document {document_id} not found"
            }

        chunks = self.indexing_agent.get_document_chunks(document_id)
        return {
            "success": True,
            "document_id": document_id,
            "chunk_count": len(chunks),
            "chunks": chunks
        }


# Global service instance
_service_instance = None


def get_service() -> DocumentIntelligenceService:
    """Get or create the global service instance"""
    global _service_instance
    if _service_instance is None:
        _service_instance = DocumentIntelligenceService()
    return _service_instance
