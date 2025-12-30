from pymilvus import connections, Collection, FieldSchema, CollectionSchema, DataType, utility
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Optional
import logging
from ..core.config import settings

logger = logging.getLogger(__name__)


class MilvusService:
    def __init__(self):
        self.collection_name = settings.MILVUS_COLLECTION
        self.embedding_dim = settings.EMBEDDING_DIM
        self.model = SentenceTransformer(settings.EMBEDDING_MODEL)
        self._connect()
        self._ensure_collection()

    def _connect(self):
        """Connect to Milvus"""
        try:
            connections.connect(
                alias="default",
                host=settings.MILVUS_HOST,
                port=settings.MILVUS_PORT
            )
            logger.info("Connected to Milvus successfully")
        except Exception as e:
            logger.error(f"Failed to connect to Milvus: {str(e)}")
            raise

    def _ensure_collection(self):
        """Create collection if it doesn't exist"""
        try:
            if utility.has_collection(self.collection_name):
                self.collection = Collection(self.collection_name)
                logger.info(f"Collection {self.collection_name} loaded")
            else:
                self._create_collection()
        except Exception as e:
            logger.error(f"Failed to ensure collection: {str(e)}")
            raise

    def _create_collection(self):
        """Create Milvus collection with schema"""
        try:
            fields = [
                FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
                FieldSchema(name="chatbot_id", dtype=DataType.INT64),
                FieldSchema(name="document_id", dtype=DataType.INT64),
                FieldSchema(name="chunk_text", dtype=DataType.VARCHAR, max_length=2000),
                FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=self.embedding_dim)
            ]

            schema = CollectionSchema(fields, description="RAG Chatbot document embeddings")
            self.collection = Collection(self.collection_name, schema)

            # Create index for vector search
            index_params = {
                "metric_type": "L2",
                "index_type": "IVF_FLAT",
                "params": {"nlist": 128}
            }
            self.collection.create_index("embedding", index_params)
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
        """Insert document chunks with embeddings into Milvus"""
        try:
            # Generate embeddings
            embeddings = self.generate_embeddings(chunks)

            # Prepare data
            chatbot_ids = [chatbot_id] * len(chunks)
            document_ids = [document_id] * len(chunks)

            # Truncate chunks if needed
            truncated_chunks = [chunk[:2000] for chunk in chunks]

            # Insert data
            data = [
                chatbot_ids,
                document_ids,
                truncated_chunks,
                embeddings
            ]

            self.collection.insert(data)
            self.collection.flush()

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

            # Load collection
            self.collection.load()

            # Search parameters
            search_params = {
                "metric_type": "L2",
                "params": {"nprobe": 10}
            }

            # Perform search with filter
            results = self.collection.search(
                data=[query_embedding],
                anns_field="embedding",
                param=search_params,
                limit=top_k * 2,  # Get more for reranking
                expr=f"chatbot_id == {chatbot_id}",
                output_fields=["chatbot_id", "document_id", "chunk_text"]
            )

            # Format results
            chunks = []
            for hits in results:
                for hit in hits:
                    chunks.append({
                        "text": hit.entity.get("chunk_text"),
                        "score": hit.distance,
                        "document_id": hit.entity.get("document_id")
                    })

            # Simple reranking: take top_k with best scores
            chunks = sorted(chunks, key=lambda x: x["score"])[:top_k]

            return chunks

        except Exception as e:
            logger.error(f"Failed to search similar chunks: {str(e)}")
            raise

    async def delete_documents(self, chatbot_id: int, document_id: Optional[int] = None):
        """Delete document chunks from Milvus"""
        try:
            if document_id:
                expr = f"chatbot_id == {chatbot_id} and document_id == {document_id}"
            else:
                expr = f"chatbot_id == {chatbot_id}"

            self.collection.delete(expr)
            self.collection.flush()
            logger.info(f"Deleted documents for chatbot {chatbot_id}, document {document_id}")

        except Exception as e:
            logger.error(f"Failed to delete documents: {str(e)}")
            raise


# Singleton instance
milvus_service = MilvusService()
