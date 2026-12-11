import logging

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ConflictError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.db.transaction import transaction
from app.models import User, UserProfile
from app.repositories.user_repository import UserRepository
from app.schemas.user import LoginRequest, TokenResponse, UserCreate, UserRead

logger = logging.getLogger(__name__)

EMAIL_TAKEN = "An account with this email already exists."
BAD_LOGIN = "Incorrect email or password."
# Compared against when the email is unknown, so both failure paths take similar time.
_DUMMY_HASH = hash_password("timing-equaliser-0")


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.users = UserRepository(db)

    def register(self, data: UserCreate) -> User:
        if self.users.get_by_email(data.email):
            raise ConflictError(EMAIL_TAKEN, code="email_taken")
        user = User(email=data.email, full_name=data.full_name, password_hash=hash_password(data.password))
        user.profile = UserProfile()
        try:
            with transaction(self.db):
                self.users.add(user)
        except IntegrityError as exc:  # two sign-ups with the same email at the same time
            raise ConflictError(EMAIL_TAKEN, code="email_taken") from exc
        logger.info("Registered user %s", user.id)
        return user

    def login(self, data: LoginRequest) -> TokenResponse:
        user = self.users.get_by_email(data.email)
        password_ok = verify_password(data.password, user.password_hash if user else _DUMMY_HASH)
        if not user or not password_ok or not user.is_active:
            raise UnauthorizedError(BAD_LOGIN, code="invalid_credentials")
        minutes = get_settings().access_token_expire_minutes
        return TokenResponse(
            access_token=create_access_token(user.id),
            expires_in=minutes * 60,
            user=UserRead.model_validate(user),
        )
