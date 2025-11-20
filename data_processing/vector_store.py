"""
Milvus Vector Store for Recipe Embeddings
==========================================

This module provides a vector database implementation using Milvus Lite 
for storing and retrieving recipe chunk embeddings.

Features:
- Uses Milvus Lite (embedded, no separate server needed)
- HNSW index for fast similarity search
- Stores embeddings with metadata
- Supports filtering by recipe attributes
- Persistence to local file

Author: ChefBot Team
"""

import json
import os
import logging
from typing import List, Dict, Optional
from pymilvus import MilvusClient

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MilvusVectorStore:
    """
    Vector store implementation using Milvus Lite.
    
    Milvus Lite is an embedded version of Milvus that doesn't require
    a separate server - perfect for development and small-scale deployments.
    """
    
    def __init__(
        self,
        collection_name: str = "recipe_chunks",
        embedding_dim: int = 384,
        db_file: Optional[str] = None
    ):
        """
        Initialize Milvus vector store.
        
        Args:
            collection_name: Name of the collection to store vectors
            embedding_dim: Dimension of embedding vectors (384 for all-MiniLM-L6-v2)
            db_file: Path to local Milvus database file (defaults to data_processing/milvus_recipes.db)
        """
        self.collection_name = collection_name
        self.embedding_dim = embedding_dim
        
        # Default db_file to data_processing directory if not specified
        if db_file is None:
            script_dir = os.path.dirname(os.path.abspath(__file__))
            db_file = os.path.join(script_dir, "milvus_recipes.db")
        elif not os.path.isabs(db_file):
            # If relative path, make it relative to script directory
            script_dir = os.path.dirname(os.path.abspath(__file__))
            db_file = os.path.join(script_dir, db_file)
        
        self.db_file = db_file
        
        logger.info(f"Initializing Milvus vector store...")
        logger.info(f"  Collection: {collection_name}")
        logger.info(f"  Embedding dimension: {embedding_dim}")
        logger.info(f"  Database file: {db_file}")
        
        # Initialize Milvus client (Lite mode)
        self.client = MilvusClient(db_file)
        
        # Create collection if it doesn't exist
        self._create_collection_if_not_exists()
        
        logger.info(f"Milvus vector store initialized successfully!")
    
    def _create_collection_if_not_exists(self):
        """
        Create collection with schema if it doesn't exist.
        This method ensures the table (called a "collection" in Milvus) is correctly set up to receive your data.
        """
        # Check if collection exists
        collections = self.client.list_collections()
        
        if self.collection_name in collections:
            logger.info(f"Collection '{self.collection_name}' already exists")
            return
        
        logger.info(f"Creating new collection '{self.collection_name}'...")
        
        # Define schema for the collection
        # Milvus Lite uses simplified API - just specify dimension
        self.client.create_collection(
            collection_name=self.collection_name,
            dimension=self.embedding_dim,
            metric_type="COSINE",  # Cosine similarity for semantic search
            auto_id=True,  # Let Milvus auto-generate integer IDs
        )
        
        logger.info(f"Collection '{self.collection_name}' created successfully!")
    
    def insert_embeddings(
        self,
        chunk_data: List[Dict], 
        batch_size: int = 100
    ) -> int:
        """
        Insert embeddings with metadata into Milvus.
        
        Args:
            chunk_data: List of dicts with structure:
                {
                    "chunk_id": str,
                    "embedding": List[float],
                    "metadata": {
                        "recipe_id": str,
                        "recipe_title": str,
                        "chunk_type": str,
                        "prep_time": str,
                        "cook_time": str,
                        ...
                    }
                }
            batch_size: Number of vectors to insert per batch
        
        Returns:
            Number of vectors inserted
        """
        logger.info(f"Preparing to insert {len(chunk_data)} embeddings...")
        
        # Prepare data for insertion
        data = []
        for item in chunk_data:
            # Extract metadata
            metadata = item.get("metadata", {})
            
            # Prepare row (no id field - Milvus will auto-generate)
            row = {
                "vector": item["embedding"],
                "chunk_id": item["chunk_id"],  # Store as metadata, not primary key
                "recipe_id": metadata.get("recipe_id", ""),
                "recipe_title": metadata.get("recipe_title", ""),
                "chunk_type": metadata.get("chunk_type", ""),
                "prep_time": metadata.get("prep_time", ""),
                "cook_time": metadata.get("cook_time", ""),
                "total_time": metadata.get("total_time", ""),
                "servings": metadata.get("servings", ""),
                "chunk_index": metadata.get("chunk_index", 0),
            }
            data.append(row)
        
        # Insert in batches
        total_inserted = 0
        for i in range(0, len(data), batch_size):
            batch = data[i:i + batch_size]
            
            try:
                self.client.insert(
                    collection_name=self.collection_name,
                    data=batch
                )
                total_inserted += len(batch)
                logger.info(f"  Inserted batch {i//batch_size + 1}: {total_inserted}/{len(data)} vectors")
            except Exception as e:
                logger.error(f"Error inserting batch {i//batch_size + 1}: {e}")
                raise
        
        logger.info(f"Successfully inserted {total_inserted} embeddings!")
        return total_inserted
    
    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Search for similar vectors in Milvus.
        
        Args:
            query_embedding: Query vector
            top_k: Number of results to return
            filters: Optional filters (e.g., {"chunk_type": "metadata"})
        
        Returns:
            List of search results with scores and metadata
        """
        logger.info(f"Searching for top {top_k} similar chunks...")
        
        # Prepare filter expression
        filter_expr = None
        if filters:
            conditions = []
            for key, value in filters.items():
                # Skip prep_time filter - it's stored as string and can't do numeric comparison
                # Milvus doesn't support parsing "20 mins" < "<30 mins" directly
                if key == "prep_time":
                    logger.warning(f"Skipping prep_time filter (not supported for numeric comparison): {value}")
                    continue
                conditions.append(f'{key} == "{value}"')
            if conditions:  # Only create filter if we have conditions
                filter_expr = " && ".join(conditions)
                logger.info(f"  Applying filters: {filter_expr}")
            else:
                logger.info("  No valid filters to apply")
        
        # Perform search
        try:
            results = self.client.search(
                collection_name=self.collection_name,
                data=[query_embedding],
                limit=top_k,
                filter=filter_expr,
                output_fields=[
                    "chunk_id",
                    "recipe_id",
                    "recipe_title",
                    "chunk_type",
                    "prep_time",
                    "cook_time",
                    "total_time",
                    "servings",
                    "chunk_index"
                ]
            )
            
            # Format results
            formatted_results = []
            for hits in results:
                for hit in hits:
                    formatted_results.append({
                        "id": hit["id"],  # Auto-generated Milvus ID
                        "chunk_id": hit["entity"].get("chunk_id", ""),
                        "score": hit["distance"],
                        "recipe_id": hit["entity"].get("recipe_id", ""),
                        "recipe_title": hit["entity"].get("recipe_title", ""),
                        "chunk_type": hit["entity"].get("chunk_type", ""),
                        "prep_time": hit["entity"].get("prep_time", ""),
                        "cook_time": hit["entity"].get("cook_time", ""),
                        "total_time": hit["entity"].get("total_time", ""),
                        "servings": hit["entity"].get("servings", ""),
                        "chunk_index": hit["entity"].get("chunk_index", 0),
                    })
            
            logger.info(f"Found {len(formatted_results)} results")
            return formatted_results
            
        except Exception as e:
            logger.error(f"Error during search: {e}")
            raise
    
    def get_collection_stats(self) -> Dict:
        """
        Get statistics about the collection.
        
        Returns:
            Dict with collection statistics
        """
        try:
            stats = self.client.get_collection_stats(self.collection_name)
            logger.info(f"Collection stats: {stats}")
            return stats
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {}
    
    def delete_collection(self):
        """
        Delete the collection (use with caution!).
        """
        logger.warning(f"Deleting collection '{self.collection_name}'...")
        self.client.drop_collection(self.collection_name)
        logger.info(f"Collection '{self.collection_name}' deleted")
    
    def clear_collection(self):
        """
        Clear all data from the collection without deleting it.
        """
        logger.warning(f"Clearing all data from collection '{self.collection_name}'...")
        # Drop and recreate the collection
        self.delete_collection()
        self._create_collection_if_not_exists()
        logger.info(f"Collection '{self.collection_name}' cleared and recreated")


def load_embeddings_from_json(filepath: str) -> List[Dict]:
    """
    Load embeddings from JSON file.
    
    Args:
        filepath: Path to chunk_embeddings.json
    
    Returns:
        List of embedding data
    """
    logger.info(f"Loading embeddings from {filepath}...")
    
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        logger.info(f"Loaded {len(data)} embeddings")
        return data
    
    except FileNotFoundError:
        logger.error(f"File not found: {filepath}")
        raise
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON format: {e}")
        raise


def main():
    """
    Main function to create vector store and insert embeddings.
    """
    print("MILVUS VECTOR STORE - RECIPE EMBEDDINGS")
    
    # Get the directory where this script is located
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Configuration
    # Input file: chunk_embeddings.json should be in data_processing module
    # Try multiple possible locations
    possible_paths = [
        os.path.join(script_dir, "chunk_embeddings.json"),  # Preferred: in data_processing module
        os.path.join(os.path.dirname(script_dir), "data_processing", "chunk_embeddings.json"),  # Alternative
        "chunk_embeddings.json"  # Fallback: current directory
    ]
    
    embedding_file = None
    for path in possible_paths:
        if os.path.exists(path):
            embedding_file = path
            break
    
    # If still not found, use the preferred location (will show error later)
    if embedding_file is None:
        embedding_file = os.path.join(script_dir, "chunk_embeddings.json")
    
    # Output file: save database in data_processing module
    db_file = os.path.join(script_dir, "milvus_recipes.db")
    collection_name = "recipe_chunks"
    embedding_dim = 384  # Dimension for all-MiniLM-L6-v2 model
    
    try:
        # Step 1: Load embeddings
        print(f"\n Step 1: Loading embeddings...")
        chunk_embeddings = load_embeddings_from_json(embedding_file)
        print(f"    Loaded {len(chunk_embeddings)} embeddings")
        
        # Verify embedding dimension
        if chunk_embeddings:
            actual_dim = len(chunk_embeddings[0]["embedding"])
            if actual_dim != embedding_dim:
                logger.warning(f"Embedding dimension mismatch! Expected {embedding_dim}, got {actual_dim}")
                embedding_dim = actual_dim
        
        # Step 2: Initialize Milvus vector store
        print(f"\n Step 2: Initializing Milvus vector store...")
        store = MilvusVectorStore(
            collection_name=collection_name,
            embedding_dim=embedding_dim,
            db_file=db_file
        )
        print(f"    Vector store initialized")
        
        # Check if collection already has data
        stats = store.get_collection_stats()
        existing_count = stats.get('row_count', 0)
        
        if existing_count > 0:
            print(f"\n    Warning: Collection already contains {existing_count} vectors")
            print(f"    Clearing collection to avoid duplicates...")
            store.clear_collection()
            print(f"    Collection cleared")
        
        # Step 3: Insert embeddings
        print(f"\n Step 3: Inserting embeddings into Milvus...")
        num_inserted = store.insert_embeddings(chunk_embeddings)
        print(f"    Inserted {num_inserted} vectors")
        
        # Step 4: Verify insertion
        print(f"\n Step 4: Verifying insertion...")
        stats = store.get_collection_stats()
        print(f"    Collection stats: {stats}")
        
        # Step 5: Test search
        print(f"\n Step 5: Testing similarity search...")
        test_query = chunk_embeddings[0]["embedding"]
        results = store.search(test_query, top_k=3)
        
        print(f"\n    Search Results (Top 3):")
        for i, result in enumerate(results, 1):
            print(f"    {i}. Recipe: {result['recipe_title']}")
            print(f"       Chunk Type: {result['chunk_type']}")
            print(f"       Similarity Score: {result['score']:.4f}")
            print(f"       Prep Time: {result['prep_time']}")
            print()
        
        # Print summary
        print(" VECTOR STORE CREATION COMPLETE!")
        print(f"\n Summary:")
        print(f"   • Database file: {db_file}")
        print(f"   • Collection: {collection_name}")
        print(f"   • Total vectors: {num_inserted}")
        print(f"   • Embedding dimension: {embedding_dim}")
        print(f"   • Metric type: COSINE similarity")
        print(f"\n The vector store is ready for semantic search!")
        
    except FileNotFoundError:
        print(f"\n Error: Could not find {embedding_file}")
        print(f"   Please ensure chunk_embeddings.json is in the data_processing directory")
        print(f"   Run embedder.py first to generate embeddings")
    except Exception as e:
        logger.error(f"Error: {e}")
        print(f"\n Error occurred: {e}")
        raise


if __name__ == "__main__":
    main()
