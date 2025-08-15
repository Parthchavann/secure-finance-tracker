from sqlalchemy import Column, Integer, String, Numeric, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from decimal import Decimal
from ..database import Base


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    
    # Transaction details
    amount = Column(Numeric(precision=10, scale=2), nullable=False)
    description = Column(String(500), nullable=False)
    notes = Column(Text, nullable=True)
    
    # Transaction date (user can set different from created_at)
    transaction_date = Column(DateTime(timezone=True), nullable=False)
    
    # Transaction type: 'expense', 'income', 'transfer'
    transaction_type = Column(String(20), default="expense", nullable=False)
    
    # Payment method
    payment_method = Column(String(50), nullable=True)  # cash, card, bank_transfer, etc.
    
    # Location/merchant
    merchant = Column(String(200), nullable=True)
    location = Column(String(500), nullable=True)
    
    # Relationships
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    user = relationship("User", back_populates="transactions")
    
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    category = relationship("Category", back_populates="transactions")
    
    # Import tracking
    import_source = Column(String(100), nullable=True)  # 'csv', 'api', 'manual'
    external_id = Column(String(200), nullable=True)  # Bank transaction ID
    
    # Verification and reconciliation
    is_reconciled = Column(Boolean, default=False)
    is_recurring = Column(Boolean, default=False)
    parent_transaction_id = Column(Integer, ForeignKey("transactions.id"), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Self-referential relationship for recurring transactions
    child_transactions = relationship("Transaction", remote_side=[id])

    def __repr__(self):
        return f"<Transaction(id={self.id}, amount={self.amount}, description={self.description})>"