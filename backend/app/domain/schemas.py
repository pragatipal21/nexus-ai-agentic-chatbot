from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Any

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserResponse(BaseModel):
    id: str
    email: EmailStr
    full_name: str

class WorkspaceCreate(BaseModel):
    name: str
    type: str = "general"

class WorkspaceResponse(BaseModel):
    id: str
    name: str
    type: str

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    message: str
    workspace_id: Optional[str] = None
    active_document_ids: Optional[List[str]] = None
