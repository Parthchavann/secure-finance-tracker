from typing import List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc

from ..database import get_db
from ..models.user import User
from ..models.transaction import Transaction
from ..models.category import Category
from ..schemas.transaction import TransactionCreate, TransactionUpdate, TransactionResponse
from .auth import get_current_active_user

router = APIRouter()


@router.get("/", response_model=List[TransactionResponse])
async def get_transactions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    category_id: Optional[int] = None,
    transaction_type: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    search: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get user's transactions with filtering and pagination."""
    query = db.query(Transaction).filter(Transaction.user_id == current_user.id)
    
    # Apply filters
    if category_id:
        query = query.filter(Transaction.category_id == category_id)
    
    if transaction_type:
        query = query.filter(Transaction.transaction_type == transaction_type)
    
    if start_date:
        query = query.filter(Transaction.transaction_date >= start_date)
    
    if end_date:
        query = query.filter(Transaction.transaction_date <= end_date)
    
    if search:
        search_filter = or_(
            Transaction.description.ilike(f"%{search}%"),
            Transaction.merchant.ilike(f"%{search}%"),
            Transaction.notes.ilike(f"%{search}%")
        )
        query = query.filter(search_filter)
    
    # Get total count for pagination info
    total = query.count()
    
    # Apply pagination and ordering
    transactions = query.order_by(desc(Transaction.transaction_date), desc(Transaction.id))\
                       .offset(skip)\
                       .limit(limit)\
                       .all()
    
    # Add category information to response
    result = []
    for transaction in transactions:
        transaction_dict = TransactionResponse.from_orm(transaction).dict()
        transaction_dict['category'] = {
            'id': transaction.category.id,
            'name': transaction.category.name,
            'color': transaction.category.color,
            'icon': transaction.category.icon,
            'category_type': transaction.category.category_type
        }
        result.append(TransactionResponse(**transaction_dict))
    
    return result


@router.post("/", response_model=TransactionResponse)
async def create_transaction(
    transaction_data: TransactionCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create a new transaction."""
    # Verify category belongs to user
    category = db.query(Category).filter(
        Category.id == transaction_data.category_id,
        Category.user_id == current_user.id
    ).first()
    
    if not category:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid category ID"
        )
    
    db_transaction = Transaction(
        **transaction_data.dict(),
        user_id=current_user.id,
        import_source="manual"
    )
    
    db.add(db_transaction)
    db.commit()
    db.refresh(db_transaction)
    
    # Check budget alerts after creating transaction
    from ..services.budget_service import check_budget_alerts
    check_budget_alerts(db, current_user.id, category.id)
    
    # Add category info to response
    result = TransactionResponse.from_orm(db_transaction)
    result.category = {
        'id': category.id,
        'name': category.name,
        'color': category.color,
        'icon': category.icon,
        'category_type': category.category_type
    }
    
    return result


@router.get("/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(
    transaction_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get a specific transaction."""
    transaction = db.query(Transaction).filter(
        Transaction.id == transaction_id,
        Transaction.user_id == current_user.id
    ).first()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    # Add category info to response
    result = TransactionResponse.from_orm(transaction)
    result.category = {
        'id': transaction.category.id,
        'name': transaction.category.name,
        'color': transaction.category.color,
        'icon': transaction.category.icon,
        'category_type': transaction.category.category_type
    }
    
    return result


@router.put("/{transaction_id}", response_model=TransactionResponse)
async def update_transaction(
    transaction_id: int,
    transaction_update: TransactionUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update a transaction."""
    transaction = db.query(Transaction).filter(
        Transaction.id == transaction_id,
        Transaction.user_id == current_user.id
    ).first()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    # Verify new category if provided
    if transaction_update.category_id:
        category = db.query(Category).filter(
            Category.id == transaction_update.category_id,
            Category.user_id == current_user.id
        ).first()
        
        if not category:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid category ID"
            )
    
    update_data = transaction_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(transaction, field, value)
    
    db.commit()
    db.refresh(transaction)
    
    # Check budget alerts after updating transaction
    from ..services.budget_service import check_budget_alerts
    check_budget_alerts(db, current_user.id, transaction.category_id)
    
    # Add category info to response
    result = TransactionResponse.from_orm(transaction)
    result.category = {
        'id': transaction.category.id,
        'name': transaction.category.name,
        'color': transaction.category.color,
        'icon': transaction.category.icon,
        'category_type': transaction.category.category_type
    }
    
    return result


@router.delete("/{transaction_id}")
async def delete_transaction(
    transaction_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete a transaction."""
    transaction = db.query(Transaction).filter(
        Transaction.id == transaction_id,
        Transaction.user_id == current_user.id
    ).first()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    category_id = transaction.category_id
    db.delete(transaction)
    db.commit()
    
    # Check budget alerts after deleting transaction
    from ..services.budget_service import check_budget_alerts
    check_budget_alerts(db, current_user.id, category_id)
    
    return {"message": "Transaction deleted successfully"}


@router.get("/summary/monthly")
async def get_monthly_summary(
    year: int = Query(...),
    month: int = Query(..., ge=1, le=12),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get monthly transaction summary."""
    from ..services.transaction_service import get_monthly_summary
    
    summary = get_monthly_summary(db, current_user.id, year, month)
    return summary


@router.get("/summary/category")
async def get_category_summary(
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get transaction summary by category for a date range."""
    from ..services.transaction_service import get_category_summary
    
    summary = get_category_summary(db, current_user.id, start_date, end_date)
    return summary