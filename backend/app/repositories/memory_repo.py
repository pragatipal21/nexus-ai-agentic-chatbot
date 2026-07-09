from typing import List, Optional
from app.repositories.base import BaseRepository

class MemoryRepository(BaseRepository):
    def get_by_workspace(self, workspace_id: str) -> List[dict]:
        return self.get_all({"workspace_id": workspace_id})

    def store_memory(self, user_id: str, workspace_id: str, fact_text: str, embedding: List[float]):
        from datetime import datetime, timezone
        doc = {
            "user_id": user_id,
            "workspace_id": workspace_id,
            "fact_text": fact_text,
            "embedding": embedding,
            "timestamp": datetime.now(timezone.utc)
        }
        return self.create(doc)
