from typing import Optional
from datetime import datetime
from pydantic import BaseModel, validator


class CategoryBase(BaseModel):
    name: str
    description: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None
    category_type: str = "expense"
    is_active: bool = True
    
    @validator('category_type')
    def validate_category_type(cls, v):
        allowed_types = ['expense', 'income', 'transfer']
        if v not in allowed_types:
            raise ValueError(f'Category type must be one of: {allowed_types}')
        return v
    
    @validator('color')
    def validate_color(cls, v):
        if v and not v.startswith('#'):
            raise ValueError('Color must be a valid hex color code starting with #')
        if v and len(v) != 7:
            raise ValueError('Color must be a valid 6-digit hex color code')
        return v


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None
    is_active: Optional[bool] = None
    
    @validator('color')
    def validate_color(cls, v):
        if v and not v.startswith('#'):
            raise ValueError('Color must be a valid hex color code starting with #')
        if v and len(v) != 7:
            raise ValueError('Color must be a valid 6-digit hex color code')
        return v


class CategoryResponse(CategoryBase):
    id: int
    user_id: int
    is_system: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True