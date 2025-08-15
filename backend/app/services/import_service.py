import csv
import io
import pandas as pd
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from ..models.transaction import Transaction
from ..models.category import Category
from ..models.user import User


class ImportError(Exception):
    """Custom exception for import errors."""
    pass


def validate_csv_headers(headers: List[str]) -> Dict[str, int]:
    """Validate and map CSV headers to expected columns."""
    required_fields = ['date', 'description', 'amount']
    optional_fields = ['type', 'category', 'payment_method', 'merchant', 'location', 'notes']
    
    header_map = {}
    headers_lower = [h.lower().strip() for h in headers]
    
    # Map common variations of required fields
    field_variations = {
        'date': ['date', 'transaction_date', 'transaction date', 'posting_date', 'posting date'],
        'description': ['description', 'memo', 'details', 'transaction_description', 'payee'],
        'amount': ['amount', 'transaction_amount', 'debit', 'credit', 'value']
    }
    
    # Find required fields
    for field, variations in field_variations.items():
        found = False
        for i, header in enumerate(headers_lower):
            if header in variations:
                header_map[field] = i
                found = True
                break
        
        if not found and field in required_fields:
            raise ImportError(f"Required column '{field}' not found. Expected one of: {', '.join(variations)}")
    
    # Map optional fields
    optional_variations = {
        'type': ['type', 'transaction_type', 'transaction type', 'debit_credit'],
        'category': ['category', 'category_name', 'category name'],
        'payment_method': ['payment_method', 'payment method', 'account'],
        'merchant': ['merchant', 'payee', 'vendor'],
        'location': ['location', 'address'],
        'notes': ['notes', 'memo', 'description2', 'additional_info']
    }
    
    for field, variations in optional_variations.items():
        for i, header in enumerate(headers_lower):
            if header in variations:
                header_map[field] = i
                break
    
    return header_map


def parse_date(date_str: str) -> datetime:
    """Parse date string in various formats."""
    date_formats = [
        '%Y-%m-%d',
        '%m/%d/%Y',
        '%m/%d/%y',
        '%d/%m/%Y',
        '%d/%m/%y',
        '%Y/%m/%d',
        '%d-%m-%Y',
        '%d-%m-%y',
        '%m-%d-%Y',
        '%m-%d-%y'
    ]
    
    for fmt in date_formats:
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except ValueError:
            continue
    
    raise ValueError(f"Unable to parse date: {date_str}")


def parse_amount(amount_str: str) -> Decimal:
    """Parse amount string and convert to Decimal."""
    if not amount_str or amount_str.strip() == '':
        raise ValueError("Amount cannot be empty")
    
    # Clean the amount string
    amount_clean = amount_str.strip().replace(',', '').replace('$', '').replace('€', '').replace('£', '')
    
    # Handle parentheses for negative amounts
    if amount_clean.startswith('(') and amount_clean.endswith(')'):
        amount_clean = '-' + amount_clean[1:-1]
    
    try:
        return Decimal(amount_clean)
    except InvalidOperation:
        raise ValueError(f"Invalid amount format: {amount_str}")


def determine_transaction_type(amount: Decimal, type_hint: Optional[str] = None) -> str:
    """Determine transaction type based on amount and hints."""
    if type_hint:
        type_hint_lower = type_hint.lower().strip()
        if 'income' in type_hint_lower or 'credit' in type_hint_lower or 'deposit' in type_hint_lower:
            return 'income'
        elif 'expense' in type_hint_lower or 'debit' in type_hint_lower or 'withdrawal' in type_hint_lower:
            return 'expense'
        elif 'transfer' in type_hint_lower:
            return 'transfer'
    
    # Default: positive amounts are income, negative are expenses
    return 'income' if amount > 0 else 'expense'


def find_or_create_category(db: Session, user_id: int, category_name: str, transaction_type: str) -> Category:
    """Find existing category or create a new one."""
    if not category_name or category_name.strip() == '':
        category_name = 'Other'
    
    category_name = category_name.strip()
    
    # Try to find existing category
    category = db.query(Category).filter(
        Category.user_id == user_id,
        Category.name == category_name,
        Category.category_type == transaction_type
    ).first()
    
    if not category:
        # Create new category
        category = Category(
            user_id=user_id,
            name=category_name,
            category_type=transaction_type,
            color='#6B7280',  # Default gray color
            icon='📦'  # Default icon
        )
        db.add(category)
        db.flush()  # Get the ID without committing
    
    return category


def import_csv_transactions(
    db: Session,
    user_id: int,
    csv_content: str,
    skip_duplicates: bool = True
) -> Dict[str, Any]:
    """Import transactions from CSV content."""
    
    try:
        # Parse CSV content
        csv_reader = csv.reader(io.StringIO(csv_content))
        rows = list(csv_reader)
        
        if len(rows) < 2:
            raise ImportError("CSV file must contain at least a header row and one data row")
        
        headers = rows[0]
        data_rows = rows[1:]
        
        # Validate and map headers
        header_map = validate_csv_headers(headers)
        
        imported_transactions = []
        errors = []
        skipped_duplicates = 0
        
        for row_num, row in enumerate(data_rows, start=2):  # Start at 2 for header
            try:
                if len(row) != len(headers):
                    errors.append(f"Row {row_num}: Column count mismatch")
                    continue
                
                # Extract required fields
                date_str = row[header_map['date']]
                description = row[header_map['description']].strip()
                amount_str = row[header_map['amount']]
                
                # Parse date
                transaction_date = parse_date(date_str)
                
                # Parse amount
                raw_amount = parse_amount(amount_str)
                amount = abs(raw_amount)  # Store as positive value
                
                # Determine transaction type
                type_hint = row[header_map['type']] if 'type' in header_map else None
                transaction_type = determine_transaction_type(raw_amount, type_hint)
                
                # Get category
                category_name = row[header_map['category']] if 'category' in header_map else 'Other'
                category = find_or_create_category(db, user_id, category_name, transaction_type)
                
                # Check for duplicates if requested
                if skip_duplicates:
                    existing = db.query(Transaction).filter(
                        Transaction.user_id == user_id,
                        Transaction.amount == amount,
                        Transaction.description == description,
                        Transaction.transaction_date == transaction_date
                    ).first()
                    
                    if existing:
                        skipped_duplicates += 1
                        continue
                
                # Create transaction
                transaction = Transaction(
                    user_id=user_id,
                    amount=amount,
                    description=description,
                    transaction_date=transaction_date,
                    transaction_type=transaction_type,
                    category_id=category.id,
                    payment_method=row[header_map['payment_method']] if 'payment_method' in header_map else None,
                    merchant=row[header_map['merchant']] if 'merchant' in header_map else None,
                    location=row[header_map['location']] if 'location' in header_map else None,
                    notes=row[header_map['notes']] if 'notes' in header_map else None,
                    import_source='csv'
                )
                
                imported_transactions.append(transaction)
                
            except Exception as e:
                errors.append(f"Row {row_num}: {str(e)}")
        
        # Save all valid transactions
        if imported_transactions:
            db.add_all(imported_transactions)
            db.commit()
        
        return {
            'success': True,
            'imported_count': len(imported_transactions),
            'skipped_duplicates': skipped_duplicates,
            'error_count': len(errors),
            'errors': errors[:10],  # Limit to first 10 errors
            'total_errors': len(errors)
        }
        
    except Exception as e:
        db.rollback()
        return {
            'success': False,
            'error': str(e),
            'imported_count': 0,
            'skipped_duplicates': 0,
            'error_count': 0,
            'errors': []
        }


def import_excel_transactions(
    db: Session,
    user_id: int,
    excel_content: bytes,
    skip_duplicates: bool = True
) -> Dict[str, Any]:
    """Import transactions from Excel file."""
    
    try:
        # Read Excel file
        df = pd.read_excel(io.BytesIO(excel_content))
        
        if df.empty:
            raise ImportError("Excel file is empty")
        
        # Convert to CSV format for processing
        csv_content = df.to_csv(index=False)
        
        # Use the CSV import function
        return import_csv_transactions(db, user_id, csv_content, skip_duplicates)
        
    except Exception as e:
        return {
            'success': False,
            'error': f"Failed to process Excel file: {str(e)}",
            'imported_count': 0,
            'skipped_duplicates': 0,
            'error_count': 0,
            'errors': []
        }


def get_csv_template() -> str:
    """Generate a CSV template for users to follow."""
    template_data = [
        ['date', 'description', 'amount', 'type', 'category', 'payment_method', 'merchant', 'location', 'notes'],
        ['2024-01-15', 'Coffee shop', '4.50', 'expense', 'Food & Dining', 'credit_card', 'Starbucks', 'Downtown', 'Morning coffee'],
        ['2024-01-15', 'Salary deposit', '3500.00', 'income', 'Salary', 'direct_deposit', 'Company Inc', '', 'Monthly salary'],
        ['2024-01-16', 'Gas station', '45.20', 'expense', 'Transportation', 'debit_card', 'Shell', '123 Main St', 'Fill up tank']
    ]
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerows(template_data)
    
    return output.getvalue()