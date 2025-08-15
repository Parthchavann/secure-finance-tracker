from typing import Optional
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, validator


class BudgetBase(BaseModel):
    name: str
    amount: Decimal
    period_type: str = "monthly"
    start_date: datetime
    end_date: datetime
    category_id: Optional[int] = None
    alert_threshold_1: Decimal = Decimal("75.0")
    alert_threshold_2: Decimal = Decimal("90.0")
    alert_threshold_3: Decimal = Decimal("100.0")
    is_active: bool = True
    is_recurring: bool = True
    
    @validator('amount')
    def validate_amount(cls, v):
        if v <= 0:
            raise ValueError('Budget amount must be greater than zero')
        if v > 999999.99:
            raise ValueError('Budget amount cannot exceed 999,999.99')
        return v
    
    @validator('period_type')
    def validate_period_type(cls, v):
        allowed_types = ['weekly', 'monthly', 'yearly']
        if v not in allowed_types:
            raise ValueError(f'Period type must be one of: {allowed_types}')
        return v
    
    @validator('alert_threshold_1', 'alert_threshold_2', 'alert_threshold_3')
    def validate_alert_thresholds(cls, v):
        if v < 0 or v > 200:
            raise ValueError('Alert thresholds must be between 0 and 200 percent')
        return v
    
    @validator('end_date')
    def validate_end_date(cls, v, values):
        if 'start_date' in values and v <= values['start_date']:
            raise ValueError('End date must be after start date')
        return v


class BudgetCreate(BudgetBase):
    pass


class BudgetUpdate(BaseModel):
    name: Optional[str] = None
    amount: Optional[Decimal] = None
    alert_threshold_1: Optional[Decimal] = None
    alert_threshold_2: Optional[Decimal] = None
    alert_threshold_3: Optional[Decimal] = None
    is_active: Optional[bool] = None
    is_recurring: Optional[bool] = None
    
    @validator('amount')
    def validate_amount(cls, v):
        if v is not None:
            if v <= 0:
                raise ValueError('Budget amount must be greater than zero')
            if v > 999999.99:
                raise ValueError('Budget amount cannot exceed 999,999.99')
        return v


class BudgetResponse(BudgetBase):
    id: int
    user_id: int
    alert_1_sent: bool
    alert_2_sent: bool
    alert_3_sent: bool
    created_at: datetime
    updated_at: datetime
    category: Optional[dict] = None  # Category information if not None
    spent_amount: Optional[Decimal] = None  # Calculated field
    remaining_amount: Optional[Decimal] = None  # Calculated field
    percentage_used: Optional[Decimal] = None  # Calculated field
    
    class Config:
        from_attributes = True