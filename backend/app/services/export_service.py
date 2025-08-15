import csv
import io
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from ..models.transaction import Transaction
from ..models.category import Category


def export_transactions_csv(
    db: Session,
    user_id: int,
    start_date: datetime,
    end_date: datetime,
    category_id: Optional[int] = None,
    transaction_type: Optional[str] = None
) -> str:
    """Export transactions to CSV format."""
    
    # Build query
    query = db.query(Transaction, Category).join(
        Category, Transaction.category_id == Category.id
    ).filter(
        Transaction.user_id == user_id,
        Transaction.transaction_date >= start_date,
        Transaction.transaction_date <= end_date
    )
    
    if category_id:
        query = query.filter(Transaction.category_id == category_id)
    
    if transaction_type:
        query = query.filter(Transaction.transaction_type == transaction_type)
    
    transactions = query.order_by(Transaction.transaction_date.desc()).all()
    
    # Create CSV content
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        'Date',
        'Description',
        'Amount',
        'Type',
        'Category',
        'Payment Method',
        'Merchant',
        'Location',
        'Notes',
        'Reconciled'
    ])
    
    # Write transaction data
    for transaction, category in transactions:
        writer.writerow([
            transaction.transaction_date.strftime('%Y-%m-%d'),
            transaction.description,
            str(transaction.amount),
            transaction.transaction_type,
            category.name,
            transaction.payment_method or '',
            transaction.merchant or '',
            transaction.location or '',
            transaction.notes or '',
            'Yes' if transaction.is_reconciled else 'No'
        ])
    
    return output.getvalue()


def export_budgets_csv(db: Session, user_id: int) -> str:
    """Export budgets to CSV format."""
    from ..models.budget import Budget
    from .budget_service import calculate_budget_usage
    
    budgets = db.query(Budget).filter(Budget.user_id == user_id).all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        'Name',
        'Amount',
        'Period Type',
        'Start Date',
        'End Date',
        'Category',
        'Spent Amount',
        'Remaining Amount',
        'Percentage Used',
        'Status'
    ])
    
    # Write budget data
    for budget in budgets:
        usage = calculate_budget_usage(db, budget.id)
        
        writer.writerow([
            budget.name,
            str(budget.amount),
            budget.period_type,
            budget.start_date.strftime('%Y-%m-%d'),
            budget.end_date.strftime('%Y-%m-%d'),
            budget.category.name if budget.category else 'Overall Budget',
            str(usage.get('spent_amount', 0)),
            str(usage.get('remaining_amount', 0)),
            str(usage.get('percentage_used', 0)),
            'Active' if budget.is_active else 'Inactive'
        ])
    
    return output.getvalue()


def export_financial_report_csv(db: Session, user_id: int, year: int, month: int) -> str:
    """Export comprehensive financial report for a month."""
    from .transaction_service import get_monthly_summary, get_category_summary
    from datetime import datetime, timedelta
    
    start_date = datetime(year, month, 1)
    if month == 12:
        end_date = datetime(year + 1, 1, 1)
    else:
        end_date = datetime(year, month + 1, 1)
    end_date = end_date - timedelta(days=1)
    
    monthly_summary = get_monthly_summary(db, user_id, year, month)
    category_summary = get_category_summary(db, user_id, start_date, end_date)
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write summary section
    writer.writerow(['MONTHLY FINANCIAL REPORT'])
    writer.writerow([f'Period: {year}-{month:02d}'])
    writer.writerow([''])
    
    writer.writerow(['SUMMARY'])
    writer.writerow(['Total Income', str(monthly_summary['total_income'])])
    writer.writerow(['Total Expenses', str(monthly_summary['total_expenses'])])
    writer.writerow(['Net Income', str(monthly_summary['net_income'])])
    writer.writerow([''])
    
    # Write category breakdown
    writer.writerow(['CATEGORY BREAKDOWN'])
    writer.writerow(['Category', 'Amount', 'Transactions', 'Percentage'])
    
    for category in category_summary:
        writer.writerow([
            category['category_name'],
            str(category['total_amount']),
            str(category['transaction_count']),
            f"{category['percentage']}%"
        ])
    
    return output.getvalue()