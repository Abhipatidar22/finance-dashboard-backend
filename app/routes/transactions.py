from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.rbac import require_admin, require_read_only
from app.db.database import get_db
from app.models.transaction import TransactionType
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.transaction import (
    TransactionCreate,
    TransactionListResponse,
    TransactionQueryParams,
    TransactionResponse,
    TransactionUpdate,
)
from app.services.transaction_service import TransactionService
from app.services.user_service import UserService

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.post("", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
def create_transaction(
    payload: TransactionCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    user = UserService(db).get_user(payload.user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid active user_id")
    return TransactionService(db).create_transaction(payload)


@router.get("", response_model=TransactionListResponse)
def get_transactions(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    category: str | None = Query(default=None, min_length=1, max_length=120),
    type: TransactionType | None = Query(default=None),
    search: str | None = Query(default=None, min_length=1, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_read_only),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="start_date cannot be after end_date")

    params = TransactionQueryParams(
        start_date=start_date,
        end_date=end_date,
        category=category,
        type=type,
        search=search,
        page=page,
        page_size=page_size,
    )

    items, pagination = TransactionService(db).list_transactions(params)
    return TransactionListResponse(items=items, pagination=pagination)


@router.put("/{transaction_id}", response_model=TransactionResponse)
def update_transaction(
    transaction_id: int,
    payload: TransactionUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    service = TransactionService(db)
    transaction = service.get_transaction(transaction_id)
    if not transaction:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    return service.update_transaction(transaction, payload)


@router.delete("/{transaction_id}", response_model=MessageResponse)
def delete_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    service = TransactionService(db)
    transaction = service.get_transaction(transaction_id)
    if not transaction:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    service.soft_delete_transaction(transaction)
    return MessageResponse(message="Transaction deleted successfully")
