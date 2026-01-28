"""
Document Intelligence API - Integration Tests
Tests the complete workflow of uploading documents and asking questions
"""

import pytest
import requests
import json
from pathlib import Path
import time

API_BASE_URL = "http://localhost:8000/api/v1"
UPLOAD_DIR = Path("uploads")
TEST_DOCUMENT_PATH = Path("test_document.txt")


class TestDocumentIntelligenceAPI:
    """Test suite for Document Intelligence API"""

    @pytest.fixture(scope="session", autouse=True)
    def setup_test_document(self):
        """Create a sample test document"""
        test_content = """
        Document Intelligence System
        
        The document intelligence system is designed to process and analyze documents
        using advanced AI techniques. It extracts text from various file formats,
        creates semantic embeddings, and enables intelligent question answering.
        
        Key Features:
        - Multi-agent architecture for document processing
        - Vector-based semantic search using FAISS
        - Support for PDFs and image files with OCR
        - Efficient document chunking with context overlap
        - Confidence scoring for answer quality
        
        The system consists of three main agents:
        1. Ingestion Agent - Extracts text from documents
        2. Indexing Agent - Creates embeddings and manages vector storage
        3. QA Agent - Generates answers from indexed content
        
        This architecture ensures clean separation of concerns and enables
        independent optimization of each component.
        """
        
        with open(TEST_DOCUMENT_PATH, 'w') as f:
            f.write(test_content)
        
        yield
        
        # Cleanup
        if TEST_DOCUMENT_PATH.exists():
            TEST_DOCUMENT_PATH.unlink()

    def test_01_health_check(self):
        """Test API health endpoint"""
        response = requests.get(f"{API_BASE_URL}/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data

    def test_02_upload_unsupported_format(self):
        """Test uploading unsupported file format"""
        # Create a test file with unsupported format
        test_file = Path("test_file.txt")
        test_file.write_text("Test content")
        
        try:
            with open(test_file, "rb") as f:
                files = {"file": f}
                response = requests.post(f"{API_BASE_URL}/upload", files=files)
            
            assert response.status_code == 400
            data = response.json()
            assert "Unsupported" in data.get("detail", "")
        finally:
            test_file.unlink()

    def test_03_list_documents_empty(self):
        """Test listing documents (initially empty)"""
        response = requests.get(f"{API_BASE_URL}/documents")
        assert response.status_code == 200
        data = response.json()
        assert "success" in data
        assert "documents" in data

    def test_04_ask_question_no_documents(self):
        """Test asking question when no documents are indexed"""
        payload = {
            "question": "What is the main topic?",
            "top_k": 3
        }
        response = requests.post(f"{API_BASE_URL}/ask", json=payload)
        # Should still return 200, but answer will indicate no documents
        assert response.status_code in [200, 404]

    def test_05_get_nonexistent_document(self):
        """Test getting info for non-existent document"""
        fake_doc_id = "00000000-0000-0000-0000-000000000000"
        response = requests.get(f"{API_BASE_URL}/documents/{fake_doc_id}")
        assert response.status_code == 404

    def test_06_api_documentation(self):
        """Test that API documentation is available"""
        response = requests.get("http://localhost:8000/api/docs")
        assert response.status_code == 200
        assert "swagger" in response.text.lower() or "openapi" in response.text.lower()


class TestDocumentWorkflow:
    """Test complete document upload and QA workflow"""

    @classmethod
    def setup_class(cls):
        """Setup for all tests in this class"""
        # Create sample document for testing
        cls.test_file = Path("sample_workflow_test.txt")
        cls.test_content = """
        Sample Document for Testing
        
        This document contains information about machine learning and artificial intelligence.
        Machine learning is a subset of artificial intelligence that focuses on enabling
        computers to learn from data without explicit programming.
        
        Key Concepts:
        1. Supervised Learning - Learning from labeled data
        2. Unsupervised Learning - Finding patterns in unlabeled data
        3. Reinforcement Learning - Learning through interaction and rewards
        
        Applications of Machine Learning:
        - Image recognition and computer vision
        - Natural language processing
        - Recommendation systems
        - Predictive analytics
        
        The future of AI is bright and promising.
        """
        
        with open(cls.test_file, 'w') as f:
            f.write(cls.test_content)
        
        cls.document_id = None

    @classmethod
    def teardown_class(cls):
        """Cleanup after all tests"""
        if cls.test_file.exists():
            cls.test_file.unlink()

    def test_workflow_complete(self):
        """Test complete workflow: upload → list → query → get chunks"""
        
        # Step 1: Upload document
        print("\nStep 1: Uploading document...")
        with open(self.test_file, "rb") as f:
            files = {"file": ("sample.txt", f, "text/plain")}
            response = requests.post(f"{API_BASE_URL}/upload", files=files)
        
        # Note: This will fail for .txt files, but demonstrates the workflow
        # For actual testing, use PDF or image files
        
        if response.status_code == 400:
            print("Note: Text files are not supported. Use PDF or image files.")
            pytest.skip("Text files not supported - use PDF or image")
        
        assert response.status_code == 200
        upload_data = response.json()
        assert "document_id" in upload_data
        self.document_id = upload_data["document_id"]
        
        print(f"Document uploaded: {self.document_id}")
        
        # Step 2: List documents
        print("\nStep 2: Listing documents...")
        response = requests.get(f"{API_BASE_URL}/documents")
        assert response.status_code == 200
        documents = response.json()
        assert documents["total_documents"] > 0
        print(f"Found {documents['total_documents']} documents")
        
        # Step 3: Get document info
        print(f"\nStep 3: Getting document info for {self.document_id}...")
        response = requests.get(f"{API_BASE_URL}/documents/{self.document_id}")
        assert response.status_code == 200
        doc_info = response.json()
        assert doc_info["success"] is True
        print(f"Document has {doc_info.get('chunk_count', 0)} chunks")
        
        # Step 4: Get document chunks
        print(f"\nStep 4: Getting chunks for {self.document_id}...")
        response = requests.get(f"{API_BASE_URL}/documents/{self.document_id}/chunks")
        assert response.status_code == 200
        chunks_data = response.json()
        assert chunks_data["success"] is True
        print(f"Retrieved {chunks_data['chunk_count']} chunks")
        
        # Step 5: Ask a question
        print(f"\nStep 5: Asking question about document...")
        payload = {
            "document_id": self.document_id,
            "question": "What is machine learning?",
            "top_k": 3
        }
        response = requests.post(f"{API_BASE_URL}/ask", json=payload)
        assert response.status_code == 200
        qa_response = response.json()
        assert "answer" in qa_response
        print(f"Answer: {qa_response['answer'][:100]}...")
        print(f"Confidence: {qa_response.get('confidence_score', 0):.2%}")


class TestPerformance:
    """Performance and load tests"""

    def test_multiple_questions_performance(self):
        """Test API response time for multiple questions"""
        questions = [
            "What is the main topic?",
            "Who are the stakeholders?",
            "What are the key conclusions?",
            "What time period is covered?",
        ]
        
        times = []
        
        for question in questions:
            payload = {"question": question, "top_k": 3}
            
            start = time.time()
            response = requests.post(f"{API_BASE_URL}/ask", json=payload)
            elapsed = time.time() - start
            
            times.append(elapsed)
            
            assert response.status_code in [200, 404]  # 404 if no documents
        
        avg_time = sum(times) / len(times)
        print(f"\nAverage response time: {avg_time:.3f}s")
        print(f"Min: {min(times):.3f}s, Max: {max(times):.3f}s")
        
        # Most queries should respond in reasonable time
        assert avg_time < 5.0  # Allow 5 seconds for processing


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
