from typing import Optional
from app.repositories.user_repo import UserRepository
from app.domain.schemas import UserCreate, UserLogin, UserResponse
from app.core.security import get_password_hash, verify_password, create_access_token
from app.domain.models import UserDB
import logging

logger = logging.getLogger(__name__)

class AuthService:
    def __init__(self, user_repo: UserRepository):
        self.user_repo = user_repo

    def register_user(self, user_data: UserCreate) -> Optional[UserResponse]:
        # Check if user exists
        existing = self.user_repo.get_by_email(user_data.email)
        if existing:
            return None
            
        hashed_pw = get_password_hash(user_data.password)
        db_user = UserDB(
            email=user_data.email,
            hashed_password=hashed_pw,
            full_name=user_data.full_name
        )
        
        user_id = self.user_repo.create(db_user.model_dump(by_alias=True, exclude_none=True))
        
        return UserResponse(
            id=user_id,
            email=user_data.email,
            full_name=user_data.full_name
        )

    def login_user(self, login_data: UserLogin) -> Optional[str]:
        user_doc = self.user_repo.get_by_email(login_data.email)
        if not user_doc:
            return None
            
        if not verify_password(login_data.password, user_doc["hashed_password"]):
            return None
            
        # Create JWT
        token = create_access_token(data={"sub": str(user_doc["_id"])})
        return token
