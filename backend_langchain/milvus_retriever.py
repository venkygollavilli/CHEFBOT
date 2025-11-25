"""
Milvus Retriever for LangChain
===============================
Custom retriever that wraps Milvus vector store for use with LangChain.
"""
import sys
from pathlib import Path
from typing import List, Optional, Dict, Any
import logging
# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from langchain_core.retrievers import BaseRetriever #is an abstract base class provided by LangChain for building “retriever” components — i.e., things that take a user query (string) and return relevant Document objects.
from langchain_core.callbacks import CallbackManagerForRetrieverRun #part of the callback / instrumentation framework in LangChain. It manages events during a retriever run.
from langchain_core.documents import Document #ore class/type in LangChain representing a piece of text (content) plus associated metadata.
from data_processing.vector_store import MilvusVectorStore
from backend_langchain.config import settings

logger = logging.getLogger(__name__)

class MilvusRetriever(BaseRetriever):
    """
    Custom LangChain retriever for Milvus vector store.
    This retriever integrates Milvus with LangChain's retrieval interface,
    allowing it to be used in LangChain RAG chains.
    """
    # Store attributes as instance variables (not Pydantic fields)
    collection_name: str = None
    embedding_dim: int = None
    db_file: str = None
    top_k: int = None
    min_score: float = None
    embedding_model_name: str = None
    vector_store: Any = None
    embedding_model: Any = None
    
    def __init__(
        self,
        collection_name: str = None,
        embedding_dim: int = None,
        db_file: str = None,
        top_k: int = None,
        min_score: float = None,
        embedding_model_name: str = None,
        **kwargs
    ):
        """
        Initialize Milvus retriever.
        Args:
            collection_name: Milvus collection name
            embedding_dim: Embedding dimension
            db_file: Path to Milvus database file
            top_k: Number of results to retrieve
            min_score: Minimum similarity score threshold
            embedding_model_name: Name of embedding model for query encoding
        """
        # Use settings defaults if not provided
        collection_name = collection_name or settings.MILVUS_COLLECTION_NAME
        embedding_dim = embedding_dim or settings.EMBEDDING_DIMENSION
        db_file = db_file or settings.MILVUS_DB_PATH
        top_k = top_k or settings.DEFAULT_TOP_K
        min_score = min_score or settings.MIN_SIMILARITY_SCORE
        embedding_model_name = embedding_model_name or settings.EMBEDDING_MODEL
        
        # Initialize parent with empty kwargs to avoid field validation,
        super().__init__(**kwargs) #calls the parent class’s initializer with all keyword arguments passed to the child, ensuring proper setup of inherited attributes and supporting flexible parameter passing
        
        # Set instance attributes after super().__init__()
        self.collection_name = collection_name
        self.embedding_dim = embedding_dim
        self.db_file = db_file
        self.top_k = top_k
        self.min_score = min_score
        self.embedding_model_name = embedding_model_name
        # Initialize Milvus vector store
        logger.info("Initializing Milvus retriever...")
        self.vector_store = MilvusVectorStore(
            collection_name=self.collection_name,
            embedding_dim=self.embedding_dim,
            db_file=self.db_file
        )
        # Initialize embedding model for query encoding
        self._init_embedding_model()
        logger.info("✓ Milvus retriever initialized")
    
    def _init_embedding_model(self):
        """Initialize embedding model for encoding queries."""
        try:
            from sentence_transformers import SentenceTransformer
            
            logger.info(f"Loading embedding model: {self.embedding_model_name}")
            self.embedding_model = SentenceTransformer(
                self.embedding_model_name,
                device=settings.EMBEDDING_DEVICE
            )
            logger.info("✓ Embedding model loaded")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            raise
    
    def _extract_recipe_title_from_query(self, query: str) -> Optional[str]:
        """Extract explicit recipe title from query for exact matching."""
        import re
        patterns = [
            r'(?:for|of|in|does|servings)\s+([A-Z][A-Za-z\s-]+?)(?:\?|$|make)',
            r'(?:prep|cook|total)\s+time\s+for\s+([A-Z][A-Za-z\s-]+?)(?:\?|$)',
        ]
        for pattern in patterns:
            match = re.search(pattern, query)
            if match:
                title = match.group(1).strip()
                # Clean up
                title = re.sub(r'\s+(make|have|and Rice|Chicken)$', r' \1', title).strip()
                if len(title) > 5:
                    logger.info(f"Extracted recipe title for exact match: '{title}'")
                    return title
        return None
    
    def _get_relevant_documents(
        self,
        query: str,
        *,
        run_manager: CallbackManagerForRetrieverRun,
        filters: Optional[Dict[str, str]] = None
    ) -> List[Document]:
        """
        Retrieve relevant documents for a query.
        Args:
            query: User query string
            run_manager: LangChain callback manager
            filters: Optional filters for search
        Returns:
            List of Document objects with metadata
        """
        # 1. Notify callback that retrieval started
        run_manager.on_retriever_start(
            query=query,
            metadata={"filters": filters, "top_k": self.top_k}
        )
        logger.info(f"Retrieving documents for query: '{query[:50]}...'")
        try:
            # Try to extract recipe title for exact matching
            recipe_title = self._extract_recipe_title_from_query(query)
            # If we have an explicit recipe title, search for that specifically
            if recipe_title:
                # Search using the recipe title directly
                title_embedding = self.embedding_model.encode(
                    recipe_title,
                    convert_to_numpy=True,
                    show_progress_bar=False
                ).tolist()

                title_results = self.vector_store.search(
                    query_embedding=title_embedding,
                    top_k=self.top_k,
                    filters=filters
                )
                # Also search with full query
                query_embedding = self.embedding_model.encode(
                    query,
                    convert_to_numpy=True,
                    show_progress_bar=False
                ).tolist()
                
                query_results = self.vector_store.search(
                    query_embedding=query_embedding,
                    top_k=self.top_k,
                    filters=filters
                )
                # Combine results (title-based first, then query-based)
                seen_ids = set()
                results = []
                for r in title_results + query_results:
                    chunk_id = r.get('chunk_id')
                    if chunk_id not in seen_ids:
                        seen_ids.add(chunk_id)
                        results.append(r)
                logger.info(f"Hybrid search: {len(title_results)} title matches, {len(query_results)} query matches")
            else:
                # Standard semantic search
                query_embedding = self.embedding_model.encode(
                    query,
                    convert_to_numpy=True,
                    show_progress_bar=False
                ).tolist()
                
                results = self.vector_store.search(
                    query_embedding=query_embedding,
                    top_k=self.top_k,
                    filters=filters
                )  
            # Filter by minimum score (but be more lenient if we have explicit recipe title)
            if recipe_title and len(results) > 0:
                # For explicit recipe queries, lower the threshold further
                min_score_for_query = max(0.25, self.min_score - 0.1)
                filtered_results = [
                    r for r in results 
                    if r.get('score', 0) >= min_score_for_query
                ]
                logger.info(f"Recipe-specific query: using lowered threshold {min_score_for_query}")
            else:
                filtered_results = [
                    r for r in results 
                    if r.get('score', 0) >= self.min_score
                ]  
            logger.info(f"Found {len(filtered_results)}/{len(results)} results above threshold") 
            # Convert to LangChain Documents
            documents = []
            for result in filtered_results:
                # Get full content from recipe chunks
                content = self._get_chunk_content(result)
                
                # Create Document with metadata
                doc = Document(
                    page_content=content,
                    metadata={
                        "chunk_id": result.get("chunk_id", ""),
                        "recipe_id": result.get("recipe_id", ""),
                        "recipe_title": result.get("recipe_title", ""),
                        "chunk_type": result.get("chunk_type", ""),
                        "similarity_score": result.get("score", 0.0),
                        "prep_time": result.get("prep_time", ""),
                        "cook_time": result.get("cook_time", ""),
                        "total_time": result.get("total_time", ""),
                        "servings": result.get("servings", ""),
                    }
                )
                documents.append(doc)
             # 2. Notify callback that retrieval completed successfully
            run_manager.on_retriever_end(
                documents=documents,
                metadata={
                    "num_results": len(documents),
                    "recipe_title": recipe_title,
                    "search_type": "hybrid" if recipe_title else "semantic"
                }
        )
            return documents
            
        except Exception as e:
               # 3. Notify callback about errors
            run_manager.on_retriever_error(
                error=e,
                metadata={"query": query, "filters": filters}
            )
            logger.error(f"Error retrieving documents: {e}")
            return []
    
    def _get_chunk_content(self, result: Dict[str, Any]) -> str:
        """
        Get full content for a chunk from recipe_chunks.json.
        Args:
            result: Search result from Milvus
        Returns:
            Full chunk content string
        """
        try:
            import json
            
            chunk_id = result.get("chunk_id", "")
            # Load recipe chunks
            with open(settings.RECIPE_CHUNKS_PATH, "r", encoding="utf-8") as f:
                chunks = json.load(f)
            # Find matching chunk
            for chunk in chunks:
                if chunk.get("chunk_id") == chunk_id:
                    return chunk.get("content", "")
            
            # Fallback: construct from metadata
            return self._construct_content_from_metadata(result)
            
        except Exception as e:
            logger.warning(f"Could not load chunk content: {e}")
            return self._construct_content_from_metadata(result)
    
    def _construct_content_from_metadata(self, result: Dict[str, Any]) -> str:
        """Construct content string from result metadata."""
        parts = []
        
        recipe_title = result.get("recipe_title", "Unknown Recipe")
        parts.append(f"Recipe: {recipe_title}")
        
        prep_time = result.get("prep_time")
        cook_time = result.get("cook_time")
        servings = result.get("servings")
        
        if prep_time:
            parts.append(f"Prep time: {prep_time}")
        if cook_time:
            parts.append(f"Cook time: {cook_time}")
        if servings:
            parts.append(f"Servings: {servings}")
        
        return ". ".join(parts) + "."
    
    def invoke(
        self,
        input: str,
        config: Optional[Dict] = None,
        **kwargs
    ) -> List[Document]:
        """
        LangChain invoke method (required by BaseRetriever).
        Args:
            input: Query string
            config: Optional config (can contain 'filters' in configurable)
            **kwargs: Additional arguments (filters can be passed here too)
        Returns:
            List of Document objects
        """
        # Extract filters from config or kwargs
        filters = None
        if config:
            # Handle both dict and RunnableConfig objects
            if isinstance(config, dict):
                # Check configurable fields for filters
                configurable = config.get("configurable", {})
                filters = configurable.get("filters") or config.get("filters")
            else:
                # Handle RunnableConfig object (has configurable attribute)
                if hasattr(config, "configurable") and isinstance(config.configurable, dict):
                    filters = config.configurable.get("filters")
        
        # Fallback to kwargs
        if not filters:
            filters = kwargs.get("filters")
        
        # Extract callback manager from config if available
        run_manager = kwargs.get("run_manager")
        if not run_manager:
            from uuid import uuid4
            run_manager = CallbackManagerForRetrieverRun(
                run_id=str(uuid4()),
                handlers=[],
                inheritable_handlers=[]
            )
        return self._get_relevant_documents(
            input,
            run_manager=run_manager,
            filters=filters
        )
# ==================== SINGLETON INSTANCE ====================
_retriever_instance = None

def get_retriever() -> MilvusRetriever:
    """
    Get the singleton Milvus retriever instance.  
    Returns:
        MilvusRetriever: Singleton instance
    """
    global _retriever_instance
    if _retriever_instance is None:
        _retriever_instance = MilvusRetriever()
    return _retriever_instance

if __name__ == "__main__":
    """Test retriever"""
    print("TESTING MILVUS RETRIEVER")
    try:
        retriever = MilvusRetriever()
        # Test query
        query = "quick chicken dinner under 30 minutes"
        print(f"\nQuery: {query}")   
        docs = retriever.get_relevant_documents(query)
        print(f"\nFound {len(docs)} documents:")
        
        for i, doc in enumerate(docs[:3], 1):
            print(f"\n{i}. {doc.metadata.get('recipe_title', 'Unknown')}")
            print(f"   Score: {doc.metadata.get('similarity_score', 0):.4f}")
            print(f"   Type: {doc.metadata.get('chunk_type', 'unknown')}")
            print(f"   Content: {doc.page_content[:100]}...")
    
        print(" Retriever test passed!")
        
    except Exception as e:
        print(f"\n Test failed: {e}")
        import traceback
        traceback.print_exc()

