from sqlalchemy import Column, Integer, String, Numeric, DateTime, ForeignKey, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from ..database import Base


class Budget(Base):
    __tablename__ = "budgets"

    id = Column(Integer, primary_key=True, index=True)
    
    # Budget details
    name = Column(String(200), nullable=False)
    amount = Column(Numeric(precision=10, scale=2), nullable=False)
    
    # Budget period: 'weekly', 'monthly', 'yearly'
    period_type = Column(String(20), default="monthly", nullable=False)
    
    # Date range
    start_date = Column(DateTime(timezone=True), nullable=False)
    end_date = Column(DateTime(timezone=True), nullable=False)
    
    # Alert thresholds (percentage of budget)
    alert_threshold_1 = Column(Numeric(precision=5, scale=2), default=75.0)  # 75%
    alert_threshold_2 = Column(Numeric(precision=5, scale=2), default=90.0)  # 90%
    alert_threshold_3 = Column(Numeric(precision=5, scale=2), default=100.0)  # 100%
    
    # Alert status tracking
    alert_1_sent = Column(Boolean, default=False)
    alert_2_sent = Column(Boolean, default=False)
    alert_3_sent = Column(Boolean, default=False)
    
    # Relationships
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    user = relationship("User", back_populates="budgets")
    
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)  # Null for overall budget
    category = relationship("Category", back_populates="budgets")
    
    # Status
    is_active = Column(Boolean, default=True)
    is_recurring = Column(Boolean, default=True)  # Auto-create next period budget
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<Budget(id={self.id}, name={self.name}, amount={self.amount})>"