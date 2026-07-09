from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pymongo import MongoClient
from app.core.config import settings
from app.repositories.user_repo import UserRepository
from app.services.auth_service import AuthService
from app.core.security import decode_access_token

# MongoDB Connection Pool
client = MongoClient(settings.MONGO_URI)
db = client[settings.MONGO_DB_NAME]

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login-oauth")

def get_db():
    yield db

def get_user_repository(database = Depends(get_db)) -> UserRepository:
    return UserRepository(database["users"])

def get_auth_service(user_repo: UserRepository = Depends(get_user_repository)) -> AuthService:
    return AuthService(user_repo)

def get_current_user(token: str = Depends(oauth2_scheme), user_repo: UserRepository = Depends(get_user_repository)) -> dict:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception
        
    user_id: str = payload.get("sub")
    if user_id is None:
        raise credentials_exception
        
    user = user_repo.get_by_id(user_id)
    if user is None:
        raise credentials_exception
    return user
