from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.user import LoginRequest, TokenResponse, UserCreate, UserRead
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: DbSession):
    return AuthService(db).register(payload)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: DbSession):
    return AuthService(db).login(payload)


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser):
    return user
