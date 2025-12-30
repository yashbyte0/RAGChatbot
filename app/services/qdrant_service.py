from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Optional
import logging
from ..core.config import settings

logger = logging.getLogger(__name__)


class QdrantService:
    def __init__(self):
        self.collection_name = settings.QDRANT_COLLECTION
        self.embedding_dim = settings.EMBEDDING_DIM
        self.model = SentenceTransformer(settings.EMBEDDING_MODEL)
        self._connect()
        self._ensure_collection()

    def _connect(self):
        """Connect to Qdrant"""
        try:
            self.client = QdrantClient(
                host=settings.QDRANT_HOST,
                port=settings.QDRANT_PORT
            )
            logger.info("Connected to Qdrant successfully")
        except Exception as e:
            logger.error(f"Failed to connect to Qdrant: {str(e)}")
            raise

    def _ensure_collection(self):
        """Create collection if it doesn't exist"""
        try:
            collections = self.client.get_collections().collections
            collection_exists = any(
                collection.name == self.collection_name
                for collection in collections
            )

            if collection_exists:
                logger.info(f"Collection {self.collection_name} loaded")
            else:
                self._create_collection()
        except Exception as e:
            logger.error(f"Failed to ensure collection: {str(e)}")
            raise

    def _create_collection(self):
        """Create Qdrant collection with schema"""
        try:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.embedding_dim,
                    distance=Distance.COSINE
                )
            )
            logger.info(f"Collection {self.collection_name} created successfully")
        except Exception as e:
            logger.error(f"Failed to create collection: {str(e)}")
            raise

    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for text chunks"""
        try:
            embeddings = self.model.encode(texts, show_progress_bar=False)
            return embeddings.tolist()
        except Exception as e:
            logger.error(f"Failed to generate embeddings: {str(e)}")
            raise

    async def insert_documents(
        self,
        chatbot_id: int,
        document_id: int,
        chunks: List[str]
    ) -> int:
        """Insert document chunks with embeddings into Qdrant"""
        try:
            # Generate embeddings
            embeddings = self.generate_embeddings(chunks)

            # Prepare points for Qdrant
            points = []
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                point = PointStruct(
                    id=f"{chatbot_id}_{document_id}_{i}",  # Unique ID
                    vector=embedding,
                    payload={
                        "chatbot_id": chatbot_id,
                        "document_id": document_id,
                        "chunk_text": chunk[:2000]  # Truncate if needed
                    }
                )
                points.append(point)

            # Insert points in batches (Qdrant has batch size limits)
            batch_size = 100
            for i in range(0, len(points), batch_size):
                batch = points[i:i + batch_size]
                self.client.upsert(
                    collection_name=self.collection_name,
                    points=batch
                )

            logger.info(f"Inserted {len(chunks)} chunks for document {document_id}")
            return len(chunks)

        except Exception as e:
            logger.error(f"Failed to insert documents: {str(e)}")
            raise

    async def search_similar(
        self,
        chatbot_id: int,
        query: str,
        top_k: int = 5
    ) -> List[Dict]:
        """Search for similar chunks using vector similarity"""
        try:
            # Generate query embedding
            query_embedding = self.generate_embeddings([query])[0]

            # Create filter for chatbot_id
            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="chatbot_id",
                        match=MatchValue(value=chatbot_id)
                    )
                ]
            )

            # Perform search
            search_result = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                query_filter=query_filter,
                limit=top_k,
                with_payload=True
            )

            # Format results
            chunks = []
            for hit in search_result:
                chunks.append({
                    "text": hit.payload["chunk_text"],
                    "score": hit.score,
                    "document_id": hit.payload["document_id"]
                })

            return chunks

        except Exception as e:
            logger.error(f"Failed to search similar chunks: {str(e)}")
            raise

    async def delete_documents(self, chatbot_id: int, document_id: Optional[int] = None):
        """Delete document chunks from Qdrant"""
        try:
            # Create filter for deletion
            if document_id:
                filter_condition = Filter(
                    must=[
                        FieldCondition(
                            key="chatbot_id",
                            match=MatchValue(value=chatbot_id)
                        ),
                        FieldCondition(
                            key="document_id",
                            match=MatchValue(value=document_id)
                        )
                    ]
                )
            else:
                filter_condition = Filter(
                    must=[
                        FieldCondition(
                            key="chatbot_id",
                            match=MatchValue(value=chatbot_id)
                        )
                    ]
                )

            # Delete points
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=filter_condition
            )
            logger.info(f"Deleted documents for chatbot {chatbot_id}, document {document_id}")

        except Exception as e:
            logger.error(f"Failed to delete documents: {str(e)}")
            raise


# Singleton instance
qdrant_service = QdrantService()