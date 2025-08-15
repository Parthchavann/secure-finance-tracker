from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import and_, func, extract, or_
from typing import Dict, Any, List

from ..models.budget import Budget
from ..models.transaction import Transaction
from ..models.alert import Alert


def calculate_budget_usage(db: Session, budget_id: int) -> Dict[str, Any]:
    """Calculate budget usage statistics."""
    budget = db.query(Budget).filter(Budget.id == budget_id).first()
    if not budget:
        return {}
    
    # Get total spent amount for this budget
    query = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == budget.user_id,
        Transaction.transaction_type == "expense",
        Transaction.transaction_date >= budget.start_date,
        Transaction.transaction_date <= budget.end_date
    )
    
    # Filter by category if budget is category-specific
    if budget.category_id:
        query = query.filter(Transaction.category_id == budget.category_id)
    
    spent_amount = query.scalar() or Decimal('0.00')
    remaining_amount = budget.amount - spent_amount
    percentage_used = (spent_amount / budget.amount * 100) if budget.amount > 0 else Decimal('0.00')
    
    return {
        'spent_amount': spent_amount,
        'remaining_amount': remaining_amount,
        'percentage_used': round(percentage_used, 2)
    }


def check_budget_alerts(db: Session, user_id: int, category_id: int = None):
    """Check and send budget alerts for user."""
    from .notification_service import send_budget_alert
    
    # Get active budgets for the user
    query = db.query(Budget).filter(
        Budget.user_id == user_id,
        Budget.is_active == True,
        Budget.start_date <= datetime.now(),
        Budget.end_date >= datetime.now()
    )
    
    if category_id:
        query = query.filter(
            or_(Budget.category_id == category_id, Budget.category_id.is_(None))
        )
    
    budgets = query.all()
    
    for budget in budgets:
        usage = calculate_budget_usage(db, budget.id)
        percentage_used = usage.get('percentage_used', 0)
        
        # Check thresholds and send alerts
        if percentage_used >= budget.alert_threshold_3 and not budget.alert_3_sent:
            # Budget exceeded
            send_budget_alert(
                db, budget, "budget_exceeded", 
                f"Budget '{budget.name}' has been exceeded! You've spent {percentage_used}% of your budget."
            )
            budget.alert_3_sent = True
            
        elif percentage_used >= budget.alert_threshold_2 and not budget.alert_2_sent:
            # High usage warning
            send_budget_alert(
                db, budget, "budget_warning_high", 
                f"Budget '{budget.name}' is {percentage_used}% used. Consider reducing spending."
            )
            budget.alert_2_sent = True
            
        elif percentage_used >= budget.alert_threshold_1 and not budget.alert_1_sent:
            # First warning
            send_budget_alert(
                db, budget, "budget_warning", 
                f"Budget '{budget.name}' is {percentage_used}% used. You're getting close to your limit."
            )
            budget.alert_1_sent = True
    
    db.commit()


def get_current_budget_status(db: Session, user_id: int) -> Dict[str, Any]:
    """Get current budget status for all active budgets."""
    current_date = datetime.now()
    
    budgets = db.query(Budget).filter(
        Budget.user_id == user_id,
        Budget.is_active == True,
        Budget.start_date <= current_date,
        Budget.end_date >= current_date
    ).all()
    
    budget_status = []
    total_budget = Decimal('0.00')
    total_spent = Decimal('0.00')
    
    for budget in budgets:
        usage = calculate_budget_usage(db, budget.id)
        
        budget_info = {
            'id': budget.id,
            'name': budget.name,
            'amount': budget.amount,
            'category_name': budget.category.name if budget.category else "Overall Budget",
            'spent_amount': usage['spent_amount'],
            'remaining_amount': usage['remaining_amount'],
            'percentage_used': usage['percentage_used'],
            'status': 'exceeded' if usage['percentage_used'] >= 100 else 
                     'warning' if usage['percentage_used'] >= 80 else 'good',
            'days_remaining': (budget.end_date - current_date).days
        }
        
        budget_status.append(budget_info)
        total_budget += budget.amount
        total_spent += usage['spent_amount']
    
    return {
        'budgets': budget_status,
        'summary': {
            'total_budget': total_budget,
            'total_spent': total_spent,
            'total_remaining': total_budget - total_spent,
            'overall_percentage': round((total_spent / total_budget * 100) if total_budget > 0 else 0, 2)
        }
    }