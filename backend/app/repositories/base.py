from typing import Generic, TypeVar, List, Optional, Dict, Any
from bson import ObjectId
from pymongo.collection import Collection

T = TypeVar("T")

class BaseRepository(Generic[T]):
    def __init__(self, collection: Collection):
        self.collection = collection

    def _map_id(self, doc: dict) -> dict:
        if not doc:
            return doc
        if "_id" in doc:
            doc["_id"] = str(doc["_id"])
        return doc

    def get_by_id(self, id: str) -> Optional[dict]:
        try:
            doc = self.collection.find_one({"_id": ObjectId(id)})
            return self._map_id(doc)
        except Exception:
            return None

    def get_all(self, filter_query: dict = None) -> List[dict]:
        filter_query = filter_query or {}
        cursor = self.collection.find(filter_query)
        return [self._map_id(doc) for doc in cursor]

    def create(self, item: dict) -> str:
        if "id" in item:
            item.pop("id", None)
        if "_id" in item and item["_id"] is None:
            item.pop("_id", None)
        result = self.collection.insert_one(item)
        return str(result.inserted_id)

    def update(self, id: str, item: dict) -> bool:
        try:
            result = self.collection.update_one({"_id": ObjectId(id)}, {"$set": item})
            return result.modified_count > 0
        except Exception:
            return False

    def delete(self, id: str) -> bool:
        try:
            result = self.collection.delete_one({"_id": ObjectId(id)})
            return result.deleted_count > 0
        except Exception:
            return False
