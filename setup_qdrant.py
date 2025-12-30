#!/usr/bin/env python3
"""
Script to manually create the Qdrant collection for the RAG chatbot
"""
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams

def create_collection():
    """Create the chatbot_documents collection"""

    # Connect to Qdrant
    print("Connecting to Qdrant...")
    try:
        client = QdrantClient(
            host="localhost",
            port=6333
        )
        print("Connected to Qdrant successfully")
    except Exception as e:
        print(f"Failed to connect to Qdrant: {str(e)}")
        return False

    collection_name = "chatbot_documents"
    embedding_dim = 768

    # Check if collection already exists
    print(f"\nChecking if collection '{collection_name}' exists...")
    try:
        collections = client.get_collections().collections
        collection_exists = any(
            collection.name == collection_name
            for collection in collections
        )

        if collection_exists:
            print(f"Collection '{collection_name}' already exists")
            return True
    except Exception as e:
        print(f"Error checking collection: {str(e)}")
        return False

    # Create collection
    print(f"Creating collection '{collection_name}'...")
    try:
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=embedding_dim,
                distance=Distance.COSINE
            )
        )
        print(f"Collection '{collection_name}' created successfully")

        # List all collections to verify
        print("\nVerifying all collections...")
        collections = client.get_collections().collections
        collection_names = [collection.name for collection in collections]
        print(f"Available collections: {collection_names}")

        if collection_name in collection_names:
            print(f"Collection '{collection_name}' successfully created and verified!")
            return True
        else:
            print(f"Collection '{collection_name}' not found after creation")
            return False

    except Exception as e:
        print(f"Failed to create collection: {str(e)}")
        return False

if __name__ == "__main__":
    print("Starting Qdrant collection setup...")
    success = create_collection()

    if success:
        print("\nCollection setup completed successfully!")
        print("You can now restart your FastAPI application.")
    else:
        print("\nCollection setup failed!")
        print("Please check the error messages above and fix any issues.")