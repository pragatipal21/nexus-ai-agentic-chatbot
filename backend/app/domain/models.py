from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

class MongoBaseModel(BaseModel):
    id: Optional[str] = Field(None, alias="_id")

class UserDB(MongoBaseModel):
    email: str
    hashed_password: str
    full_name: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class WorkspaceDB(MongoBaseModel):
    user_id: str
    name: str
    type: str # "general", "research", "resume"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class SessionDB(MongoBaseModel):
    workspace_id: str
    title: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class MessageDB(MongoBaseModel):
    session_id: str
    role: str # "user", "assistant"
    content: str
    sources: Optional[List[Dict[str, Any]]] = []
    tool_trace: Optional[List[Dict[str, Any]]] = []
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
