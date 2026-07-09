from typing import List, Optional
from app.repositories.workspace_repo import WorkspaceRepository
from app.domain.schemas import WorkspaceCreate, WorkspaceResponse
from app.domain.models import WorkspaceDB

class WorkspaceService:
    def __init__(self, workspace_repo: WorkspaceRepository):
        self.workspace_repo = workspace_repo

    def create_workspace(self, user_id: str, workspace_data: WorkspaceCreate) -> WorkspaceResponse:
        db_workspace = WorkspaceDB(
            user_id=user_id,
            name=workspace_data.name,
            type=workspace_data.type
        )
        
        workspace_id = self.workspace_repo.create(db_workspace.model_dump(by_alias=True, exclude_none=True))
        
        return WorkspaceResponse(
            id=workspace_id,
            name=workspace_data.name,
            type=workspace_data.type
        )

    def get_user_workspaces(self, user_id: str) -> List[WorkspaceResponse]:
        docs = self.workspace_repo.get_by_user_id(user_id)
        return [WorkspaceResponse(id=doc["_id"], name=doc["name"], type=doc["type"]) for doc in docs]

    def get_workspace(self, workspace_id: str, user_id: str) -> Optional[WorkspaceResponse]:
        doc = self.workspace_repo.get_workspace_by_id_and_user(workspace_id, user_id)
        if not doc:
            return None
        return WorkspaceResponse(id=doc["_id"], name=doc["name"], type=doc["type"])

    def update_workspace(self, workspace_id: str, user_id: str, name: str) -> bool:
        ws = self.workspace_repo.get_workspace_by_id_and_user(workspace_id, user_id)
        if not ws:
            return False
        return self.workspace_repo.update(workspace_id, {"name": name})

    def delete_workspace(self, workspace_id: str, user_id: str) -> bool:
        ws = self.workspace_repo.get_workspace_by_id_and_user(workspace_id, user_id)
        if not ws:
            return False
        return self.workspace_repo.delete(workspace_id)
