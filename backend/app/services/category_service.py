from sqlalchemy.orm import Session
from ..models.category import Category


def create_default_categories(db: Session, user_id: int):
    """Create default categories for a new user."""
    default_categories = [
        # Expense categories
        {"name": "Food & Dining", "category_type": "expense", "color": "#FF6B6B", "icon": "🍽️", "is_system": True},
        {"name": "Shopping", "category_type": "expense", "color": "#4ECDC4", "icon": "🛍️", "is_system": True},
        {"name": "Transportation", "category_type": "expense", "color": "#45B7D1", "icon": "🚗", "is_system": True},
        {"name": "Entertainment", "category_type": "expense", "color": "#96CEB4", "icon": "🎬", "is_system": True},
        {"name": "Bills & Utilities", "category_type": "expense", "color": "#FFEAA7", "icon": "💡", "is_system": True},
        {"name": "Healthcare", "category_type": "expense", "color": "#FD79A8", "icon": "🏥", "is_system": True},
        {"name": "Education", "category_type": "expense", "color": "#A29BFE", "icon": "📚", "is_system": True},
        {"name": "Travel", "category_type": "expense", "color": "#74B9FF", "icon": "✈️", "is_system": True},
        {"name": "Personal Care", "category_type": "expense", "color": "#E17055", "icon": "💄", "is_system": True},
        {"name": "Other Expenses", "category_type": "expense", "color": "#636E72", "icon": "📦", "is_system": True},
        
        # Income categories
        {"name": "Salary", "category_type": "income", "color": "#00B894", "icon": "💰", "is_system": True},
        {"name": "Freelance", "category_type": "income", "color": "#00CEC9", "icon": "💻", "is_system": True},
        {"name": "Investment", "category_type": "income", "color": "#FDCB6E", "icon": "📈", "is_system": True},
        {"name": "Gift", "category_type": "income", "color": "#E84393", "icon": "🎁", "is_system": True},
        {"name": "Other Income", "category_type": "income", "color": "#6C5CE7", "icon": "💎", "is_system": True},
        
        # Transfer categories
        {"name": "Savings", "category_type": "transfer", "color": "#A29BFE", "icon": "🏦", "is_system": True},
        {"name": "Investment Transfer", "category_type": "transfer", "color": "#FD79A8", "icon": "📊", "is_system": True},
    ]
    
    for category_data in default_categories:
        category = Category(
            user_id=user_id,
            **category_data
        )
        db.add(category)
    
    db.commit()