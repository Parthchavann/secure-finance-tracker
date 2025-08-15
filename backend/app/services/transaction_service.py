from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import and_, func, extract, desc
from typing import Dict, Any, List

from ..models.transaction import Transaction
from ..models.category import Category


def get_monthly_summary(db: Session, user_id: int, year: int, month: int) -> Dict[str, Any]:
    """Get monthly transaction summary."""
    start_date = datetime(year, month, 1)
    if month == 12:
        end_date = datetime(year + 1, 1, 1) - timedelta(days=1)
    else:
        end_date = datetime(year, month + 1, 1) - timedelta(days=1)
    
    # Get total income and expenses
    income = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "income",
        Transaction.transaction_date >= start_date,
        Transaction.transaction_date <= end_date
    ).scalar() or Decimal('0.00')
    
    expenses = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.transaction_date >= start_date,
        Transaction.transaction_date <= end_date
    ).scalar() or Decimal('0.00')
    
    # Get transaction count by type
    transaction_counts = db.query(
        Transaction.transaction_type,
        func.count(Transaction.id)
    ).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_date >= start_date,
        Transaction.transaction_date <= end_date
    ).group_by(Transaction.transaction_type).all()
    
    counts = {t_type: count for t_type, count in transaction_counts}
    
    return {
        'period': f"{year}-{month:02d}",
        'start_date': start_date.isoformat(),
        'end_date': end_date.isoformat(),
        'total_income': income,
        'total_expenses': expenses,
        'net_income': income - expenses,
        'transaction_counts': {
            'income': counts.get('income', 0),
            'expenses': counts.get('expense', 0),
            'transfers': counts.get('transfer', 0),
            'total': sum(counts.values())
        }
    }


def get_category_summary(db: Session, user_id: int, start_date: datetime, end_date: datetime) -> List[Dict[str, Any]]:
    """Get transaction summary by category for a date range."""
    results = db.query(
        Category.id,
        Category.name,
        Category.color,
        Category.icon,
        Category.category_type,
        func.sum(Transaction.amount).label('total_amount'),
        func.count(Transaction.id).label('transaction_count'),
        func.avg(Transaction.amount).label('avg_amount')
    ).join(
        Transaction, Transaction.category_id == Category.id
    ).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_date >= start_date,
        Transaction.transaction_date <= end_date
    ).group_by(
        Category.id, Category.name, Category.color, Category.icon, Category.category_type
    ).order_by(desc(func.sum(Transaction.amount))).all()
    
    summary = []
    total_amount = sum(result.total_amount for result in results)
    
    for result in results:
        percentage = (result.total_amount / total_amount * 100) if total_amount > 0 else 0
        
        summary.append({
            'category_id': result.id,
            'category_name': result.name,
            'category_color': result.color,
            'category_icon': result.icon,
            'category_type': result.category_type,
            'total_amount': result.total_amount,
            'transaction_count': result.transaction_count,
            'average_amount': round(result.avg_amount, 2),
            'percentage': round(percentage, 2)
        })
    
    return summary


def detect_suspicious_spending(db: Session, user_id: int, transaction_amount: Decimal, category_id: int) -> bool:
    """Detect suspicious spending patterns."""
    # Get user's spending history for the category in the last 30 days
    thirty_days_ago = datetime.now() - timedelta(days=30)
    
    recent_transactions = db.query(Transaction.amount).filter(
        Transaction.user_id == user_id,
        Transaction.category_id == category_id,
        Transaction.transaction_type == "expense",
        Transaction.transaction_date >= thirty_days_ago
    ).all()
    
    if len(recent_transactions) < 3:  # Not enough data to determine pattern
        return False
    
    amounts = [t.amount for t in recent_transactions]
    avg_amount = sum(amounts) / len(amounts)
    
    # Flag as suspicious if transaction is more than 3x the average
    if transaction_amount > avg_amount * 3:
        return True
    
    # Check for multiple large transactions in a short period
    today = datetime.now().date()
    large_transactions_today = db.query(Transaction).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.amount >= avg_amount * 2,
        func.date(Transaction.transaction_date) == today
    ).count()
    
    if large_transactions_today >= 3:
        return True
    
    return False


def get_spending_patterns(db: Session, user_id: int, months: int = 6) -> Dict[str, Any]:
    """Analyze user's spending patterns."""
    start_date = datetime.now() - timedelta(days=months * 30)
    
    # Get spending by day of week
    day_of_week_spending = db.query(
        extract('dow', Transaction.transaction_date).label('day_of_week'),
        func.sum(Transaction.amount).label('total_amount'),
        func.count(Transaction.id).label('transaction_count')
    ).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.transaction_date >= start_date
    ).group_by(extract('dow', Transaction.transaction_date)).all()
    
    # Get spending by hour of day
    hour_spending = db.query(
        extract('hour', Transaction.transaction_date).label('hour'),
        func.sum(Transaction.amount).label('total_amount'),
        func.count(Transaction.id).label('transaction_count')
    ).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.transaction_date >= start_date
    ).group_by(extract('hour', Transaction.transaction_date)).all()
    
    # Get most frequent merchants
    top_merchants = db.query(
        Transaction.merchant,
        func.sum(Transaction.amount).label('total_amount'),
        func.count(Transaction.id).label('transaction_count')
    ).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.merchant.isnot(None),
        Transaction.transaction_date >= start_date
    ).group_by(Transaction.merchant).order_by(
        desc(func.sum(Transaction.amount))
    ).limit(10).all()
    
    return {
        'analysis_period_days': months * 30,
        'day_of_week_patterns': [
            {
                'day_of_week': int(row.day_of_week),
                'day_name': ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'][int(row.day_of_week)],
                'total_amount': row.total_amount,
                'transaction_count': row.transaction_count,
                'avg_amount': round(row.total_amount / row.transaction_count, 2) if row.transaction_count > 0 else 0
            }
            for row in day_of_week_spending
        ],
        'hourly_patterns': [
            {
                'hour': int(row.hour),
                'total_amount': row.total_amount,
                'transaction_count': row.transaction_count
            }
            for row in hour_spending
        ],
        'top_merchants': [
            {
                'merchant': row.merchant,
                'total_amount': row.total_amount,
                'transaction_count': row.transaction_count,
                'avg_amount': round(row.total_amount / row.transaction_count, 2)
            }
            for row in top_merchants
        ]
    }