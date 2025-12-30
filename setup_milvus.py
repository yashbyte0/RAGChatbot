#!/usr/bin/env python3
"""
Script to manually create the Milvus collection for the RAG chatbot
"""
from pymilvus import connections, Collection, FieldSchema, CollectionSchema, DataType, utility

def create_collection():
    """Create the chatbot_documents collection"""

    # Connect to Milvus
    print("Connecting to Milvus...")
    try:
        connections.connect(
            alias="default",
            host="127.0.0.1",
            port="19530"
        )
        print("Connected to Milvus successfully")
    except Exception as e:
        print(f"Failed to connect to Milvus: {str(e)}")
        return False

    collection_name = "chatbot_documents"
    embedding_dim = 768

    # Check if collection already exists
    print(f"\nChecking if collection '{collection_name}' exists...")
    try:
        if utility.has_collection(collection_name):
            print(f"Collection '{collection_name}' already exists")
            collection = Collection(collection_name)
            print(f"Collection info: {collection.description}")
            return True
    except Exception as e:
        print(f"Error checking collection: {str(e)}")
        return False

    # Create collection
    print(f"Creating collection '{collection_name}'...")
    try:
        fields = [
            FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
            FieldSchema(name="chatbot_id", dtype=DataType.INT64),
            FieldSchema(name="document_id", dtype=DataType.INT64),
            FieldSchema(name="chunk_text", dtype=DataType.VARCHAR, max_length=2000),
            FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=embedding_dim)
        ]

        schema = CollectionSchema(fields, description="RAG Chatbot document embeddings")
        collection = Collection(collection_name, schema)
        print(f"Collection '{collection_name}' created successfully")

        # Create index for vector search
        print("Creating vector index...")
        index_params = {
            "metric_type": "L2",
            "index_type": "IVF_FLAT",
            "params": {"nlist": 128}
        }
        collection.create_index("embedding", index_params)
        print("Vector index created successfully")

        # List all collections to verify
        print("\nVerifying all collections...")
        collections = utility.list_collections()
        print(f"Available collections: {collections}")

        if collection_name in collections:
            print(f"Collection '{collection_name}' successfully created and verified!")
            return True
        else:
            print(f"Collection '{collection_name}' not found after creation")
            return False

    except Exception as e:
        print(f"Failed to create collection: {str(e)}")
        return False

    finally:
        # Clean up connection
        connections.disconnect("default")
        print("Disconnected from Milvus")

if __name__ == "__main__":
    print("Starting Milvus collection setup...")
    success = create_collection()

    if success:
        print("\nCollection setup completed successfully!")
        print("You can now restart your FastAPI application.")
    else:
        print("\nCollection setup failed!")
        print("Please check the error messages above and fix any issues.")