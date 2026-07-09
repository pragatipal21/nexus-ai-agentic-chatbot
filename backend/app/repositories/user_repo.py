from typing import Optional
from app.repositories.base import BaseRepository

class UserRepository(BaseRepository):
    def get_by_email(self, email: str) -> Optional[dict]:
        try:
            doc = self.collection.find_one({"email": email})
            return self._map_id(doc)
        except Exception:
            return None
