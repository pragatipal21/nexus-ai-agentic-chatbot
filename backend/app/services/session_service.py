from bson import ObjectId
from app.domain.exceptions import SessionNotFoundError, SessionAuthorizationError, WorkspaceResolutionError

def resolve_session_and_workspace(database, session_id: str, user_id: str) -> tuple[dict, str]:
    """
    Validates the session and retrieves the associated workspace_id.
    Fails gracefully with domain-specific exceptions if the session is invalid, unauthorized, or missing a workspace.
    """
    try:
        obj_id = ObjectId(session_id)
    except Exception:
        raise SessionNotFoundError(f"Invalid session ID format: {session_id}")

    session_obj = database["sessions"].find_one({"_id": obj_id})
    
    if not session_obj:
        raise SessionNotFoundError(f"Session {session_id} not found.")
        
    if str(session_obj.get("user_id", "")) != str(user_id):
        raise SessionAuthorizationError("User is not authorized to access this session.")
        
    workspace_id = session_obj.get("workspace_id")
    if not workspace_id:
        raise WorkspaceResolutionError("Session is missing a workspace association.")
        
    return session_obj, workspace_id
