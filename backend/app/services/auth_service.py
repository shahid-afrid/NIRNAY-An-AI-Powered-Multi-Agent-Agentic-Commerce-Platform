import logging

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.core.security import hash_password
from app.db.transaction import transaction
from app.models import User, UserProfile
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate

logger = logging.getLogger(__name__)

EMAIL_TAKEN = "An account with this email already exists."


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
