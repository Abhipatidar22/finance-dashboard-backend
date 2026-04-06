from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, decode_token, verify_password
from app.models.user import User


class AuthService:
    def __init__(self, db: Session):
        self.db = db

    def login(self, email: str, password: str) -> str | None:
        user = self.db.scalar(select(User).where(User.email == email))
        if not user or not verify_password(password, user.hashed_password):
            return None
        if not user.is_active:
            return None
        return create_access_token(subject=user.email, role=user.role.value)

    def get_user_from_token(self, token: str) -> User | None:
        try:
            payload = decode_token(token)
        except ValueError:
            return None

        email = payload.get("sub")
        if not email:
            return None

        return self.db.scalar(select(User).where(User.email == email))
