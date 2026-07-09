from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

class IVectorStore(ABC):
    @abstractmethod
    def insert_chunks(self, collection_name: str, chunks: List[Dict[str, Any]], embeddings: List[List[float]]) -> None:
        pass

    @abstractmethod
    def search(self, collection_name: str, query_embedding: List[float], user_id: str, workspace_id: str, top_k: int, active_document_ids: List[str] = None) -> List[Dict[str, Any]]:
        pass
        
    @abstractmethod
    def delete_by_document(self, collection_name: str, document_id: str, user_id: str) -> None:
        pass
        
    @abstractmethod
    def get_by_metadata(self, collection_name: str, where_filter: Dict[str, Any]) -> List[Dict[str, Any]]:
        pass
        
    @abstractmethod
    def check_duplicate(self, collection_name: str, embedding: List[float], user_id: str, threshold: float) -> Optional[Dict[str, Any]]:
        pass
        
    @abstractmethod
    def get_document_context(self, collection_name: str, document_ids: List[str], user_id: str, workspace_id: str, chunk_limit: int, strategy: str = "uniform") -> List[Dict[str, Any]]:
        pass
