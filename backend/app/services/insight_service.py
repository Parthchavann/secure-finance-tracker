from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, extract
from typing import Dict, Any, List

from ..models.transaction import Transaction
from ..models.category import Category
from ..models.budget import Budget


def generate_financial_insights(db: Session, user_id: int) -> Dict[str, Any]:
    """Generate AI-powered financial insights and recommendations."""
    
    insights = {
        'spending_insights': get_spending_insights(db, user_id),
        'budget_insights': get_budget_insights(db, user_id),
        'trend_insights': get_trend_insights(db, user_id),
        'savings_insights': get_savings_insights(db, user_id),
        'recommendations': get_personalized_recommendations(db, user_id)
    }
    
    return insights


def get_spending_insights(db: Session, user_id: int) -> List[Dict[str, Any]]:
    """Analyze spending patterns and generate insights."""
    insights = []
    
    # Current month vs last month spending
    current_month = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    last_month = (current_month - timedelta(days=1)).replace(day=1)
    
    current_spending = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.transaction_date >= current_month
    ).scalar() or Decimal('0.00')
    
    last_month_spending = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.transaction_date >= last_month,
        Transaction.transaction_date < current_month
    ).scalar() or Decimal('0.00')
    
    if last_month_spending > 0:
        change_percent = float((current_spending - last_month_spending) / last_month_spending * 100)
        
        if abs(change_percent) > 20:
            insights.append({
                'type': 'spending_change',
                'severity': 'high' if change_percent > 0 else 'positive',
                'title': f"{'Increased' if change_percent > 0 else 'Decreased'} Spending Alert",
                'message': f"Your spending has {'increased' if change_percent > 0 else 'decreased'} by {abs(change_percent):.1f}% compared to last month.",
                'value': change_percent,
                'recommendation': "Review your recent expenses to understand this change." if change_percent > 0 else "Great job on reducing your expenses!"
            })
    
    # Top spending categories this month
    top_categories = db.query(
        Category.name,
        Category.color,
        func.sum(Transaction.amount).label('total'),
        func.count(Transaction.id).label('count')
    ).join(
        Transaction, Transaction.category_id == Category.id
    ).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.transaction_date >= current_month
    ).group_by(Category.name, Category.color).order_by(desc('total')).limit(3).all()
    
    if top_categories:
        total_spending = sum(cat.total for cat in top_categories)
        top_category = top_categories[0]
        
        insights.append({
            'type': 'top_category',
            'severity': 'info',
            'title': f"Top Spending: {top_category.name}",
            'message': f"You've spent ${top_category.total} on {top_category.name} this month ({top_category.count} transactions).",
            'value': float(top_category.total),
            'percentage': float(top_category.total / total_spending * 100) if total_spending > 0 else 0,
            'recommendation': f"Consider if your {top_category.name} spending aligns with your financial goals."
        })
    
    # Unusual spending detection
    unusual_transactions = detect_unusual_spending(db, user_id)
    if unusual_transactions:
        insights.append({
            'type': 'unusual_spending',
            'severity': 'warning',
            'title': "Unusual Spending Detected",
            'message': f"Found {len(unusual_transactions)} transactions that are significantly higher than your usual spending in those categories.",
            'transactions': unusual_transactions[:3],  # Show top 3
            'recommendation': "Review these transactions to ensure they're accurate and necessary."
        })
    
    return insights


def get_budget_insights(db: Session, user_id: int) -> List[Dict[str, Any]]:
    """Generate insights about budget performance."""
    insights = []
    
    from .budget_service import get_current_budget_status
    budget_status = get_current_budget_status(db, user_id)
    
    for budget in budget_status.get('budgets', []):
        if budget['percentage_used'] > 90:
            insights.append({
                'type': 'budget_warning',
                'severity': 'high' if budget['percentage_used'] > 100 else 'warning',
                'title': f"Budget Alert: {budget['name']}",
                'message': f"You've used {budget['percentage_used']:.1f}% of your {budget['name']} budget.",
                'budget_id': budget['id'],
                'remaining_days': budget['days_remaining'],
                'recommendation': f"Consider reducing spending in {budget['category_name']} for the rest of the period." if budget['percentage_used'] < 100 else f"You've exceeded your {budget['name']} budget. Review your spending strategy."
            })
        elif budget['percentage_used'] < 50 and budget['days_remaining'] < 10:
            insights.append({
                'type': 'budget_underutilized',
                'severity': 'positive',
                'title': f"Budget On Track: {budget['name']}",
                'message': f"Great job! You've only used {budget['percentage_used']:.1f}% of your {budget['name']} budget with {budget['days_remaining']} days remaining.",
                'budget_id': budget['id'],
                'recommendation': "You're managing this budget well. Consider if you can maintain this discipline in other areas."
            })
    
    return insights


def get_trend_insights(db: Session, user_id: int) -> List[Dict[str, Any]]:
    """Analyze spending trends over time."""
    insights = []
    
    # Weekly spending trend (last 4 weeks)
    weeks_data = []
    for i in range(4):
        week_start = datetime.now() - timedelta(weeks=i+1)
        week_end = week_start + timedelta(days=7)
        
        week_spending = db.query(func.sum(Transaction.amount)).filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == "expense",
            Transaction.transaction_date >= week_start,
            Transaction.transaction_date < week_end
        ).scalar() or Decimal('0.00')
        
        weeks_data.append(float(week_spending))
    
    if len(weeks_data) >= 3:
        # Check if spending is consistently increasing
        if weeks_data[0] > weeks_data[1] > weeks_data[2]:
            insights.append({
                'type': 'increasing_trend',
                'severity': 'warning',
                'title': "Increasing Spending Trend",
                'message': f"Your weekly spending has been increasing consistently. This week: ${weeks_data[0]:.2f}",
                'trend_data': weeks_data,
                'recommendation': "Monitor your spending more closely and identify what's driving the increase."
            })
        elif weeks_data[0] < weeks_data[1] < weeks_data[2]:
            insights.append({
                'type': 'decreasing_trend',
                'severity': 'positive',
                'title': "Decreasing Spending Trend",
                'message': f"Excellent! Your weekly spending has been decreasing. This week: ${weeks_data[0]:.2f}",
                'trend_data': weeks_data,
                'recommendation': "Keep up the good work! Consider what changes led to this positive trend."
            })
    
    return insights


def get_savings_insights(db: Session, user_id: int) -> List[Dict[str, Any]]:
    """Generate insights about savings and income."""
    insights = []
    
    current_month = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    # Current month income and expenses
    income = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "income",
        Transaction.transaction_date >= current_month
    ).scalar() or Decimal('0.00')
    
    expenses = db.query(func.sum(Transaction.amount)).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.transaction_date >= current_month
    ).scalar() or Decimal('0.00')
    
    if income > 0:
        savings_rate = float((income - expenses) / income * 100)
        
        if savings_rate < 10:
            insights.append({
                'type': 'low_savings',
                'severity': 'warning',
                'title': "Low Savings Rate",
                'message': f"Your current savings rate is {savings_rate:.1f}%. Financial experts recommend saving at least 20%.",
                'savings_rate': savings_rate,
                'recommendation': "Look for areas where you can reduce expenses or consider ways to increase your income."
            })
        elif savings_rate > 30:
            insights.append({
                'type': 'high_savings',
                'severity': 'positive',
                'title': "Excellent Savings Rate",
                'message': f"Outstanding! You're saving {savings_rate:.1f}% of your income this month.",
                'savings_rate': savings_rate,
                'recommendation': "Consider investing some of your savings for long-term growth."
            })
        elif savings_rate >= 20:
            insights.append({
                'type': 'good_savings',
                'severity': 'positive',
                'title': "Good Savings Habits",
                'message': f"You're saving {savings_rate:.1f}% of your income, which meets recommended guidelines.",
                'savings_rate': savings_rate,
                'recommendation': "Maintain this healthy savings rate and consider setting specific financial goals."
            })
    
    return insights


def get_personalized_recommendations(db: Session, user_id: int) -> List[Dict[str, Any]]:
    """Generate personalized recommendations based on user's financial behavior."""
    recommendations = []
    
    # Analyze spending frequency and amounts
    frequent_small_purchases = db.query(
        Category.name,
        func.count(Transaction.id).label('transaction_count'),
        func.avg(Transaction.amount).label('avg_amount'),
        func.sum(Transaction.amount).label('total_amount')
    ).join(
        Transaction, Transaction.category_id == Category.id
    ).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.transaction_date >= datetime.now() - timedelta(days=30),
        Transaction.amount < 20  # Small purchases under $20
    ).group_by(Category.name).having(func.count(Transaction.id) > 10).all()
    
    for category in frequent_small_purchases:
        recommendations.append({
            'type': 'small_purchase_optimization',
            'priority': 'medium',
            'title': f"Optimize {category.name} Spending",
            'message': f"You made {category.transaction_count} small {category.name} purchases totaling ${category.total_amount:.2f} last month.",
            'impact_estimate': f"Could save ~${category.total_amount * 0.2:.2f}/month",
            'actions': [
                f"Consider bulk purchasing for {category.name}",
                "Set a weekly budget for small purchases",
                "Use a spending app to track these transactions"
            ]
        })
    
    # Check for subscription optimization opportunities
    recurring_transactions = db.query(Transaction).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.is_recurring == True,
        Transaction.amount > 10
    ).all()
    
    if len(recurring_transactions) > 5:
        total_subscriptions = sum(t.amount for t in recurring_transactions)
        recommendations.append({
            'type': 'subscription_audit',
            'priority': 'high',
            'title': "Review Recurring Subscriptions",
            'message': f"You have {len(recurring_transactions)} recurring subscriptions totaling ${total_subscriptions:.2f}/month.",
            'impact_estimate': f"Could save ~${total_subscriptions * 0.15:.2f}/month",
            'actions': [
                "Cancel unused subscriptions",
                "Look for annual payment discounts",
                "Consider sharing family plans",
                "Review subscription necessity quarterly"
            ]
        })
    
    # Emergency fund recommendation
    last_three_months_expenses = db.query(func.avg(func.sum(Transaction.amount))).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.transaction_date >= datetime.now() - timedelta(days=90)
    ).group_by(
        extract('year', Transaction.transaction_date),
        extract('month', Transaction.transaction_date)
    ).scalar() or Decimal('0.00')
    
    if last_three_months_expenses > 0:
        emergency_fund_target = last_three_months_expenses * 6  # 6 months of expenses
        
        recommendations.append({
            'type': 'emergency_fund',
            'priority': 'high',
            'title': "Build Emergency Fund",
            'message': f"Based on your average monthly expenses of ${last_three_months_expenses:.2f}, you should have an emergency fund of ${emergency_fund_target:.2f}.",
            'target_amount': float(emergency_fund_target),
            'monthly_expenses': float(last_three_months_expenses),
            'actions': [
                "Set up automatic transfers to savings",
                "Start with a goal of 3 months of expenses",
                "Keep emergency fund in a high-yield savings account",
                "Gradually build up to 6 months of expenses"
            ]
        })
    
    return recommendations


def detect_unusual_spending(db: Session, user_id: int) -> List[Dict[str, Any]]:
    """Detect transactions that are unusually high for their categories."""
    unusual_transactions = []
    
    # Get category averages for the last 90 days
    ninety_days_ago = datetime.now() - timedelta(days=90)
    
    category_stats = db.query(
        Category.id,
        Category.name,
        func.avg(Transaction.amount).label('avg_amount'),
        func.stddev(Transaction.amount).label('std_amount')
    ).join(
        Transaction, Transaction.category_id == Category.id
    ).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_type == "expense",
        Transaction.transaction_date >= ninety_days_ago
    ).group_by(Category.id, Category.name).having(func.count(Transaction.id) >= 5).all()
    
    # Find transactions that are significantly higher than average
    for category_stat in category_stats:
        if category_stat.std_amount and category_stat.avg_amount:
            threshold = category_stat.avg_amount + (2 * category_stat.std_amount)  # 2 standard deviations
            
            unusual_txns = db.query(Transaction).filter(
                Transaction.user_id == user_id,
                Transaction.category_id == category_stat.id,
                Transaction.amount > threshold,
                Transaction.transaction_date >= datetime.now() - timedelta(days=30)  # Last 30 days
            ).limit(5).all()
            
            for txn in unusual_txns:
                unusual_transactions.append({
                    'transaction_id': txn.id,
                    'amount': float(txn.amount),
                    'description': txn.description,
                    'date': txn.transaction_date.isoformat(),
                    'category': category_stat.name,
                    'avg_amount': float(category_stat.avg_amount),
                    'deviation_factor': float(txn.amount / category_stat.avg_amount)
                })
    
    return sorted(unusual_transactions, key=lambda x: x['deviation_factor'], reverse=True)