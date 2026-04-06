from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.rbac import require_analytics
from app.db.database import get_db
from app.models.user import User
from app.schemas.analytics import AnalyticsSummaryResponse, CategoryTotal, MonthlyTrendItem, TotalsResponse
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/summary", response_model=AnalyticsSummaryResponse)
def analytics_summary(
    db: Session = Depends(get_db),
    _: User = Depends(require_analytics),
):
    data = AnalyticsService(db).get_summary()
    return AnalyticsSummaryResponse(**data)


@router.get("/totals", response_model=TotalsResponse)
def analytics_totals(
    db: Session = Depends(get_db),
    _: User = Depends(require_analytics),
):
    return TotalsResponse(**AnalyticsService(db).get_totals())


@router.get("/category-wise", response_model=list[CategoryTotal])
def analytics_category_wise(
    db: Session = Depends(get_db),
    _: User = Depends(require_analytics),
):
    return [CategoryTotal(**item) for item in AnalyticsService(db).get_category_wise_totals()]


@router.get("/monthly-trends", response_model=list[MonthlyTrendItem])
def analytics_monthly_trends(
    db: Session = Depends(get_db),
    _: User = Depends(require_analytics),
):
    return [MonthlyTrendItem(**item) for item in AnalyticsService(db).get_monthly_trends()]


@router.get("/recent-transactions", response_model=list[int])
def analytics_recent_transactions(
    db: Session = Depends(get_db),
    _: User = Depends(require_analytics),
):
    return AnalyticsService(db).get_recent_transactions(limit=5)
