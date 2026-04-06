from datetime import datetime

from pydantic import EmailStr, Field

from app.models.user import UserRole
from app.schemas.common import BaseSchema


class UserCreate(BaseSchema):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    role: UserRole = UserRole.viewer


class UserUpdateRole(BaseSchema):
    role: UserRole


class UserUpdateActive(BaseSchema):
    is_active: bool


class UserResponse(BaseSchema):
    id: int
    name: str
    email: EmailStr
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime
