import time
from typing import List, Tuple
from datetime import datetime
from app.core.logger import logger
from app.agents.indexing_agent import IndexingAgent


class QAAgent:
    """
    Responsible for answering questions based on indexed documents.
    Retrieves relevant chunks and generates answers using contextual information.
    """

    def __init__(self, indexing_agent: IndexingAgent):
        self.indexing_agent = indexing_agent
        logger.info("QAAgent initialized")

    def answer_question(self, question: str, document_id: str = None, top_k: int = 3) -> dict:
        """
        Answer a question based on indexed documents.
        
        Args:
            question: The question to answer
            document_id: Optional document ID to limit search scope
            top_k: Number of relevant chunks to retrieve
            
        Returns:
            Dictionary with answer and metadata
        """
        start_time = time.time()
        logger.info(f"Processing question: {question}")

        try:
            # Retrieve relevant chunks
            relevant_chunks = self.indexing_agent.search_similar_chunks(question, k=top_k)
            
            if not relevant_chunks:
                logger.warning("No relevant chunks found")
                return {
                    "success": False,
                    "question": question,
                    "answer": "I could not find relevant information in the indexed documents.",
                    "sources": [],
                    "confidence_score": 0.0,
                    "processing_time": time.time() - start_time
                }

            # Filter by document_id if specified
            if document_id:
                relevant_chunks = [
                    chunk for chunk in relevant_chunks
                    if chunk["document_id"] == document_id
                ]

            if not relevant_chunks:
                logger.warning(f"No chunks found for document {document_id}")
                return {
                    "success": False,
                    "question": question,
                    "answer": f"No relevant information found in document {document_id}.",
                    "sources": [],
                    "confidence_score": 0.0,
                    "processing_time": time.time() - start_time
                }

            # Generate answer from context
            answer = self._generate_answer(question, relevant_chunks)
            
            # Calculate confidence based on similarity scores
            confidence_score = sum(
                chunk["similarity_score"] for chunk in relevant_chunks
            ) / len(relevant_chunks)

            sources = [
                {
                    "chunk_id": chunk["chunk_id"],
                    "document_id": chunk["document_id"],
                    "text_snippet": chunk["text"][:200] + "...",  # First 200 chars
                    "similarity_score": chunk["similarity_score"]
                }
                for chunk in relevant_chunks
            ]

            processing_time = time.time() - start_time
            logger.info(f"Answer generated in {processing_time:.2f}s with confidence {confidence_score:.2f}")

            return {
                "success": True,
                "question": question,
                "answer": answer,
                "sources": sources,
                "confidence_score": min(confidence_score, 1.0),  # Cap at 1.0
                "processing_time": processing_time
            }

        except Exception as e:
            logger.error(f"Error processing question: {str(e)}")
            return {
                "success": False,
                "question": question,
                "answer": f"Error processing question: {str(e)}",
                "sources": [],
                "confidence_score": 0.0,
                "processing_time": time.time() - start_time
            }

    def _generate_answer(self, question: str, chunks: List[dict]) -> str:
        """
        Generate an answer by synthesizing relevant chunks.
        This is a simple approach; in production, you'd use an LLM.
        
        Args:
            question: The question
            chunks: List of relevant chunks
            
        Returns:
            Generated answer string
        """
        if not chunks:
            return "No relevant information found."

        # Extract texts from chunks, prioritized by similarity
        sorted_chunks = sorted(chunks, key=lambda x: x["similarity_score"], reverse=True)
        
        # Simple synthesis: combine top chunks
        answer_parts = []
        for chunk in sorted_chunks[:3]:  # Use top 3
            text = chunk["text"][:300]  # Limit to 300 chars per chunk
            if text not in answer_parts:  # Avoid duplicates
                answer_parts.append(text)

        if answer_parts:
            return " ".join(answer_parts)
        else:
            return "Unable to generate answer from available context."

    def ask_multiple_questions(self, questions: List[str], document_id: str = None) -> List[dict]:
        """
        Answer multiple questions at once.
        
        Args:
            questions: List of questions
            document_id: Optional document ID
            
        Returns:
            List of answers
        """
        logger.info(f"Processing {len(questions)} questions")
        answers = [
            self.answer_question(q, document_id=document_id)
            for q in questions
        ]
        return answers

    def get_answer_with_citations(self, question: str, document_id: str = None) -> str:
        """
        Generate an answer with inline citations.
        
        Args:
            question: The question
            document_id: Optional document ID
            
        Returns:
            Formatted answer with citations
        """
        result = self.answer_question(question, document_id=document_id)
        
        if not result["success"]:
            return result["answer"]

        answer = result["answer"]
        
        # Add citations
        if result["sources"]:
            answer += "\n\nSources:\n"
            for i, source in enumerate(result["sources"], 1):
                answer += f"[{i}] {source['chunk_id']} (Relevance: {source['similarity_score']:.2%})\n"

        return answer
