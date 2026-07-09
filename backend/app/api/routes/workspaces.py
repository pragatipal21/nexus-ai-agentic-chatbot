from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from app.domain.schemas import WorkspaceCreate, WorkspaceResponse
from app.services.workspace_service import WorkspaceService
from app.api.dependencies import get_current_user, get_db
from app.repositories.workspace_repo import WorkspaceRepository

router = APIRouter()

def get_workspace_service(database = Depends(get_db)) -> WorkspaceService:
    repo = WorkspaceRepository(database["workspaces"])
    return WorkspaceService(repo)

@router.post("/", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
def create_workspace(
    workspace_data: WorkspaceCreate,
    current_user: dict = Depends(get_current_user),
    workspace_service: WorkspaceService = Depends(get_workspace_service)
):
    return workspace_service.create_workspace(current_user["_id"], workspace_data)

@router.get("/", response_model=List[WorkspaceResponse])
def get_workspaces(
    current_user: dict = Depends(get_current_user),
    workspace_service: WorkspaceService = Depends(get_workspace_service)
):
    return workspace_service.get_user_workspaces(current_user["_id"])

@router.get("/{workspace_id}", response_model=WorkspaceResponse)
def get_workspace(
    workspace_id: str,
    current_user: dict = Depends(get_current_user),
    workspace_service: WorkspaceService = Depends(get_workspace_service)
):
    workspace = workspace_service.get_workspace(workspace_id, current_user["_id"])
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return workspace

@router.put("/{workspace_id}", response_model=WorkspaceResponse)
def update_workspace(
    workspace_id: str,
    workspace_data: WorkspaceCreate,
    current_user: dict = Depends(get_current_user),
    workspace_service: WorkspaceService = Depends(get_workspace_service)
):
    updated = workspace_service.update_workspace(workspace_id, current_user["_id"], workspace_data.name)
    if not updated:
        raise HTTPException(status_code=404, detail="Workspace not found or unauthorized")
    return WorkspaceResponse(id=workspace_id, name=workspace_data.name, type=workspace_data.type)

@router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workspace(
    workspace_id: str,
    current_user: dict = Depends(get_current_user),
    workspace_service: WorkspaceService = Depends(get_workspace_service)
):
    deleted = workspace_service.delete_workspace(workspace_id, current_user["_id"])
    if not deleted:
        raise HTTPException(status_code=404, detail="Workspace not found or unauthorized")
    return None
