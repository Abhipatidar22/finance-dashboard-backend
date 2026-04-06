from decimal import Decimal

from app.schemas.common import BaseSchema


class TotalsResponse(BaseSchema):
    total_income: Decimal
    total_expense: Decimal
    net_balance: Decimal


class CategoryTotal(BaseSchema):
    category: str
    total: Decimal


class MonthlyTrendItem(BaseSchema):
    month: str
    income: Decimal
    expense: Decimal
    net: Decimal


class AnalyticsSummaryResponse(BaseSchema):
    totals: TotalsResponse
    category_wise_totals: list[CategoryTotal]
    monthly_trends: list[MonthlyTrendItem]
    recent_transaction_ids: list[int]
