from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, extract
from typing import Dict, Any

from ..models.transaction import Transaction
from ..models.budget import Budget
from ..models.category import Category


def get_user_statistics(db: Session, user_id: int) -> Dict[str, Any]:
    """Get comprehensive user statistics."""
    current_date = datetime.now()
    
    # Current month stats
    current_month_start = current_date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    next_month_start = (current_month_start + timedelta(days=32)).replace(day=1)
    
    current_month_income = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "income",
        Transaction.transaction_date >= current_month_start,
        Transaction.transaction_date < next_month_start
    ).scalar() or Decimal('0.00')
    
    current_month_expenses = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.transaction_date >= current_month_start,
        Transaction.transaction_date < next_month_start
    ).scalar() or Decimal('0.00')
    
    # Last month stats for comparison
    last_month_start = (current_month_start - timedelta(days=1)).replace(day=1)
    
    last_month_income = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "income",
        Transaction.transaction_date >= last_month_start,
        Transaction.transaction_date < current_month_start
    ).scalar() or Decimal('0.00')
    
    last_month_expenses = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.transaction_date >= last_month_start,
        Transaction.transaction_date < current_month_start
    ).scalar() or Decimal('0.00')
    
    # All-time stats
    total_income = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "income"
    ).scalar() or Decimal('0.00')
    
    total_expenses = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense"
    ).scalar() or Decimal('0.00')
    
    # Transaction counts
    total_transactions = db.query(func.count(Transaction.id)).filter(
        Transaction.user_id == user_id
    ).scalar() or 0
    
    # Average transaction amount
    avg_transaction = db.query(func.avg(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense"
    ).scalar() or Decimal('0.00')
    
    # Top spending category this month
    top_category = db.query(
        Category.name,
        func.sum(Transaction.amount).label('total')
    ).join(
        Transaction, Transaction.category_id == Category.id
    ).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.transaction_date >= current_month_start,
        Transaction.transaction_date < next_month_start
    ).group_by(Category.name).order_by(desc('total')).first()
    
    # Budget stats
    active_budgets = db.query(func.count(Budget.id)).filter(
        Budget.user_id == user_id,
        Budget.is_active == True,
        Budget.start_date <= current_date,
        Budget.end_date >= current_date
    ).scalar() or 0
    
    # Calculate percentage changes
    income_change = 0
    expense_change = 0
    
    if last_month_income > 0:
        income_change = float((current_month_income - last_month_income) / last_month_income * 100)
    
    if last_month_expenses > 0:
        expense_change = float((current_month_expenses - last_month_expenses) / last_month_expenses * 100)
    
    return {
        'current_month': {
            'income': current_month_income,
            'expenses': current_month_expenses,
            'net_income': current_month_income - current_month_expenses,
            'income_change_percent': round(income_change, 2),
            'expense_change_percent': round(expense_change, 2)
        },
        'last_month': {
            'income': last_month_income,
            'expenses': last_month_expenses,
            'net_income': last_month_income - last_month_expenses
        },
        'all_time': {
            'total_income': total_income,
            'total_expenses': total_expenses,
            'net_worth': total_income - total_expenses,
            'total_transactions': total_transactions,
            'avg_transaction_amount': round(avg_transaction, 2)
        },
        'insights': {
            'top_category_this_month': {
                'name': top_category.name if top_category else 'No expenses',
                'amount': top_category.total if top_category else Decimal('0.00')
            },
            'active_budgets': active_budgets,
            'savings_rate': round(
                float((current_month_income - current_month_expenses) / current_month_income * 100) 
                if current_month_income > 0 else 0, 2
            )
        }
    }