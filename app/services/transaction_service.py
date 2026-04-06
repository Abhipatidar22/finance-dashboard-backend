from datetime import datetime
from decimal import Decimal

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.models.transaction import Transaction
from app.schemas.transaction import TransactionCreate, TransactionQueryParams, TransactionUpdate
from app.utils.pagination import build_pagination


class TransactionService:
    def __init__(self, db: Session):
        self.db = db

    def create_transaction(self, payload: TransactionCreate) -> Transaction:
        transaction = Transaction(
            amount=payload.amount,
            type=payload.type,
            category=payload.category,
            date=payload.date,
            description=payload.description,
            user_id=payload.user_id,
        )
        self.db.add(transaction)
        self.db.commit()
        self.db.refresh(transaction)
        return transaction

    def get_transaction(self, transaction_id: int) -> Transaction | None:
        stmt = select(Transaction).where(
            and_(Transaction.id == transaction_id, Transaction.is_deleted.is_(False))
        )
        return self.db.scalar(stmt)

    def list_transactions(self, params: TransactionQueryParams):
        filters = [Transaction.is_deleted.is_(False)]

        if params.start_date:
            filters.append(Transaction.date >= params.start_date)
        if params.end_date:
            filters.append(Transaction.date <= params.end_date)
        if params.category:
            filters.append(func.lower(Transaction.category) == params.category.lower())
        if params.type:
            filters.append(Transaction.type == params.type)
        if params.search:
            pattern = f"%{params.search}%"
            filters.append(
                or_(
                    Transaction.category.ilike(pattern),
                    Transaction.description.ilike(pattern),
                )
            )

        count_stmt = select(func.count(Transaction.id)).where(and_(*filters))
        total_items = self.db.scalar(count_stmt) or 0

        stmt = (
            select(Transaction)
            .where(and_(*filters))
            .order_by(Transaction.date.desc(), Transaction.id.desc())
            .offset((params.page - 1) * params.page_size)
            .limit(params.page_size)
        )
        items = list(self.db.scalars(stmt).all())
        pagination = build_pagination(params.page, params.page_size, int(total_items))

        return items, pagination

    def update_transaction(self, transaction: Transaction, payload: TransactionUpdate) -> Transaction:
        data = payload.model_dump(exclude_unset=True)
        for key, value in data.items():
            setattr(transaction, key, value)
        self.db.commit()
        self.db.refresh(transaction)
        return transaction

    def soft_delete_transaction(self, transaction: Transaction) -> None:
        transaction.is_deleted = True
        transaction.deleted_at = datetime.utcnow()
        self.db.commit()

    @staticmethod
    def normalize_decimal(value: Decimal | None) -> Decimal:
        return value if value is not None else Decimal("0")
