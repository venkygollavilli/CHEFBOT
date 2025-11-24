"""
Configuration for LangChain-based ChefBot Backend
==================================================

Centralized configuration for LangChain RAG pipeline with Groq LLM.
"""

import os
from typing import Optional, List
from pydantic_settings import BaseSettings #Used for storing configuration values
from pathlib import Path


class LangChainSettings(BaseSettings):
    """
    Application settings for LangChain backend.
    """
    
    # ==================== APPLICATION SETTINGS ====================
    
    APP_NAME: str = "ChefBot (LangChain)"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # ==================== API SETTINGS ====================
    
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8001  # Different port to avoid conflicts
    API_RELOAD: bool = True
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8501",
        "http://localhost:8000",
        "http://localhost:8001",
    ]
    
    # ==================== VECTOR DATABASE (MILVUS) ====================
    
    MILVUS_DB_PATH: Optional[str] = None  # Will be set to data_processing/milvus_recipes.db
    MILVUS_COLLECTION_NAME: str = "recipe_chunks"
    EMBEDDING_DIMENSION: int = 384  # all-MiniLM-L6-v2
    SIMILARITY_METRIC: str = "COSINE"
    
    # ==================== EMBEDDING MODEL ====================
    
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    EMBEDDING_DEVICE: str = "cpu"
    
    # ==================== GROQ LLM SETTINGS ====================
    
    GROQ_API_KEY: Optional[str] = None  # Set via GROQ_API_KEY env var
    GROQ_MODEL: str = "llama-3.1-8b-instant"  # Fast and reliable (updated from deprecated 70b-versatile)
    GROQ_TEMPERATURE: float = 0.5  # Balanced temperature
    GROQ_MAX_TOKENS: int = 2000  # Default for full recipes (overridden for follow-ups)
    
    # ==================== LANGCHAIN SETTINGS ====================
    
    # Retrieval settings
    DEFAULT_TOP_K: int = 10  # Increased from 8 to improve retrieval further
    MIN_SIMILARITY_SCORE: float = 0.35  # Lowered from 0.4 to catch more edge cases
    
    # RAG chain settings
    MAX_CONTEXT_LENGTH: int = 3000  # Max characters for context
    ENABLE_CONVERSATION_MEMORY: bool = True
    MEMORY_WINDOW: int = 10  # Number of previous messages to keep (increased from 5)
    ENABLE_RECIPE_CONTEXT_CACHE: bool = True  # Cache full recipe in memory for follow-ups
    MAX_CACHED_RECIPES: int = 3  # Maximum number of recipes to cache (increased from 1)
    
    # ==================== PROMPTS ====================
    
    SYSTEM_PROMPT: str = """You are ChefBot, a helpful culinary assistant. Answer cooking questions using ONLY the recipe context provided.

CRITICAL RULES:
1. For ingredient questions: List ONLY ingredients, NO cooking steps
2. For timing questions: Give ONLY the time value, NO full recipe
3. For simple questions: Answer in 1-2 sentences MAX, NO full recipe
4. For technique questions: Explain in 2-3 sentences, NO full recipe
5. For "how to make" questions: Provide complete recipe with all details
6. NEVER make up recipes or adaptations not in the context
7. If info not in context, say "I don't have that information in my recipe database"

Be concise, precise, and helpful."""

    # ==================== LOGGING ====================
    
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # ==================== PATHS ====================
    
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    DATA_PROCESSING_DIR: Path = BASE_DIR / "data_processing"
    RECIPE_CHUNKS_PATH: Path = DATA_PROCESSING_DIR / "recipe_chunks.json"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"  # Ignore extra fields from .env (like OLLAMA settings)


# Global settings instance
settings = LangChainSettings()

# Set default MILVUS_DB_PATH if not provided
if settings.MILVUS_DB_PATH is None:
    settings.MILVUS_DB_PATH = str(settings.DATA_PROCESSING_DIR / "milvus_recipes.db")


def validate_settings():
    """Validate critical settings."""
    errors = []
    
    if not settings.GROQ_API_KEY:
        errors.append("GROQ_API_KEY is required. Get it from https://console.groq.com/")
    
    if not Path(settings.MILVUS_DB_PATH).exists():
        errors.append(f"Milvus DB not found: {settings.MILVUS_DB_PATH}. Run data processing pipeline.")
    
    if not settings.RECIPE_CHUNKS_PATH.exists():
        errors.append(f"Recipe chunks not found: {settings.RECIPE_CHUNKS_PATH}. Run chunker script.")
    
    if errors:
        raise ValueError("Config validation failed:\n" + "\n".join(f"  - {e}" for e in errors))
    
    return True




if __name__ == "__main__":
    try:
        validate_settings()
        print(f"✓ Config valid - {settings.APP_NAME} v{settings.APP_VERSION}")
    except ValueError as e:
        print(f"✗ Config error:\n{e}")

