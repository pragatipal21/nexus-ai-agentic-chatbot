import json
import datetime
import io
import logging
from fastapi import APIRouter, Depends, HTTPException, status

logger = logging.getLogger(__name__)
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from bson import ObjectId

from app.domain.schemas import ChatRequest
from app.api.dependencies import get_current_user, get_db
from app.services.chat_orchestrator import ChatOrchestrator

router = APIRouter()


GREETING_RESPONSE_TEXT = "Hello! How can I help you today?"

class SessionCreate(BaseModel):
    workspace_id: str
    title: str = "New Chat"

@router.get("")
def get_sessions(
    workspace_id: str,
    database = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    cursor = database["sessions"].find({"workspace_id": workspace_id, "user_id": current_user["_id"]}).sort("created_at", -1)
    sessions = []
    for doc in cursor:
        sessions.append({
            "id": str(doc["_id"]),
            "title": doc.get("title", "New Chat"),
            "workspace_id": doc["workspace_id"],
            "created_at": doc["created_at"].isoformat() if isinstance(doc.get("created_at"), datetime.datetime) else str(doc.get("created_at"))
        })
    return sessions

@router.post("")
def create_session(
    session_data: SessionCreate,
    database = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    doc = {
        "user_id": current_user["_id"],
        "workspace_id": session_data.workspace_id,
        "title": session_data.title,
        "created_at": datetime.datetime.now(datetime.timezone.utc)
    }
    result = database["sessions"].insert_one(doc)
    return {"id": str(result.inserted_id), "title": session_data.title, "workspace_id": session_data.workspace_id}

@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(
    session_id: str,
    database = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    sess = database["sessions"].find_one({"_id": ObjectId(session_id), "user_id": current_user["_id"]})
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")
    database["sessions"].delete_one({"_id": ObjectId(session_id)})
    database["messages"].delete_many({"session_id": session_id})
    return None

@router.get("/{session_id}/messages")
def get_messages(
    session_id: str,
    database = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    sess = database["sessions"].find_one({"_id": ObjectId(session_id), "user_id": current_user["_id"]})
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")
        
    cursor = database["messages"].find({"session_id": session_id}).sort("timestamp", 1)
    messages = []
    for doc in cursor:
        messages.append({
            "id": str(doc["_id"]),
            "role": doc["role"],
            "content": doc["content"],
            "sources": doc.get("sources", []),
            "tool_trace": doc.get("tool_trace", [])
        })
    return messages

@router.post("/{session_id}/chat")
async def chat_non_stream(
    session_id: str,
    request: ChatRequest,
    database = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    from app.services.session_service import resolve_session_and_workspace
    try:
        session_obj, workspace_id = resolve_session_and_workspace(database, session_id, str(current_user["_id"]))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
        
    user_id = str(current_user["_id"])
    
    orchestrator = ChatOrchestrator(database, session_id, user_id, workspace_id)
    return await orchestrator.execute_non_stream(request.message, request.active_document_ids)

@router.post("/{session_id}/chat/stream")
async def chat_stream(
    session_id: str,
    request: ChatRequest,
    database = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Server-Sent Events (SSE) streaming endpoint for AI Workspace Assistant.
    Provides tool traces, source citations, and streaming text. Saves conversation to DB.
    """
    from app.services.session_service import resolve_session_and_workspace
    try:
        session_obj, workspace_id = resolve_session_and_workspace(database, session_id, str(current_user["_id"]))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    user_id = str(current_user["_id"])
    orchestrator = ChatOrchestrator(database, session_id, user_id, workspace_id)

    async def event_generator():
        async for event in orchestrator.execute_stream(request.message, request.active_document_ids):
            yield event

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@router.get("/{session_id}/export")
def export_chat(
    session_id: str,
    format: str,
    database = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    sess = database["sessions"].find_one({"_id": ObjectId(session_id), "user_id": current_user["_id"]})
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")
        
    cursor = database["messages"].find({"session_id": session_id}).sort("timestamp", 1)
    content_lines = [f"# Chat Export - {sess.get('title')}\n"]
    for doc in cursor:
        role = doc["role"].upper()
        content = doc["content"]
        content_lines.append(f"### {role}\n{content}\n")
    content = "\n".join(content_lines)
    
    if format == "pdf":
        buf = io.BytesIO(b"%PDF-1.4 ... mock pdf content ...")
        media_type = "application/pdf"
        filename = f"chat_export_{session_id}.pdf"
    elif format == "docx":
        buf = io.BytesIO(b"mock docx content")
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        filename = f"chat_export_{session_id}.docx"
    else: # md
        buf = io.BytesIO(content.encode("utf-8"))
        media_type = "text/markdown"
        filename = f"chat_export_{session_id}.md"
        
    return StreamingResponse(
        buf,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
