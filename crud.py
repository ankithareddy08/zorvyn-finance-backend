"""
CRUD Operations Module.

Contains all database interaction logic including:
- User CRUD operations
- Transaction CRUD operations
- Analytics aggregation queries

All queries use SQLAlchemy ORM for type safety and SQL injection prevention.
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import func, case
from sqlalchemy.orm import Session

from models import User, Transaction
from schemas import TransactionCreate, TransactionUpdate, TransactionFilters


# =============================================================================
# User CRUD Operations
# =============================================================================

def create_user(db: Session, username: str, email: str, role: str = "viewer") -> User:
    """Create a new user."""
    user = User(username=username, email=email, role=role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_user(db: Session, user_id: int) -> Optional[User]:
    """Get a user by ID."""
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_username(db: Session, username: str) -> Optional[User]:
    """Get a user by username."""
    return db.query(User).filter(User.username == username).first()


def get_users(db: Session, skip: int = 0, limit: int = 100) -> list[User]:
    """Get all users with pagination."""
    return db.query(User).offset(skip).limit(limit).all()


# =============================================================================
# Transaction CRUD Operations
# =============================================================================

def create_transaction(db: Session, transaction: TransactionCreate) -> Transaction:
    """
    Create a new transaction.
    
    Args:
        db: Database session
        transaction: Transaction data from request
        
    Returns:
        Created Transaction object
    """
    db_transaction = Transaction(
        amount=transaction.amount,
        type=transaction.type,
        category=transaction.category.lower().strip(),
        date=transaction.date,
        notes=transaction.notes,
        user_id=transaction.user_id,
    )
    db.add(db_transaction)
    db.commit()
    db.refresh(db_transaction)
    return db_transaction


def get_transaction(db: Session, transaction_id: int) -> Optional[Transaction]:
    """Get a single transaction by ID."""
    return db.query(Transaction).filter(Transaction.id == transaction_id).first()


def get_transactions(
    db: Session,
    filters: TransactionFilters,
    skip: int = 0,
    limit: int = 100,
) -> list[Transaction]:
    """
    Get transactions with optional filtering.
    
    Supports filtering by:
    - user_id: Filter by specific user
    - type: Filter by 'income' or 'expense'
    - category: Filter by category (case-insensitive)
    - start_date/end_date: Filter by date range
    - min_amount/max_amount: Filter by amount range
    
    Args:
        db: Database session
        filters: Filter parameters
        skip: Number of records to skip (pagination)
        limit: Maximum number of records to return
        
    Returns:
        List of Transaction objects matching the filters
    """
    query = db.query(Transaction)
    
    # Apply filters conditionally
    if filters.user_id is not None:
        query = query.filter(Transaction.user_id == filters.user_id)
    
    if filters.type is not None:
        query = query.filter(Transaction.type == filters.type)
    
    if filters.category is not None:
        query = query.filter(Transaction.category.ilike(f"%{filters.category}%"))
    
    if filters.start_date is not None:
        query = query.filter(Transaction.date >= filters.start_date)
    
    if filters.end_date is not None:
        query = query.filter(Transaction.date <= filters.end_date)
    
    if filters.min_amount is not None:
        query = query.filter(Transaction.amount >= filters.min_amount)
    
    if filters.max_amount is not None:
        query = query.filter(Transaction.amount <= filters.max_amount)
    
    # Order by date descending (most recent first) and apply pagination
    return query.order_by(Transaction.date.desc()).offset(skip).limit(limit).all()


def update_transaction(
    db: Session,
    transaction_id: int,
    updates: TransactionUpdate,
) -> Optional[Transaction]:
    """
    Update an existing transaction.
    
    Only updates fields that are explicitly provided (not None).
    
    Args:
        db: Database session
        transaction_id: ID of the transaction to update
        updates: Fields to update
        
    Returns:
        Updated Transaction object, or None if not found
    """
    db_transaction = get_transaction(db, transaction_id)
    if db_transaction is None:
        return None
    
    # Update only provided fields
    update_data = updates.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if field == "category" and value is not None:
            value = value.lower().strip()
        setattr(db_transaction, field, value)
    
    db_transaction.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_transaction)
    return db_transaction


def delete_transaction(db: Session, transaction_id: int) -> bool:
    """
    Delete a transaction.
    
    Args:
        db: Database session
        transaction_id: ID of the transaction to delete
        
    Returns:
        True if deleted, False if not found
    """
    db_transaction = get_transaction(db, transaction_id)
    if db_transaction is None:
        return False
    
    db.delete(db_transaction)
    db.commit()
    return True


# =============================================================================
# Analytics Functions
# =============================================================================

def get_analytics_summary(
    db: Session,
    user_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
) -> dict:
    """
    Generate financial analytics summary using database aggregations.
    
    IMPORTANT: All calculations are performed at the database level using
    SQLAlchemy aggregation functions. This ensures efficiency even with
    large datasets by avoiding loading all records into memory.
    
    Args:
        db: Database session
        user_id: Optional filter by user ID
        start_date: Optional start date filter
        end_date: Optional end date filter
        
    Returns:
        Dictionary containing:
        - total_income: Sum of all income transactions
        - total_expenses: Sum of all expense transactions
        - current_balance: total_income - total_expenses
        - transaction_count: Total number of transactions
        - income_by_category: List of income totals by category
        - expenses_by_category: List of expense totals by category
    """
    # Build base query with optional filters
    base_filter = []
    if user_id is not None:
        base_filter.append(Transaction.user_id == user_id)
    if start_date is not None:
        base_filter.append(Transaction.date >= start_date)
    if end_date is not None:
        base_filter.append(Transaction.date <= end_date)
    
    # -------------------------------------------------------------------------
    # Aggregate totals using SQL SUM with CASE expressions
    # This performs the calculation in the database, not in Python
    # -------------------------------------------------------------------------
    totals_query = db.query(
        func.coalesce(
            func.sum(case((Transaction.type == "income", Transaction.amount), else_=0)),
            0
        ).label("total_income"),
        func.coalesce(
            func.sum(case((Transaction.type == "expense", Transaction.amount), else_=0)),
            0
        ).label("total_expenses"),
        func.count(Transaction.id).label("transaction_count"),
    )
    
    # Apply filters to totals query
    for f in base_filter:
        totals_query = totals_query.filter(f)
    
    totals = totals_query.first()
    
    total_income = float(totals.total_income or 0)
    total_expenses = float(totals.total_expenses or 0)
    transaction_count = totals.transaction_count or 0
    
    # -------------------------------------------------------------------------
    # Category-wise breakdown for INCOME
    # Uses GROUP BY at the database level
    # -------------------------------------------------------------------------
    income_breakdown_query = db.query(
        Transaction.category,
        func.sum(Transaction.amount).label("total"),
        func.count(Transaction.id).label("count"),
    ).filter(Transaction.type == "income")
    
    for f in base_filter:
        income_breakdown_query = income_breakdown_query.filter(f)
    
    income_by_category = [
        {"category": row.category, "total": float(row.total), "count": row.count}
        for row in income_breakdown_query.group_by(Transaction.category).all()
    ]
    
    # -------------------------------------------------------------------------
    # Category-wise breakdown for EXPENSES
    # Uses GROUP BY at the database level
    # -------------------------------------------------------------------------
    expenses_breakdown_query = db.query(
        Transaction.category,
        func.sum(Transaction.amount).label("total"),
        func.count(Transaction.id).label("count"),
    ).filter(Transaction.type == "expense")
    
    for f in base_filter:
        expenses_breakdown_query = expenses_breakdown_query.filter(f)
    
    expenses_by_category = [
        {"category": row.category, "total": float(row.total), "count": row.count}
        for row in expenses_breakdown_query.group_by(Transaction.category).all()
    ]
    
    return {
        "total_income": total_income,
        "total_expenses": total_expenses,
        "current_balance": total_income - total_expenses,
        "transaction_count": transaction_count,
        "income_by_category": income_by_category,
        "expenses_by_category": expenses_by_category,
    }
