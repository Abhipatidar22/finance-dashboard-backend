from collections import defaultdict
from decimal import Decimal

from sqlalchemy import and_, extract, func, select
from sqlalchemy.orm import Session

from app.models.transaction import Transaction, TransactionType


class AnalyticsService:
    def __init__(self, db: Session):
        self.db = db

    def get_totals(self) -> dict:
        stmt = (
            select(
                Transaction.type,
                func.coalesce(func.sum(Transaction.amount), 0).label("total"),
            )
            .where(Transaction.is_deleted.is_(False))
            .group_by(Transaction.type)
        )

        total_income = Decimal("0")
        total_expense = Decimal("0")

        for row in self.db.execute(stmt).all():
            if row.type == TransactionType.income:
                total_income = Decimal(row.total)
            elif row.type == TransactionType.expense:
                total_expense = Decimal(row.total)

        return {
            "total_income": total_income,
            "total_expense": total_expense,
            "net_balance": total_income - total_expense,
        }

    def get_category_wise_totals(self) -> list[dict]:
        stmt = (
            select(
                Transaction.category,
                func.coalesce(func.sum(Transaction.amount), 0).label("total"),
            )
            .where(Transaction.is_deleted.is_(False))
            .group_by(Transaction.category)
            .order_by(func.sum(Transaction.amount).desc())
        )
        return [
            {"category": row.category, "total": Decimal(row.total)}
            for row in self.db.execute(stmt).all()
        ]

    def get_monthly_trends(self) -> list[dict]:
        stmt = (
            select(
                extract("year", Transaction.date).label("year"),
                extract("month", Transaction.date).label("month"),
                Transaction.type,
                func.coalesce(func.sum(Transaction.amount), 0).label("total"),
            )
            .where(Transaction.is_deleted.is_(False))
            .group_by(
                extract("year", Transaction.date),
                extract("month", Transaction.date),
                Transaction.type,
            )
            .order_by(extract("year", Transaction.date), extract("month", Transaction.date))
        )

        trend_map: dict[str, dict] = defaultdict(
            lambda: {
                "income": Decimal("0"),
                "expense": Decimal("0"),
            }
        )

        for row in self.db.execute(stmt).all():
            month_key = f"{int(row.year):04d}-{int(row.month):02d}"
            if row.type == TransactionType.income:
                trend_map[month_key]["income"] = Decimal(row.total)
            elif row.type == TransactionType.expense:
                trend_map[month_key]["expense"] = Decimal(row.total)

        response = []
        for month_key in sorted(trend_map.keys()):
            income = trend_map[month_key]["income"]
            expense = trend_map[month_key]["expense"]
            response.append(
                {
                    "month": month_key,
                    "income": income,
                    "expense": expense,
                    "net": income - expense,
                }
            )
        return response

    def get_recent_transactions(self, limit: int = 5) -> list[int]:
        stmt = (
            select(Transaction.id)
            .where(Transaction.is_deleted.is_(False))
            .order_by(Transaction.created_at.desc())
            .limit(limit)
        )
        return [row for row in self.db.scalars(stmt).all()]

    def get_summary(self) -> dict:
        return {
            "totals": self.get_totals(),
            "category_wise_totals": self.get_category_wise_totals(),
            "monthly_trends": self.get_monthly_trends(),
            "recent_transaction_ids": self.get_recent_transactions(5),
        }
