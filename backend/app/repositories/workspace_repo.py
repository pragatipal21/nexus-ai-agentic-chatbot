from typing import List, Optional
from app.repositories.base import BaseRepository

class WorkspaceRepository(BaseRepository):
    def get_by_user_id(self, user_id: str) -> List[dict]:
        return self.get_all({"user_id": user_id})

    def get_workspace_by_id_and_user(self, workspace_id: str, user_id: str) -> Optional[dict]:
        try:
            from bson import ObjectId
            doc = self.collection.find_one({"_id": ObjectId(workspace_id), "user_id": user_id})
            return self._map_id(doc)
        except Exception:
            return None
