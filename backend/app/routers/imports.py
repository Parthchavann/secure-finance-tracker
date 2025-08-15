from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.user import User
from .auth import get_current_active_user
from ..services.import_service import import_csv_transactions, import_excel_transactions, get_csv_template

router = APIRouter()


@router.get("/template/csv")
async def download_csv_template():
    """Download CSV template for transaction import."""
    from fastapi.responses import Response
    
    template_content = get_csv_template()
    
    return Response(
        content=template_content,
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=transaction_template.csv"
        }
    )


@router.post("/csv")
async def import_csv(
    file: UploadFile = File(...),
    skip_duplicates: bool = Form(True),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Import transactions from CSV file."""
    
    # Validate file type
    if not file.filename.lower().endswith('.csv'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be a CSV file"
        )
    
    # Check file size (5MB limit)
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:  # 5MB
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size cannot exceed 5MB"
        )
    
    # Process the CSV file
    try:
        csv_content = content.decode('utf-8')
    except UnicodeDecodeError:
        # Try with different encoding
        try:
            csv_content = content.decode('iso-8859-1')
        except UnicodeDecodeError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unable to decode CSV file. Please ensure it's in UTF-8 or ISO-8859-1 encoding."
            )
    
    # Import transactions
    result = import_csv_transactions(db, current_user.id, csv_content, skip_duplicates)
    
    if not result['success']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get('error', 'Import failed')
        )
    
    # Check budget alerts after import if transactions were imported
    if result['imported_count'] > 0:
        from ..services.budget_service import check_budget_alerts
        check_budget_alerts(db, current_user.id)
    
    return result


@router.post("/excel")
async def import_excel(
    file: UploadFile = File(...),
    skip_duplicates: bool = Form(True),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Import transactions from Excel file."""
    
    # Validate file type
    if not file.filename.lower().endswith(('.xlsx', '.xls')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be an Excel file (.xlsx or .xls)"
        )
    
    # Check file size (10MB limit for Excel)
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:  # 10MB
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size cannot exceed 10MB"
        )
    
    # Import transactions
    result = import_excel_transactions(db, current_user.id, content, skip_duplicates)
    
    if not result['success']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get('error', 'Import failed')
        )
    
    # Check budget alerts after import if transactions were imported
    if result['imported_count'] > 0:
        from ..services.budget_service import check_budget_alerts
        check_budget_alerts(db, current_user.id)
    
    return result


@router.get("/history")
async def get_import_history(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get user's import history."""
    from ..models.transaction import Transaction
    from sqlalchemy import func, desc
    
    # Get import statistics by source
    import_stats = db.query(
        Transaction.import_source,
        func.count(Transaction.id).label('transaction_count'),
        func.min(Transaction.created_at).label('first_import'),
        func.max(Transaction.created_at).label('last_import')
    ).filter(
        Transaction.user_id == current_user.id,
        Transaction.import_source.isnot(None)
    ).group_by(Transaction.import_source).all()
    
    # Recent imports (last 10 batches)
    recent_imports = db.query(
        func.date(Transaction.created_at).label('import_date'),
        Transaction.import_source,
        func.count(Transaction.id).label('transaction_count')
    ).filter(
        Transaction.user_id == current_user.id,
        Transaction.import_source.isnot(None)
    ).group_by(
        func.date(Transaction.created_at),
        Transaction.import_source
    ).order_by(desc(func.date(Transaction.created_at))).limit(10).all()
    
    return {
        'import_statistics': [
            {
                'source': stat.import_source,
                'total_transactions': stat.transaction_count,
                'first_import': stat.first_import.isoformat() if stat.first_import else None,
                'last_import': stat.last_import.isoformat() if stat.last_import else None
            }
            for stat in import_stats
        ],
        'recent_imports': [
            {
                'date': recent.import_date.isoformat() if recent.import_date else None,
                'source': recent.import_source,
                'transaction_count': recent.transaction_count
            }
            for recent in recent_imports
        ]
    }