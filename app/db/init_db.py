from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.models.user import User, UserRole


def seed_default_admin(db: Session) -> None:
    existing_admin = db.scalar(select(User).where(User.role == UserRole.admin))
    if existing_admin:
        return

    admin = User(
        name="System Admin",
        email="admin@example.com",
        hashed_password=get_password_hash("Admin@123"),
        role=UserRole.admin,
        is_active=True,
    )
    db.add(admin)
    db.commit()
