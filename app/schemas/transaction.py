from datetime import date as DateType, datetime
from decimal import Decimal

from pydantic import Field, field_validator

from app.models.transaction import TransactionType
from app.schemas.common import BaseSchema, PaginationMeta


class TransactionCreate(BaseSchema):
    amount: Decimal = Field(gt=0)
    type: TransactionType
    category: str = Field(min_length=1, max_length=120)
    date: DateType
    description: str | None = Field(default=None, max_length=1000)
    user_id: int


class TransactionUpdate(BaseSchema):
    amount: Decimal | None = Field(default=None, gt=0)
    type: TransactionType | None = None
    category: str | None = Field(default=None, min_length=1, max_length=120)
    date: DateType | None = None
    description: str | None = Field(default=None, max_length=1000)


class TransactionResponse(BaseSchema):
    id: int
    amount: Decimal
    type: TransactionType
    category: str
    date: DateType
    description: str | None
    user_id: int
    is_deleted: bool
    created_at: datetime
    updated_at: datetime


class TransactionQueryParams(BaseSchema):
    start_date: DateType | None = None
    end_date: DateType | None = None
    category: str | None = None
    type: TransactionType | None = None
    search: str | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=10, ge=1, le=100)

    @field_validator("search")
    @classmethod
    def normalize_search(cls, value: str | None):
        if value is None:
            return value
        clean = value.strip()
        return clean if clean else None


class TransactionListResponse(BaseSchema):
    items: list[TransactionResponse]
    pagination: PaginationMeta
