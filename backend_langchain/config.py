"""
Configuration for LangChain-based ChefBot Backend
==================================================

Centralized configuration for LangChain RAG pipeline with Groq LLM.
"""

import os
from typing import Optional, List
from pydantic_settings import BaseSettings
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
    GROQ_TEMPERATURE: float = 0.7
    GROQ_MAX_TOKENS: int = 2000  # Enough for complete recipes
    
    # ==================== LANGCHAIN SETTINGS ====================
    
    # Retrieval settings
    DEFAULT_TOP_K: int = 5
    MIN_SIMILARITY_SCORE: float = 0.5
    
    # RAG chain settings
    MAX_CONTEXT_LENGTH: int = 3000  # Max characters for context
    ENABLE_CONVERSATION_MEMORY: bool = True
    MEMORY_WINDOW: int = 5  # Number of previous messages to keep
    ENABLE_RECIPE_CONTEXT_CACHE: bool = True  # Cache full recipe in memory for follow-ups
    MAX_CACHED_RECIPES: int = 1  # Maximum number of recipes to cache (most recent)
    
    # ==================== PROMPTS ====================
    
    SYSTEM_PROMPT: str = """You are ChefBot, a helpful culinary assistant. Answer cooking questions using ONLY the recipe context provided. Be friendly, clear, and encouraging. Never make up information - if it's not in the context, say "I don't have that information in my recipe database"."""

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


def get_settings() -> LangChainSettings:
    """Get the application settings instance."""
    return settings


def validate_settings():
    """Validate critical settings."""
    errors = []
    
    if not settings.GROQ_API_KEY:
        errors.append("GROQ_API_KEY is required. Get your API key from https://console.groq.com/")
    
    milvus_path = Path(settings.MILVUS_DB_PATH)
    if not milvus_path.exists():
        errors.append(f"Milvus database not found at: {milvus_path}")
        errors.append(f"  Expected location: {settings.DATA_PROCESSING_DIR / 'milvus_recipes.db'}")
        errors.append(f"  Please run the data processing pipeline to create the database.")
    
    if not settings.RECIPE_CHUNKS_PATH.exists():
        errors.append(f"Recipe chunks file not found at: {settings.RECIPE_CHUNKS_PATH}")
        errors.append(f"  Expected location: {settings.DATA_PROCESSING_DIR / 'recipe_chunks.json'}")
        errors.append(f"  Please run the chunker script to create recipe chunks.")
    
    if errors:
        error_msg = "Configuration validation failed:\n" + "\n".join(f"  - {err}" for err in errors)
        raise ValueError(error_msg)
    
    return True


def print_settings():
    """Print current settings."""
    print("=" * 70)
    print("CHEFBOT LANGCHAIN BACKEND CONFIGURATION")
    print("=" * 70)
    print(f"\nApplication:")
    print(f"  • Name: {settings.APP_NAME}")
    print(f"  • Version: {settings.APP_VERSION}")
    print(f"  • Debug: {settings.DEBUG}")
    
    print(f"\nAPI:")
    print(f"  • Host: {settings.API_HOST}")
    print(f"  • Port: {settings.API_PORT}")
    
    print(f"\nVector Database:")
    print(f"  • Path: {settings.MILVUS_DB_PATH}")
    print(f"  • Collection: {settings.MILVUS_COLLECTION_NAME}")
    print(f"  • Dimension: {settings.EMBEDDING_DIMENSION}")
    
    print(f"\nLLM (Groq):")
    print(f"  • Model: {settings.GROQ_MODEL}")
    print(f"  • API Key: {'Set' if settings.GROQ_API_KEY else 'NOT SET (Required!)'}")
    print(f"  • Max Tokens: {settings.GROQ_MAX_TOKENS}")
    print(f"  • Temperature: {settings.GROQ_TEMPERATURE}")
    
    print(f"\nRetrieval:")
    print(f"  • Top K: {settings.DEFAULT_TOP_K}")
    print(f"  • Min Score: {settings.MIN_SIMILARITY_SCORE}")
    
    print("=" * 70)


if __name__ == "__main__":
    try:
        validate_settings()
        print_settings()
        print("\n Configuration loaded successfully!")
    except ValueError as e:
        print(f"\n Configuration Error:\n{e}")

