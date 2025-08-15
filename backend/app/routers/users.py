from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..models.user import User
from ..schemas.user import UserResponse, UserUpdate
from .auth import get_current_active_user

router = APIRouter()


@router.get("/profile", response_model=UserResponse)
async def get_user_profile(current_user: User = Depends(get_current_active_user)):
    """Get current user's profile information."""
    return current_user


@router.put("/profile", response_model=UserResponse)
async def update_user_profile(
    user_update: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update current user's profile information."""
    update_data = user_update.dict(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(current_user, field, value)
    
    db.commit()
    db.refresh(current_user)
    
    return current_user


@router.delete("/profile")
async def delete_user_account(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete current user's account and all associated data."""
    # Soft delete - deactivate account instead of hard delete for audit trail
    current_user.is_active = False
    current_user.email = f"deleted_{current_user.id}_{current_user.email}"
    current_user.username = f"deleted_{current_user.id}_{current_user.username}"
    
    db.commit()
    
    return {"message": "Account deactivated successfully"}


@router.get("/stats")
async def get_user_stats(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get user's financial statistics."""
    from ..services.stats_service import get_user_statistics
    
    stats = get_user_statistics(db, current_user.id)
    return stats