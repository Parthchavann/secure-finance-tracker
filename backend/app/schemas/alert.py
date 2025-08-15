from typing import Optional
from datetime import datetime
from pydantic import BaseModel


class AlertResponse(BaseModel):
    id: int
    title: str
    message: str
    alert_type: str
    severity: str
    alert_data: Optional[str] = None
    user_id: int
    budget_id: Optional[int] = None
    transaction_id: Optional[int] = None
    is_read: bool
    is_sent_email: bool
    is_sent_sms: bool
    email_sent_at: Optional[datetime] = None
    sms_sent_at: Optional[datetime] = None
    read_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True