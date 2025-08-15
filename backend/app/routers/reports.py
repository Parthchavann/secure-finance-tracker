from typing import List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.user import User
from .auth import get_current_active_user

router = APIRouter()


@router.get("/dashboard")
async def get_dashboard_data(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get dashboard summary data."""
    from ..services.report_service import get_dashboard_data
    
    data = get_dashboard_data(db, current_user.id)
    return data


@router.get("/spending-trends")
async def get_spending_trends(
    period: str = Query("monthly", regex="^(daily|weekly|monthly|yearly)$"),
    months: int = Query(6, ge=1, le=24),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get spending trends over time."""
    from ..services.report_service import get_spending_trends
    
    trends = get_spending_trends(db, current_user.id, period, months)
    return trends


@router.get("/category-breakdown")
async def get_category_breakdown(
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    transaction_type: str = Query("expense", regex="^(expense|income|all)$"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get category breakdown for a specific period."""
    from ..services.report_service import get_category_breakdown
    
    breakdown = get_category_breakdown(db, current_user.id, start_date, end_date, transaction_type)
    return breakdown


@router.get("/budget-performance")
async def get_budget_performance(
    months: int = Query(6, ge=1, le=12),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get budget performance over time."""
    from ..services.report_service import get_budget_performance
    
    performance = get_budget_performance(db, current_user.id, months)
    return performance


@router.get("/monthly-comparison")
async def get_monthly_comparison(
    current_month: Optional[datetime] = None,
    compare_months: int = Query(3, ge=1, le=12),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get monthly spending comparison."""
    from ..services.report_service import get_monthly_comparison
    
    if not current_month:
        current_month = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    comparison = get_monthly_comparison(db, current_user.id, current_month, compare_months)
    return comparison


@router.get("/financial-health")
async def get_financial_health_score(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get financial health score and insights."""
    from ..services.report_service import calculate_financial_health_score
    
    health_score = calculate_financial_health_score(db, current_user.id)
    return health_score


@router.get("/export/csv")
async def export_transactions_csv(
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    category_id: Optional[int] = None,
    transaction_type: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Export transactions to CSV."""
    from ..services.export_service import export_transactions_csv
    from fastapi.responses import StreamingResponse
    
    csv_data = export_transactions_csv(
        db, current_user.id, start_date, end_date, category_id, transaction_type
    )
    
    def generate_csv():
        yield csv_data
    
    return StreamingResponse(
        generate_csv(),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=transactions_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.csv"
        }
    )


@router.get("/insights")
async def get_financial_insights(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get AI-powered financial insights and recommendations."""
    from ..services.insight_service import generate_financial_insights
    
    insights = generate_financial_insights(db, current_user.id)
    return insights