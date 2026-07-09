import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Workspace Assistant"
    API_V1_STR: str = "/api/v1"
    
    # Security
    JWT_SECRET: str = os.getenv("JWT_SECRET", "supersecretkey_change_in_production")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7 # 7 days
    
    # Database
    MONGO_URI: str = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    MONGO_DB_NAME: str = "ai_workspace"
    
    # Third-party APIs
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    TAVILY_API_KEY: str = os.getenv("TAVILY_API_KEY", "")
    HF_TOKEN: str = os.getenv("HF_TOKEN", "")

    class Config:
        env_file = ".env"
        extra = "ignore"

    # RAG Settings
    VECTOR_DB: str = os.getenv("VECTOR_DB", "chroma")
    CHROMA_DB_DIR: str = os.getenv("CHROMA_DB_DIR", "./chroma_db")
    DOCUMENT_COLLECTION: str = "document_chunks"
    MEMORY_COLLECTION: str = "semantic_memory"

    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
    CROSS_ENCODER_MODEL: str = os.getenv("CROSS_ENCODER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")
    
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", 800))
    CHUNK_OVERLAP_PERCENT: float = float(os.getenv("CHUNK_OVERLAP_PERCENT", 0.15))
    
    TOP_K_RETRIEVAL: int = int(os.getenv("TOP_K_RETRIEVAL", 20))
    TOP_K_FINAL: int = int(os.getenv("TOP_K_FINAL", 4))
    SIMILARITY_THRESHOLD: float = float(os.getenv("SIMILARITY_THRESHOLD", 0.95))
    RERANK_THRESHOLD: float = float(os.getenv("RERANK_THRESHOLD", 0.0))
    DOCUMENT_SUMMARIZATION_MAX_CHUNKS: int = int(os.getenv("DOCUMENT_SUMMARIZATION_MAX_CHUNKS", 15))
    
    # Token & Character Limits
    RESUME_CONTEXT_MAX_CHARS: int = int(os.getenv("RESUME_CONTEXT_MAX_CHARS", 12000))
    SECTION_MAX_CHUNKS: int = int(os.getenv("SECTION_MAX_CHUNKS", 5))
    SECTION_MAX_CHARS: int = int(os.getenv("SECTION_MAX_CHARS", 6000))
    RAG_MAX_CONTEXT_CHARS: int = int(os.getenv("RAG_MAX_CONTEXT_CHARS", 8000))
    
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    GROQ_MODEL_FAST: str = os.getenv("GROQ_MODEL_FAST", "llama-3.1-8b-instant")
    
    BM25_K1: float = float(os.getenv("BM25_K1", 1.5))
    BM25_B: float = float(os.getenv("BM25_B", 0.75))
    RRF_K: int = int(os.getenv("RRF_K", 60))
    
    MAX_CONTEXT_SIZE: int = int(os.getenv("MAX_CONTEXT_SIZE", 4000))
    STREAMING_ENABLED: bool = os.getenv("STREAMING_ENABLED", "True").lower() == "true"

settings = Settings()
