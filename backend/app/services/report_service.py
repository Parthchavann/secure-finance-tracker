from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, extract
from typing import Dict, Any, List

from ..models.transaction import Transaction
from ..models.category import Category
from ..models.budget import Budget
from .stats_service import get_user_statistics


def get_dashboard_data(db: Session, user_id: int) -> Dict[str, Any]:
    """Get comprehensive dashboard data."""
    stats = get_user_statistics(db, user_id)
    
    # Get recent transactions
    recent_transactions = db.query(Transaction).filter(
        Transaction.user_id == user_id
    ).order_by(desc(Transaction.transaction_date)).limit(5).all()
    
    # Get upcoming budget alerts
    from .budget_service import get_current_budget_status
    budget_status = get_current_budget_status(db, user_id)
    
    # Get spending trend for last 7 days
    seven_days_ago = datetime.now() - timedelta(days=7)
    daily_spending = db.query(
        func.date(Transaction.transaction_date).label('date'),
        func.sum(Transaction.amount).label('amount')
    ).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.transaction_date >= seven_days_ago
    ).group_by(func.date(Transaction.transaction_date)).all()
    
    return {
        'user_stats': stats,
        'recent_transactions': [
            {
                'id': t.id,
                'amount': t.amount,
                'description': t.description,
                'date': t.transaction_date.isoformat(),
                'type': t.transaction_type
            } for t in recent_transactions
        ],
        'budget_status': budget_status,
        'daily_spending_trend': [
            {
                'date': row.date.isoformat(),
                'amount': row.amount
            } for row in daily_spending
        ]
    }


def get_spending_trends(db: Session, user_id: int, period: str, months: int) -> Dict[str, Any]:
    """Get spending trends over specified period."""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=months * 30)
    
    if period == "daily":
        group_by = func.date(Transaction.transaction_date)
        date_format = "date"
    elif period == "weekly":
        group_by = func.concat(
            extract('year', Transaction.transaction_date),
            '-W',
            extract('week', Transaction.transaction_date)
        )
        date_format = "week"
    elif period == "monthly":
        group_by = func.concat(
            extract('year', Transaction.transaction_date),
            '-',
            func.lpad(extract('month', Transaction.transaction_date).cast(db.String), 2, '0')
        )
        date_format = "month"
    else:  # yearly
        group_by = extract('year', Transaction.transaction_date)
        date_format = "year"
    
    trends = db.query(
        group_by.label('period'),
        Transaction.transaction_type,
        func.sum(Transaction.amount).label('total_amount'),
        func.count(Transaction.id).label('transaction_count')
    ).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_date >= start_date,
        Transaction.transaction_date <= end_date
    ).group_by(group_by, Transaction.transaction_type).order_by(group_by).all()
    
    # Organize data by period
    result = {}
    for trend in trends:
        period_key = str(trend.period)
        if period_key not in result:
            result[period_key] = {'income': 0, 'expenses': 0, 'transfers': 0}
        
        if trend.transaction_type == 'income':
            result[period_key]['income'] = trend.total_amount
        elif trend.transaction_type == 'expense':
            result[period_key]['expenses'] = trend.total_amount
        elif trend.transaction_type == 'transfer':
            result[period_key]['transfers'] = trend.total_amount
    
    return {
        'period_type': period,
        'months_included': months,
        'trends': [
            {
                'period': period_key,
                'income': values['income'],
                'expenses': values['expenses'],
                'transfers': values['transfers'],
                'net_income': values['income'] - values['expenses']
            }
            for period_key, values in result.items()
        ]
    }


def get_category_breakdown(db: Session, user_id: int, start_date: datetime, end_date: datetime, transaction_type: str) -> Dict[str, Any]:
    """Get category breakdown for transactions."""
    query = db.query(
        Category.id,
        Category.name,
        Category.color,
        Category.icon,
        func.sum(Transaction.amount).label('total_amount'),
        func.count(Transaction.id).label('transaction_count'),
        func.avg(Transaction.amount).label('avg_amount')
    ).join(
        Transaction, Transaction.category_id == Category.id
    ).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_date >= start_date,
        Transaction.transaction_date <= end_date
    )
    
    if transaction_type != 'all':
        query = query.filter(Transaction.transaction_type == transaction_type)
    
    results = query.group_by(
        Category.id, Category.name, Category.color, Category.icon
    ).order_by(desc(func.sum(Transaction.amount))).all()
    
    total_amount = sum(result.total_amount for result in results)
    
    breakdown = []
    for result in results:
        percentage = (result.total_amount / total_amount * 100) if total_amount > 0 else 0
        
        breakdown.append({
            'category_id': result.id,
            'category_name': result.name,
            'color': result.color,
            'icon': result.icon,
            'total_amount': result.total_amount,
            'transaction_count': result.transaction_count,
            'average_amount': round(result.avg_amount, 2),
            'percentage': round(percentage, 2)
        })
    
    return {
        'period': {
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat()
        },
        'transaction_type': transaction_type,
        'total_amount': total_amount,
        'categories': breakdown
    }


def get_budget_performance(db: Session, user_id: int, months: int) -> Dict[str, Any]:
    """Get budget performance over time."""
    start_date = datetime.now() - timedelta(days=months * 30)
    
    budgets = db.query(Budget).filter(
        Budget.user_id == user_id,
        Budget.end_date >= start_date
    ).all()
    
    performance = []
    for budget in budgets:
        from .budget_service import calculate_budget_usage
        usage = calculate_budget_usage(db, budget.id)
        
        performance.append({
            'budget_id': budget.id,
            'budget_name': budget.name,
            'category_name': budget.category.name if budget.category else 'Overall',
            'period': f"{budget.start_date.strftime('%Y-%m')} to {budget.end_date.strftime('%Y-%m')}",
            'budgeted_amount': budget.amount,
            'spent_amount': usage.get('spent_amount', 0),
            'remaining_amount': usage.get('remaining_amount', 0),
            'percentage_used': usage.get('percentage_used', 0),
            'status': 'exceeded' if usage.get('percentage_used', 0) >= 100 else 
                     'warning' if usage.get('percentage_used', 0) >= 80 else 'good'
        })
    
    return {
        'months_analyzed': months,
        'total_budgets': len(performance),
        'budget_performance': performance
    }


def get_monthly_comparison(db: Session, user_id: int, current_month: datetime, compare_months: int) -> Dict[str, Any]:
    """Get monthly spending comparison."""
    comparisons = []
    
    for i in range(compare_months + 1):  # Include current month
        month_date = current_month - timedelta(days=i * 30)
        month_start = month_date.replace(day=1)
        
        if month_start.month == 12:
            month_end = month_start.replace(year=month_start.year + 1, month=1) - timedelta(days=1)
        else:
            month_end = month_start.replace(month=month_start.month + 1) - timedelta(days=1)
        
        income = db.query(func.sum(Transaction.amount)).filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == "income",
            Transaction.transaction_date >= month_start,
            Transaction.transaction_date <= month_end
        ).scalar() or Decimal('0.00')
        
        expenses = db.query(func.sum(Transaction.amount)).filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == "expense",
            Transaction.transaction_date >= month_start,
            Transaction.transaction_date <= month_end
        ).scalar() or Decimal('0.00')
        
        comparisons.append({
            'month': month_start.strftime('%Y-%m'),
            'month_name': month_start.strftime('%B %Y'),
            'income': income,
            'expenses': expenses,
            'net_income': income - expenses,
            'is_current': i == 0
        })
    
    return {
        'base_month': current_month.strftime('%Y-%m'),
        'comparison_months': compare_months,
        'monthly_data': comparisons
    }


def calculate_financial_health_score(db: Session, user_id: int) -> Dict[str, Any]:
    """Calculate financial health score and provide insights."""
    current_month = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    last_month = (current_month - timedelta(days=1)).replace(day=1)
    
    # Get current month data
    current_income = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "income",
        Transaction.transaction_date >= current_month
    ).scalar() or Decimal('0.00')
    
    current_expenses = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.transaction_date >= current_month
    ).scalar() or Decimal('0.00')
    
    # Calculate scores (0-100)
    savings_rate = float((current_income - current_expenses) / current_income * 100) if current_income > 0 else 0
    savings_score = min(100, max(0, savings_rate * 2))  # 50% savings rate = 100 score
    
    # Budget adherence score
    from .budget_service import get_current_budget_status
    budget_status = get_current_budget_status(db, user_id)
    budget_score = 100
    
    for budget in budget_status.get('budgets', []):
        if budget['percentage_used'] > 100:
            budget_score -= 20
        elif budget['percentage_used'] > 90:
            budget_score -= 10
        elif budget['percentage_used'] > 80:
            budget_score -= 5
    
    budget_score = max(0, budget_score)
    
    # Consistency score (based on regular transaction patterns)
    consistency_score = 75  # Base score, would be calculated based on transaction regularity
    
    # Overall score
    overall_score = (savings_score * 0.4 + budget_score * 0.4 + consistency_score * 0.2)
    
    # Generate insights
    insights = []
    if savings_rate < 10:
        insights.append("Consider increasing your savings rate. Aim for at least 10-20% of income.")
    if budget_score < 80:
        insights.append("You're exceeding some budget limits. Review your spending categories.")
    if overall_score >= 80:
        insights.append("Great job! Your financial health is excellent.")
    elif overall_score >= 60:
        insights.append("Good financial health, but there's room for improvement.")
    else:
        insights.append("Consider reviewing your spending habits and creating a budget plan.")
    
    return {
        'overall_score': round(overall_score, 1),
        'component_scores': {
            'savings': round(savings_score, 1),
            'budget_adherence': round(budget_score, 1),
            'consistency': round(consistency_score, 1)
        },
        'metrics': {
            'savings_rate': round(savings_rate, 2),
            'monthly_income': current_income,
            'monthly_expenses': current_expenses,
            'net_income': current_income - current_expenses
        },
        'insights': insights,
        'grade': 'A' if overall_score >= 90 else 
                'B' if overall_score >= 80 else 
                'C' if overall_score >= 70 else 
                'D' if overall_score >= 60 else 'F'
    }