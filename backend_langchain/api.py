"""
FastAPI REST API for LangChain-based ChefBot
=============================================

REST API endpoints using LangChain RAG pipeline with Groq LLM.
"""

from fastapi import FastAPI, HTTPException, status  #This creates the backend REST API server,This is the engine that runs our web backend
from fastapi.middleware.cors import CORSMiddleware  #Allows frontend + backend to communicate even if in different ports
from fastapi.responses import JSONResponse #This lets us return JSON manually:
from contextlib import asynccontextmanager  #it runs code when API starts and stops
import logging
from datetime import datetime,timezone

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend_langchain.config import settings
from backend_langchain.models import (
    QueryRequest,
    QueryResponse,
    SearchRequest,
    SearchResponse,
    HealthCheck,
    ErrorResponse,
    RecipeSource
)
from backend_langchain.rag_chain import get_rag_chain
from backend_langchain.memory_manager import get_memory_manager

# Setup logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format=settings.LOG_FORMAT
)
logger = logging.getLogger(__name__)

# Initialize RAG chain (lazy loading)
_rag_chain = None


def get_chain():
    """Get or initialize RAG chain"""
    global _rag_chain
    if _rag_chain is None:
        logger.info("Initializing RAG Chain...")
        _rag_chain = get_rag_chain()
    return _rag_chain

# LIFESPAN HANDLER (Modern FastAPI Pattern)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Handles startup and shutdown events.
    Replaces deprecated @app.on_event("startup") and @app.on_event("shutdown")
    """
    # STARTUP
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    
    try:
        # Initialize RAG chain
        chain = get_chain()
        logger.info("✓ RAG Chain initialized")
        
        # Perform health check
        health = chain.health_check()
        logger.info("✓ Health check complete:")
        for component, status_value in health.items():
            logger.info(f"  • {component}: {status_value}")
        
        logger.info(" ChefBot LangChain API is ready!")
        logger.info(f" Documentation: http://{settings.API_HOST}:{settings.API_PORT}/docs")
        
    except Exception as e:
        logger.error(f" Startup failed: {e}")
        raise
    
    # Run the application
    yield
    # SHUTDOWN
    logger.info("Shutting down ChefBot LangChain API...")
    
# FASTAPI APP
# Create FastAPI app with lifespan handler
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered recipe chatbot using LangChain RAG with Groq LLM",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan  # Modern FastAPI lifecycle management
)
# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# API ENDPOINTS
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint - API information"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "description": "AI-powered recipe chatbot using LangChain RAG with Groq LLM",
        "endpoints": {
            "health": "/health",
            "query": "/query",
            "search": "/search",
            "memory": "/memory/history",
            "clear_memory": "/memory/clear",
            "docs": "/docs"
        }
    }
@app.get("/health", response_model=HealthCheck, tags=["Health"])
async def health_check():
    """
    Health check endpoint.
    
    Returns the health status of all system components:
    - Vector database (Milvus)
    - LLM (Groq)
    - Embedding model
    """
    logger.info("Health check requested")
    
    try:
        chain = get_chain()
        health_status = chain.health_check()
        
        # Determine overall status
        statuses = [
            health_status.get("embedding_model", "unknown"),
            health_status.get("retriever", "unknown"),
            health_status.get("llm", "unknown")
        ]
        
        overall_status = "healthy" if all("healthy" in str(s) for s in statuses) else "degraded"
        
        return HealthCheck(
            status=overall_status,
            milvus=health_status.get("retriever", "unknown"),
            llm=health_status.get("llm", "unknown"),
            embedding_model=health_status.get("embedding_model", "unknown"),
            version=settings.APP_VERSION
        )        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return HealthCheck(
            status="unhealthy",
            milvus="unknown",
            llm="unknown",
            embedding_model="unknown",
            version=settings.APP_VERSION
        )
@app.post("/query", response_model=QueryResponse, tags=["RAG"])
async def query(request: QueryRequest):
    """
    Main RAG query endpoint using LangChain.
    Processes a user query through the complete RAG pipeline:
    1. Retrieves relevant recipes from vector database
    2. Uses backend-managed conversation memory for context
    3. Generates natural language response using Groq LLM
    
    NOTE: Conversation history is now managed by the backend using LangChain BufferMemory.
    
    Example request:
    ```json
    {
        "query": "What's a quick chicken dinner under 30 minutes?",
        "max_results": 5,
        "include_sources": true
    }
    ```
    """
    logger.info(f"Query received: '{request.query[:50]}...'")
    
    try:
        chain = get_chain()
        
        # Process query through RAG chain (memory managed by backend)
        chain_result = chain.invoke(
            query=request.query,
            chat_history=None,  # Memory managed by backend
            filters=request.filters
        )
        # Format response (pass follow-up info for post-processing)
        is_simple_followup = chain_result.get('_is_simple_followup', False)
        is_discovery = chain_result.get('_is_discovery', False)
        original_query = chain_result.get('_original_query', request.query)
        formatted = chain.format_response(chain_result, is_simple_followup, original_query, is_discovery)      
        # Convert sources to RecipeSource models
        sources = [
            RecipeSource(**source) for source in formatted["sources"]
        ]       
        # Limit sources if max_results specified
        if request.max_results and len(sources) > request.max_results:
            sources = sources[:request.max_results]
        
        response = QueryResponse(
            answer=formatted["answer"],
            sources=sources if request.include_sources else [],
            confidence=formatted["confidence"],
            query=request.query,
            num_sources=len(sources)
        )
        logger.info(f"Query processed successfully (confidence: {response.confidence:.2f})")
        return response
        
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        logger.error(f"Error processing query: {e}\n{error_trace}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing query: {str(e)}"
        )
@app.post("/search", response_model=SearchResponse, tags=["Search"])
async def search(request: SearchRequest):
    """
    Direct vector search endpoint (without LLM).
    
    Performs semantic search on recipe database and returns
    matching recipes without generating an LLM response.
    
    Example request:
    ```json
    {
        "query": "chicken pasta",
        "top_k": 10,
        "chunk_type": "metadata"
    }
    ```
    """
    logger.info(f"Search received: '{request.query[:50]}...'")
    
    try:
        chain = get_chain()
        retriever = chain.retriever
        
        # Prepare filters
        filters = {}
        if request.chunk_type:
            filters["chunk_type"] = request.chunk_type
        
        # Retrieve documents
        docs = retriever.get_relevant_documents(
            request.query,
            filters=filters if filters else None
        )
       
        # Convert to RecipeSource models
        results = []
        for doc in docs:
            metadata = doc.metadata
            # Apply min_score filter if specified
            if request.min_score and metadata.get("similarity_score", 0) < request.min_score:
                continue
            
            results.append(RecipeSource(
                chunk_id=metadata.get("chunk_id", ""),
                recipe_id=metadata.get("recipe_id", ""),
                recipe_title=metadata.get("recipe_title", ""),
                chunk_type=metadata.get("chunk_type", ""),
                similarity_score=metadata.get("similarity_score", 0.0),
                prep_time=metadata.get("prep_time"),
                cook_time=metadata.get("cook_time"),
                total_time=metadata.get("total_time"),
                servings=metadata.get("servings"),
                content_preview=doc.page_content[:150] if doc.page_content else None
            ))
        # Limit results
        if len(results) > request.top_k:
            results = results[:request.top_k]
        
        response = SearchResponse(
            results=results,
            query=request.query,
            total_results=len(results)
        )
        
        logger.info(f"Search completed: {response.total_results} results")
        return response
        
    except Exception as e:
        logger.error(f"Error during search: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error during search: {str(e)}"
        )
@app.get("/stats", tags=["Statistics"])
async def get_stats():
    """
    Get system statistics.
    
    Returns information about:
    - Total recipes in database
    - Configuration settings
    """
    try:
        chain = get_chain()
        retriever = chain.retriever
        # Get collection stats
        stats = retriever.vector_store.get_collection_stats()
        
        return {
            "database": {
                "total_vectors": stats.get("row_count", 0),
                "collection": settings.MILVUS_COLLECTION_NAME,
                "embedding_dim": settings.EMBEDDING_DIMENSION
            },
            "models": {
                "embedding_model": settings.EMBEDDING_MODEL,
                "llm_provider": "groq",
                "llm_model": settings.GROQ_MODEL
            },
            "settings": {
                "default_top_k": settings.DEFAULT_TOP_K,
                "min_similarity_score": settings.MIN_SIMILARITY_SCORE,
                "max_tokens": settings.GROQ_MAX_TOKENS
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting stats: {str(e)}"
        )

@app.delete("/memory/clear", tags=["Memory"])
async def clear_memory():
    """
    Clear conversation memory.
    
    Clears all stored conversation history from backend memory.
    Useful for starting a fresh conversation.
    """
    try:
        memory_manager = get_memory_manager()
        memory_manager.clear()
        logger.info("✓ Conversation memory cleared")
        
        return {
            "status": "success",
            "message": "Conversation memory cleared successfully"
        }
        
    except Exception as e:
        logger.error(f"Error clearing memory: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error clearing memory: {str(e)}"
        )

@app.get("/memory/history", tags=["Memory"])
async def get_memory_history():
    """
    Get conversation history from backend memory.
    
    Returns the conversation history stored in backend memory.
    """
    try:
        memory_manager = get_memory_manager()
        history = memory_manager.get_history_as_dict()
        
        return {
            "history": history,
            "total_messages": len(history)
        }
        
    except Exception as e:
        logger.error(f"Error getting memory history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting memory history: {str(e)}"
        )
# ERROR HANDLERS
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "detail": str(exc),
            "timestamp": datetime.utcnow().isoformat()
        }
    )
@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions"""
    import traceback
    error_trace = traceback.format_exc()
    logger.error(f"Unhandled exception: {exc}\n{error_trace}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "detail": str(exc),
            "timestamp": datetime.now(timezone.utc).replace(tzinfo=None).isoformat()

        }
    )
# MAIN ENTRY POINT
if __name__ == "__main__":
    import uvicorn
    
    print(f"Starting {settings.APP_NAME} API Server")
    print(f"Host: {settings.API_HOST}")
    print(f"Port: {settings.API_PORT}")
    print(f"Docs: http://localhost:{settings.API_PORT}/docs")
    
    uvicorn.run(
        "backend_langchain.api:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.API_RELOAD,
        log_level=settings.LOG_LEVEL.lower()
    )

