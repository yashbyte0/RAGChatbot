from typing import List, Dict, Optional
import openai
from .qdrant_service import qdrant_service
from ..core.config import settings
import logging

logger = logging.getLogger(__name__)


class RAGService:
    def __init__(self):
        if settings.OPENAI_API_KEY:
            openai.api_key = settings.OPENAI_API_KEY

    async def generate_response(
        self,
        chatbot_id: int,
        query: str,
        conversation_history: Optional[List[Dict]] = None
    ) -> Dict:
        """Generate response using RAG pipeline"""
        try:
            # Step 1: Retrieve relevant chunks from Milvus
            relevant_chunks = await qdrant_service.search_similar(
                chatbot_id=chatbot_id,
                query=query,
                top_k=5
            )

            if not relevant_chunks:
                return {
                    "response": "I don't have enough information to answer that question. Please upload relevant documents first.",
                    "sources": []
                }

            # Step 2: Prepare context from retrieved chunks
            context = self._prepare_context(relevant_chunks)

            # Step 3: Generate response using LLM
            response_text = await self._generate_llm_response(
                query=query,
                context=context,
                history=conversation_history
            )

            # Step 4: Format sources
            sources = [
                {
                    "text": chunk["text"][:200] + "..." if len(chunk["text"]) > 200 else chunk["text"],
                    "document_id": chunk["document_id"],
                    "relevance_score": chunk["score"]
                }
                for chunk in relevant_chunks
            ]

            return {
                "response": response_text,
                "sources": sources
            }

        except Exception as e:
            logger.error(f"RAG generation error: {str(e)}")
            raise Exception(f"Failed to generate response: {str(e)}")

    def _prepare_context(self, chunks: List[Dict]) -> str:
        """Prepare context from retrieved chunks"""
        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            context_parts.append(f"[Context {i}]: {chunk['text']}")

        return "\n\n".join(context_parts)

    async def _generate_llm_response(
        self,
        query: str,
        context: str,
        history: Optional[List[Dict]] = None
    ) -> str:
        """Generate response using OpenAI LLM"""
        try:
            # Prepare conversation history
            messages = [
                {
                    "role": "system",
                    "content": """You are a helpful AI assistant. Answer questions based on the provided context.
                    If the context doesn't contain relevant information, politely say so.
                    Be concise and accurate. Always cite the context when answering."""
                }
            ]

            # Add conversation history if available
            if history:
                for msg in history[-5:]:  # Last 5 messages
                    messages.append({"role": "user", "content": msg.get("user_message", "")})
                    messages.append({"role": "assistant", "content": msg.get("bot_response", "")})

            # Add current query with context
            user_message = f"""Context information:
{context}

Question: {query}

Please provide a helpful answer based on the context above."""

            messages.append({"role": "user", "content": user_message})

            # Call OpenAI API
            if not settings.OPENAI_API_KEY:
                # Fallback response for demo
                return f"Based on the provided information: {query}\n\n(Note: Configure OPENAI_API_KEY for AI-generated responses)"

            response = openai.ChatCompletion.create(
                model=settings.LLM_MODEL,
                messages=messages,
                temperature=0.7,
                max_tokens=500
            )

            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"LLM generation error: {str(e)}")
            # Fallback to context-based response
            return f"I found relevant information in the documents. Here's what I know:\n\n{context[:500]}..."


# Singleton instance
rag_service = RAGService()
