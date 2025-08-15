from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.user import User
from ..models.budget import Budget
from ..models.category import Category
from ..schemas.budget import BudgetCreate, BudgetUpdate, BudgetResponse
from .auth import get_current_active_user

router = APIRouter()


@router.get("/", response_model=List[BudgetResponse])
async def get_budgets(
    is_active: bool = True,
    category_id: Optional[int] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get user's budgets with optional filtering."""
    query = db.query(Budget).filter(Budget.user_id == current_user.id)
    
    if is_active is not None:
        query = query.filter(Budget.is_active == is_active)
    
    if category_id:
        query = query.filter(Budget.category_id == category_id)
    
    budgets = query.order_by(Budget.start_date.desc()).all()
    
    # Add calculated fields and category info
    from ..services.budget_service import calculate_budget_usage
    result = []
    
    for budget in budgets:
        budget_dict = BudgetResponse.from_orm(budget).dict()
        
        # Add category information if exists
        if budget.category:
            budget_dict['category'] = {
                'id': budget.category.id,
                'name': budget.category.name,
                'color': budget.category.color,
                'icon': budget.category.icon,
                'category_type': budget.category.category_type
            }
        
        # Calculate usage
        usage = calculate_budget_usage(db, budget.id)
        budget_dict.update(usage)
        
        result.append(BudgetResponse(**budget_dict))
    
    return result


@router.post("/", response_model=BudgetResponse)
async def create_budget(
    budget_data: BudgetCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create a new budget."""
    # Verify category belongs to user if category_id is provided
    if budget_data.category_id:
        category = db.query(Category).filter(
            Category.id == budget_data.category_id,
            Category.user_id == current_user.id
        ).first()
        
        if not category:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid category ID"
            )
    
    # Check for overlapping budgets
    overlapping_budget = db.query(Budget).filter(
        Budget.user_id == current_user.id,
        Budget.category_id == budget_data.category_id,
        Budget.is_active == True,
        Budget.start_date <= budget_data.end_date,
        Budget.end_date >= budget_data.start_date
    ).first()
    
    if overlapping_budget:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A budget for this category already exists in the specified date range"
        )
    
    db_budget = Budget(
        **budget_data.dict(),
        user_id=current_user.id
    )
    
    db.add(db_budget)
    db.commit()
    db.refresh(db_budget)
    
    # Add category info and calculate usage
    result = BudgetResponse.from_orm(db_budget)
    if db_budget.category:
        result.category = {
            'id': db_budget.category.id,
            'name': db_budget.category.name,
            'color': db_budget.category.color,
            'icon': db_budget.category.icon,
            'category_type': db_budget.category.category_type
        }
    
    from ..services.budget_service import calculate_budget_usage
    usage = calculate_budget_usage(db, db_budget.id)
    for key, value in usage.items():
        setattr(result, key, value)
    
    return result


@router.get("/{budget_id}", response_model=BudgetResponse)
async def get_budget(
    budget_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get a specific budget."""
    budget = db.query(Budget).filter(
        Budget.id == budget_id,
        Budget.user_id == current_user.id
    ).first()
    
    if not budget:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget not found"
        )
    
    result = BudgetResponse.from_orm(budget)
    
    # Add category information if exists
    if budget.category:
        result.category = {
            'id': budget.category.id,
            'name': budget.category.name,
            'color': budget.category.color,
            'icon': budget.category.icon,
            'category_type': budget.category.category_type
        }
    
    # Calculate usage
    from ..services.budget_service import calculate_budget_usage
    usage = calculate_budget_usage(db, budget.id)
    for key, value in usage.items():
        setattr(result, key, value)
    
    return result


@router.put("/{budget_id}", response_model=BudgetResponse)
async def update_budget(
    budget_id: int,
    budget_update: BudgetUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update a budget."""
    budget = db.query(Budget).filter(
        Budget.id == budget_id,
        Budget.user_id == current_user.id
    ).first()
    
    if not budget:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget not found"
        )
    
    update_data = budget_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(budget, field, value)
    
    # Reset alert flags if amount changed
    if 'amount' in update_data:
        budget.alert_1_sent = False
        budget.alert_2_sent = False
        budget.alert_3_sent = False
    
    db.commit()
    db.refresh(budget)
    
    # Check budget alerts after updating
    from ..services.budget_service import check_budget_alerts
    if budget.category_id:
        check_budget_alerts(db, current_user.id, budget.category_id)
    
    result = BudgetResponse.from_orm(budget)
    
    # Add category information if exists
    if budget.category:
        result.category = {
            'id': budget.category.id,
            'name': budget.category.name,
            'color': budget.category.color,
            'icon': budget.category.icon,
            'category_type': budget.category.category_type
        }
    
    # Calculate usage
    from ..services.budget_service import calculate_budget_usage
    usage = calculate_budget_usage(db, budget.id)
    for key, value in usage.items():
        setattr(result, key, value)
    
    return result


@router.delete("/{budget_id}")
async def delete_budget(
    budget_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete a budget."""
    budget = db.query(Budget).filter(
        Budget.id == budget_id,
        Budget.user_id == current_user.id
    ).first()
    
    if not budget:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget not found"
        )
    
    db.delete(budget)
    db.commit()
    
    return {"message": "Budget deleted successfully"}


@router.get("/current/status")
async def get_current_budget_status(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get current budget status for all active budgets."""
    from ..services.budget_service import get_current_budget_status
    
    status = get_current_budget_status(db, current_user.id)
    return status