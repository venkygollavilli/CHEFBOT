"""
Data Models for LangChain Backend
==================================

Pydantic models for request/response validation.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field #Used for data validation and settings management.

#Represents one chunk/recipe found by Milvus search.
class RecipeSource(BaseModel):
    """Recipe source information from vector search."""
    chunk_id: str = Field(..., description="Unique chunk identifier")
    recipe_id: str = Field(..., description="Recipe identifier")
    recipe_title: str = Field(..., description="Recipe title")
    chunk_type: str = Field(..., description="Type of chunk (metadata or instructions)")
    similarity_score: float = Field(..., description="Similarity score from vector search")
    prep_time: Optional[str] = Field(None, description="Preparation time")
    cook_time: Optional[str] = Field(None, description="Cooking time")
    total_time: Optional[str] = Field(None, description="Total time")
    servings: Optional[str] = Field(None, description="Number of servings")
    content_preview: Optional[str] = Field(None, description="Preview of chunk content")
#Represents one chat entry in conversation history.
class ChatMessage(BaseModel):
    """Chat message in conversation history."""
    role: str = Field(..., description="Message role (user or assistant)")
    content: str = Field(..., description="Message content")
    sources: Optional[List[Dict[str, Any]]] = Field(None, description="Optional sources for assistant messages")
#This is the request sent from frontend → backend.
class QueryRequest(BaseModel):
    """Request model for RAG query endpoint."""
    query: str = Field(..., description="User query/question")
    max_results: Optional[int] = Field(5, description="Maximum number of results to return")
    include_sources: bool = Field(True, description="Whether to include source recipes in response")
    chat_history: Optional[List[Dict[str, Any]]] = Field(None, description="Conversation history as list of dicts with 'role' and 'content'")
    filters: Optional[Dict[str, Any]] = Field(None, description="Optional filters for search")
#This is what backend returns to frontend.
class QueryResponse(BaseModel):
    """Response model for RAG query endpoint."""
    answer: str = Field(..., description="Generated answer from LLM")
    sources: List[RecipeSource] = Field(default_factory=list, description="Source recipes used for answer")
    confidence: float = Field(..., description="Confidence score (0.0 to 1.0)")
    query: str = Field(..., description="Original query")
    num_sources: int = Field(..., description="Number of sources used")
#This is for DIRECT vector search(not involving LLM)
class SearchRequest(BaseModel):
    """Request model for direct vector search endpoint."""
    query: str = Field(..., description="Search query")
    top_k: int = Field(10, description="Number of top results to return")
    chunk_type: Optional[str] = Field(None, description="Filter by chunk type (metadata or instructions)")
    min_score: Optional[float] = Field(None, description="Minimum similarity score threshold")
#Response from search endpoint not involving LLM.
class SearchResponse(BaseModel):
    """Response model for direct vector search endpoint."""
    results: List[RecipeSource] = Field(..., description="Search results")
    query: str = Field(..., description="Original search query")
    total_results: int = Field(..., description="Total number of results found")

class HealthCheck(BaseModel):
    """Health check response model."""
    status: str = Field(..., description="Overall system status (healthy, degraded, unhealthy)")
    milvus: str = Field(..., description="Milvus vector database status")
    llm: str = Field(..., description="LLM service status")
    embedding_model: str = Field(..., description="Embedding model status")
    version: str = Field(..., description="API version")

class ErrorResponse(BaseModel):
    """Error response model."""
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Detailed error information")
    timestamp: Optional[str] = Field(None, description="Error timestamp")

# Export all models
__all__ = [
    "QueryRequest",
    "QueryResponse",
    "SearchRequest",
    "SearchResponse",
    "RecipeSource",
    "HealthCheck",
    "ErrorResponse",
    "ChatMessage"
]
