import json
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import List, Tuple
import faiss
from sentence_transformers import SentenceTransformer
from app.core.logger import logger
from app.core.config import settings


class IndexingAgent:
    """
    Responsible for chunking text, generating embeddings, and storing them in vector DB.
    Uses FAISS for efficient vector storage and retrieval.
    """

    def __init__(self):
        logger.info("Initializing IndexingAgent")
        self.chunk_size = settings.chunk_size
        self.chunk_overlap = settings.chunk_overlap
        self.embedding_model = SentenceTransformer(settings.embedding_model)
        self.vector_db_path = str(settings.vector_db_dir / "faiss_index")
        self.metadata_path = str(settings.vector_db_dir / "metadata.json")
        self.dimension = 384  # Dimension of all-MiniLM-L6-v2 embeddings
        self.index = None
        self.metadata = {}
        self._load_or_create_index()
        logger.info("IndexingAgent initialized")

    def _load_or_create_index(self):
        """Load existing FAISS index or create a new one"""
        try:
            if Path(self.vector_db_path).exists():
                self.index = faiss.read_index(self.vector_db_path)
                logger.info(f"Loaded existing FAISS index with {self.index.ntotal} vectors")
                
                if Path(self.metadata_path).exists():
                    with open(self.metadata_path, 'r') as f:
                        self.metadata = json.load(f)
                        logger.info(f"Loaded metadata for {len(self.metadata)} chunks")
            else:
                self.index = faiss.IndexFlatL2(self.dimension)
                logger.info("Created new FAISS index")

        except Exception as e:
            logger.error(f"Error loading index: {str(e)}, creating new one")
            self.index = faiss.IndexFlatL2(self.dimension)
            self.metadata = {}

    def chunk_text(self, text: str, document_id: str) -> List[dict]:
        """
        Split text into overlapping chunks.
        
        Args:
            text: The full text to chunk
            document_id: ID of the document
            
        Returns:
            List of chunk dictionaries with metadata
        """
        chunks = []
        chunk_index = 0

        # Split by sentences first for better chunk quality
        sentences = text.split(". ")
        
        current_chunk = ""
        for sentence in sentences:
            if len(current_chunk) + len(sentence) < self.chunk_size:
                current_chunk += sentence + ". "
            else:
                if current_chunk.strip():
                    chunks.append({
                        "chunk_id": f"{document_id}_chunk_{chunk_index}",
                        "document_id": document_id,
                        "text": current_chunk.strip(),
                        "chunk_index": chunk_index,
                        "length": len(current_chunk)
                    })
                    chunk_index += 1

                # Overlap for context
                overlap_text = ". ".join(sentence.split(". ")[-2:]) if ". " in sentence else sentence
                current_chunk = overlap_text + ". " + sentence + ". "

        # Add final chunk
        if current_chunk.strip():
            chunks.append({
                "chunk_id": f"{document_id}_chunk_{chunk_index}",
                "document_id": document_id,
                "text": current_chunk.strip(),
                "chunk_index": chunk_index,
                "length": len(current_chunk)
            })

        logger.info(f"Created {len(chunks)} chunks for document {document_id}")
        return chunks

    def generate_embeddings(self, texts: List[str]) -> np.ndarray:
        """
        Generate embeddings for a list of texts.
        
        Args:
            texts: List of text strings
            
        Returns:
            NumPy array of embeddings
        """
        logger.info(f"Generating embeddings for {len(texts)} texts")
        embeddings = self.embedding_model.encode(texts, convert_to_numpy=True)
        return embeddings

    def add_chunks_to_index(self, chunks: List[dict], document_id: str) -> dict:
        """
        Add chunks and their embeddings to the FAISS index.
        
        Args:
            chunks: List of chunk dictionaries
            document_id: Document ID for metadata
            
        Returns:
            Result dictionary with summary
        """
        try:
            if not chunks:
                return {"success": False, "error": "No chunks provided"}

            # Extract texts and generate embeddings
            texts = [chunk["text"] for chunk in chunks]
            embeddings = self.generate_embeddings(texts)

            # Add to FAISS index
            self.index.add(embeddings)
            logger.info(f"Added {len(embeddings)} embeddings to index")

            # Store metadata
            for i, chunk in enumerate(chunks):
                chunk_id = chunk["chunk_id"]
                self.metadata[chunk_id] = {
                    "document_id": document_id,
                    "chunk_index": chunk["chunk_index"],
                    "text": chunk["text"],
                    "length": chunk["length"],
                    "added_at": datetime.now().isoformat()
                }

            # Save index and metadata
            self._save_index()

            return {
                "success": True,
                "chunks_added": len(chunks),
                "total_vectors": self.index.ntotal,
                "document_id": document_id
            }

        except Exception as e:
            logger.error(f"Error adding chunks to index: {str(e)}")
            return {"success": False, "error": str(e)}

    def _save_index(self):
        """Save FAISS index and metadata to disk"""
        try:
            faiss.write_index(self.index, self.vector_db_path)
            with open(self.metadata_path, 'w') as f:
                json.dump(self.metadata, f, indent=2)
            logger.info("FAISS index and metadata saved")

        except Exception as e:
            logger.error(f"Error saving index: {str(e)}")

    def search_similar_chunks(self, query: str, k: int = 3, document_id: str = None) -> List[dict]:
        """
        Search for the k most similar chunks to a query.

        Args:
            query: Query text
            k: Number of results to return
            document_id: Optional document ID to restrict search scope

        Returns:
            List of similar chunks with similarity scores
        """
        try:
            if self.index.ntotal == 0:
                logger.warning("Vector index is empty")
                return []

            # Generate embedding for query
            query_embedding = self.embedding_model.encode([query], convert_to_numpy=True)

            # When filtering by document_id, search all vectors so we don't miss results
            search_k = self.index.ntotal if document_id else min(k, self.index.ntotal)
            distances, indices = self.index.search(query_embedding, search_k)

            chunk_ids = list(self.metadata.keys())
            results = []
            for i, idx in enumerate(indices[0]):
                if idx < len(chunk_ids):
                    chunk_id = chunk_ids[idx]
                    chunk_data = self.metadata[chunk_id]

                    if document_id and chunk_data["document_id"] != document_id:
                        continue

                    similarity = 1 / (1 + distances[0][i])
                    results.append({
                        "chunk_id": chunk_id,
                        "document_id": chunk_data["document_id"],
                        "text": chunk_data["text"],
                        "similarity_score": float(similarity),
                        "distance": float(distances[0][i])
                    })

                    if len(results) == k:
                        break

            logger.info(f"Found {len(results)} similar chunks for query")
            return results

        except Exception as e:
            logger.error(f"Error searching chunks: {str(e)}")
            return []

    def get_document_chunks(self, document_id: str) -> List[dict]:
        """Get all chunks for a specific document"""
        return [
            chunk_data
            for chunk_id, chunk_data in self.metadata.items()
            if chunk_data["document_id"] == document_id
        ]
