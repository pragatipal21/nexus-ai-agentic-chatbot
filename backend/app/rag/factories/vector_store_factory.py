from app.core.config import settings
from app.rag.interfaces.vector_store import IVectorStore

def create_vector_store() -> IVectorStore:
    if settings.VECTOR_DB == "chroma":
        from app.rag.stores.chroma_vector_store import ChromaVectorStore
        return ChromaVectorStore()
    
    raise ValueError(
        f"Unsupported VECTOR_DB: {settings.VECTOR_DB}"
    )
