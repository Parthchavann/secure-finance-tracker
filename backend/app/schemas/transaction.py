from typing import Optional
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, validator


class TransactionBase(BaseModel):
    amount: Decimal
    description: str
    notes: Optional[str] = None
    transaction_date: datetime
    transaction_type: str = "expense"
    payment_method: Optional[str] = None
    merchant: Optional[str] = None
    location: Optional[str] = None
    category_id: int
    
    @validator('amount')
    def validate_amount(cls, v):
        if v <= 0:
            raise ValueError('Amount must be greater than zero')
        if v > 999999.99:
            raise ValueError('Amount cannot exceed 999,999.99')
        return v
    
    @validator('transaction_type')
    def validate_transaction_type(cls, v):
        allowed_types = ['expense', 'income', 'transfer']
        if v not in allowed_types:
            raise ValueError(f'Transaction type must be one of: {allowed_types}')
        return v
    
    @validator('description')
    def validate_description(cls, v):
        if len(v.strip()) < 2:
            raise ValueError('Description must be at least 2 characters long')
        return v.strip()


class TransactionCreate(TransactionBase):
    pass


class TransactionUpdate(BaseModel):
    amount: Optional[Decimal] = None
    description: Optional[str] = None
    notes: Optional[str] = None
    transaction_date: Optional[datetime] = None
    payment_method: Optional[str] = None
    merchant: Optional[str] = None
    location: Optional[str] = None
    category_id: Optional[int] = None
    is_reconciled: Optional[bool] = None
    
    @validator('amount')
    def validate_amount(cls, v):
        if v is not None:
            if v <= 0:
                raise ValueError('Amount must be greater than zero')
            if v > 999999.99:
                raise ValueError('Amount cannot exceed 999,999.99')
        return v
    
    @validator('description')
    def validate_description(cls, v):
        if v is not None and len(v.strip()) < 2:
            raise ValueError('Description must be at least 2 characters long')
        return v.strip() if v else v


class TransactionResponse(TransactionBase):
    id: int
    user_id: int
    import_source: Optional[str] = None
    external_id: Optional[str] = None
    is_reconciled: bool
    is_recurring: bool
    parent_transaction_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    category: dict  # Category information
    
    class Config:
        from_attributes = True