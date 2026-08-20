"""
Configuration settings for the LangGraph NL-SQL Chatbot.
"""
import os
import logging
from typing import Dict, Any
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# Load environment variables from .env file
load_dotenv()

def safe_int(value: str, default: int) -> int:
    """Safely convert string to int with fallback."""
    try:
        return int(value)
    except (ValueError, TypeError):
        logger.warning(f"Invalid integer value '{value}', using default {default}")
        return default

def safe_float(value: str, default: float) -> float:
    """Safely convert string to float with fallback."""
    try:
        return float(value)
    except (ValueError, TypeError):
        logger.warning(f"Invalid float value '{value}', using default {default}")
        return default

class DatabaseConfig:
    """PostgreSQL database configuration settings."""
    HOST: str = os.getenv("DB_HOST", "localhost")
    PORT: int = safe_int(os.getenv("DB_PORT", "5432"), 5432)
    USER: str = os.getenv("DB_USER", "postgres")
    PASSWORD: str = os.getenv("DB_PASSWORD", "")
    DATABASE: str = os.getenv("DB_NAME", "rosendin_electric")

    @classmethod
    def validate_config(cls) -> bool:
        """Validate that all required database configuration is provided."""
        required_fields = [cls.HOST, cls.USER, cls.PASSWORD, cls.DATABASE]
        return all(field.strip() for field in required_fields)

    @classmethod
    def get_connection_config(cls) -> Dict[str, Any]:
        """Get PostgreSQL connection configuration."""
        if not cls.validate_config():
            raise ValueError(
                "Database configuration is incomplete. "
                "Please set DB_HOST, DB_USER, DB_PASSWORD, and DB_NAME environment variables."
            )

        return {
            "host": cls.HOST,
            "port": cls.PORT,
            "user": cls.USER,
            "password": cls.PASSWORD,
            "database": cls.DATABASE,
        }

class LLMConfig:
    """LLM configuration settings.

    Models are tried in order:
      1. PRIMARY_MODEL (env: PRIMARY_MODEL or OPENAI_MODEL)
      2. FALLBACK_MODEL (env: FALLBACK_MODEL)
      3. Rule-based script fallback (no env — always last resort).
    """
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    PRIMARY_MODEL: str = os.getenv("PRIMARY_MODEL", os.getenv("OPENAI_MODEL", "gpt-5.5"))
    FALLBACK_MODEL: str = os.getenv("FALLBACK_MODEL", "gpt-4.1")
    # Back-compat alias.
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", os.getenv("PRIMARY_MODEL", "gpt-5.5"))
    TEMPERATURE_SQL: float = safe_float(os.getenv("LLM_TEMP_SQL", "0.0"), 0.0)
    TEMPERATURE_NL: float = safe_float(os.getenv("LLM_TEMP_NL", "0.3"), 0.3)
    REQUEST_TIMEOUT: int = safe_int(os.getenv("LLM_TIMEOUT", "30"), 30)
    MAX_TOKENS_SQL: int = safe_int(os.getenv("LLM_MAX_TOKENS_SQL", "800"), 800)

    @classmethod
    def validate_config(cls) -> bool:
        """Validate that OpenAI API key is provided."""
        return bool(cls.OPENAI_API_KEY.strip())

class MemoryConfig:
    """Memory configuration settings."""
    MAX_SHORT_TERM_MEMORY: int = safe_int(os.getenv("MAX_SHORT_TERM_MEMORY", "10"), 10)
    MAX_LONG_TERM_RETRIEVAL: int = safe_int(os.getenv("MAX_LONG_TERM_RETRIEVAL", "5"), 5)
    
    # Vector DB configuration (optional)
    WEAVIATE_URL: str = os.getenv("WEAVIATE_URL", "")
    WEAVIATE_API_KEY: str = os.getenv("WEAVIATE_API_KEY", "")
    PINECONE_API_KEY: str = os.getenv("PINECONE_API_KEY", "")
    PINECONE_ENVIRONMENT: str = os.getenv("PINECONE_ENVIRONMENT", "")


class QdrantConfig:
    """Qdrant vector database for document RAG."""
    URL: str = os.getenv("QDRANT_URL", "http://localhost:6333")
    API_KEY: str = os.getenv("QDRANT_API_KEY", "")
    # File-based Qdrant (no Docker). Set this OR QDRANT_URL.
    LOCAL_PATH: str = os.getenv("QDRANT_LOCAL_PATH", "./data/qdrant_storage")
    COLLECTION_NAME: str = os.getenv("QDRANT_COLLECTION", "tg_chatbot_docs")
    EMBEDDING_MODEL: str = os.getenv("QDRANT_EMBEDDING_MODEL", "text-embedding-3-small")
    TOP_K: int = safe_int(os.getenv("QDRANT_TOP_K", "5"), 5)
    # Retrieve more candidates from Qdrant, then rerank down to TOP_K
    RERANK_FETCH_K: int = safe_int(os.getenv("RAG_RERANK_FETCH_K", "20"), 20)
    RERANK_ENABLED: bool = (os.getenv("RAG_RERANK_ENABLED", "true") or "true").lower() == "true"
    RERANK_MAX_LENGTH: int = safe_int(os.getenv("RAG_RERANK_MAX_LENGTH", "512"), 512)
    RERANK_THREADS: int = safe_int(os.getenv("RAG_RERANK_THREADS", "0"), 0)  # 0 = all CPU cores
    CHUNK_SIZE: int = safe_int(os.getenv("RAG_CHUNK_SIZE", "1000"), 1000)
    CHUNK_OVERLAP: int = safe_int(os.getenv("RAG_CHUNK_OVERLAP", "150"), 150)

    @classmethod
    def validate_config(cls) -> bool:
        return bool(cls.LOCAL_PATH.strip() or cls.URL.strip())

class AppConfig:
    """Application configuration settings."""
    DEBUG: bool = (os.getenv("DEBUG", "true") or "true").lower() == "true"
    MAX_RETRIES: int = safe_int(os.getenv("MAX_RETRIES", "2"), 2)
    REQUEST_TIMEOUT: int = safe_int(os.getenv("REQUEST_TIMEOUT", "30"), 30)
    # LangGraph end-to-end ceiling (must be >= frontend API_TIMEOUT).
    WORKFLOW_TIMEOUT: int = safe_int(os.getenv("WORKFLOW_TIMEOUT", "120"), 120)


class RedisAgentMemoryConfig:
    """Redis Cloud Agent Memory Service configuration."""
    REDIS_AGENT_MEMORY_HOST: str = os.getenv("REDIS_AGENT_MEMORY_HOST", "")
    REDIS_AGENT_MEMORY_API_KEY: str = os.getenv("REDIS_AGENT_MEMORY_API_KEY", "")
    REDIS_AGENT_MEMORY_STORE_ID: str = os.getenv("REDIS_AGENT_MEMORY_STORE_ID", "")
    REDIS_AGENT_MEMORY_TTL_HOURS: int = safe_int(os.getenv("REDIS_AGENT_MEMORY_TTL_HOURS", "24"), 24)


class Config:
    """Unified configuration accessor."""

    REDIS_AGENT_MEMORY_HOST: str = RedisAgentMemoryConfig.REDIS_AGENT_MEMORY_HOST
    REDIS_AGENT_MEMORY_API_KEY: str = RedisAgentMemoryConfig.REDIS_AGENT_MEMORY_API_KEY
    REDIS_AGENT_MEMORY_STORE_ID: str = RedisAgentMemoryConfig.REDIS_AGENT_MEMORY_STORE_ID
    REDIS_AGENT_MEMORY_TTL_HOURS: int = RedisAgentMemoryConfig.REDIS_AGENT_MEMORY_TTL_HOURS


def get_config() -> Config:
    """Return unified configuration for Redis memory and other services."""
    return Config()


# Global configuration instances
db_config = DatabaseConfig()
llm_config = LLMConfig()
memory_config = MemoryConfig()
app_config = AppConfig()
redis_memory_config = RedisAgentMemoryConfig()
qdrant_config = QdrantConfig()

def validate_all_configs() -> bool:
    """Validate all configuration settings."""
    try:
        # Validate database config
        if not db_config.validate_config():
            logger.error("Database configuration is incomplete.")
            return False
        
        # Validate LLM config (optional for development)
        if not llm_config.validate_config():
            logger.warning("OpenAI API key not provided. LLM features will be disabled.")
        
        return True
    except Exception as e:
        logger.error(f"Configuration validation failed: {e}")
        return False

# Validate configurations on import (only if not in test environment)
if not (os.getenv("TESTING", "") or "").lower() == "true":
    if not validate_all_configs():
        logger.error("Please check your environment variables and .env file.")
