"""
Finance Backend API - Main Application Module.

A RESTful API for managing financial records (income/expenses) with
role-based access control and analytics capabilities.

Author: Assessment Submission
Tech Stack: FastAPI, SQLAlchemy, SQLite, Pydantic
"""

from datetime import datetime
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, Header, Query
from sqlalchemy.orm import Session

from database import engine, get_db, Base
from models import User, Transaction
import crud
from schemas import (
    UserCreate,
    UserResponse,
    TransactionCreate,
    TransactionUpdate,
    TransactionResponse,
    TransactionFilters,
    AnalyticsSummary,
)

# =============================================================================
# Application Setup
# =============================================================================

# Create database tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Finance Management API",
    description="""
## Overview
A backend API for managing personal/business financial records.

## Features
- **Transaction Management**: Create, read, update, and delete income/expense records
- **Filtering**: Query transactions by type, category, date range, and amount
- **Analytics**: Get financial summaries with category-wise breakdowns
- **Role-Based Access**: Three-tier access control (Viewer, Analyst, Admin)

## Authentication
This API uses a simplified header-based role check via `X-User-Role` header.
Valid roles: `viewer`, `analyst`, `admin`

> **Note**: This is a simplified auth mechanism for assessment purposes.
> In production, use proper JWT/OAuth2 authentication.
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)


# =============================================================================
# Role-Based Access Control (RBAC) Dependencies
# =============================================================================

# Define role permissions
ROLE_HIERARCHY = {
    "viewer": 1,   # Can only view analytics
    "analyst": 2,  # Can view transactions + analytics
    "admin": 3,    # Full access
}


def get_current_role(x_user_role: str = Header(default="viewer")) -> str:
    """
    Extract and validate the user role from request headers.
    
    This is a simplified authentication mechanism using the X-User-Role header.
    In a production environment, this would be replaced with proper JWT/OAuth2.
    
    Args:
        x_user_role: Role from X-User-Role header (default: 'viewer')
        
    Returns:
        Validated role string
        
    Raises:
        HTTPException 400: If role is invalid
    """
    role = x_user_role.lower().strip()
    if role not in ROLE_HIERARCHY:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid role '{x_user_role}'. Valid roles: viewer, analyst, admin",
        )
    return role


def require_viewer(role: str = Depends(get_current_role)) -> str:
    """Require at least Viewer role (analytics only)."""
    if ROLE_HIERARCHY.get(role, 0) < ROLE_HIERARCHY["viewer"]:
        raise HTTPException(status_code=403, detail="Viewer role required")
    return role


def require_analyst(role: str = Depends(get_current_role)) -> str:
    """Require at least Analyst role (transactions + analytics)."""
    if ROLE_HIERARCHY.get(role, 0) < ROLE_HIERARCHY["analyst"]:
        raise HTTPException(
            status_code=403,
            detail="Analyst role required. Viewers can only access analytics.",
        )
    return role


def require_admin(role: str = Depends(get_current_role)) -> str:
    """Require Admin role (full access)."""
    if ROLE_HIERARCHY.get(role, 0) < ROLE_HIERARCHY["admin"]:
        raise HTTPException(
            status_code=403,
            detail="Admin role required for this operation.",
        )
    return role


# =============================================================================
# Health Check Endpoint
# =============================================================================

@app.get("/", tags=["Health"])
def root():
    """API health check endpoint."""
    return {
        "status": "healthy",
        "message": "Finance Management API is running",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health_check():
    """Detailed health check."""
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}


# =============================================================================
# User Endpoints (Admin Only)
# =============================================================================

@app.post("/users", response_model=UserResponse, tags=["Users"], status_code=201)
def create_user(
    user: UserCreate,
    db: Session = Depends(get_db),
    role: str = Depends(require_admin),
):
    """
    Create a new user. **Admin only.**
    
    - **username**: Unique username (3-50 characters)
    - **email**: Valid email address
    - **role**: User role (viewer, analyst, admin)
    """
    # Check for existing username
    existing = crud.get_user_by_username(db, user.username)
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    return crud.create_user(db, user.username, user.email, user.role)


@app.get("/users", response_model=list[UserResponse], tags=["Users"])
def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    role: str = Depends(require_admin),
):
    """List all users with pagination. **Admin only.**"""
    return crud.get_users(db, skip=skip, limit=limit)


@app.get("/users/{user_id}", response_model=UserResponse, tags=["Users"])
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    role: str = Depends(require_admin),
):
    """Get a specific user by ID. **Admin only.**"""
    user = crud.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


# =============================================================================
# Transaction Endpoints
# =============================================================================

@app.post(
    "/transactions",
    response_model=TransactionResponse,
    tags=["Transactions"],
    status_code=201,
)
def create_transaction(
    transaction: TransactionCreate,
    db: Session = Depends(get_db),
    role: str = Depends(require_admin),
):
    """
    Create a new financial transaction. **Admin only.**
    
    - **amount**: Positive number representing the transaction value
    - **type**: Either 'income' or 'expense'
    - **category**: Category for grouping (e.g., 'salary', 'groceries')
    - **date**: Transaction date (defaults to current time)
    - **notes**: Optional description
    - **user_id**: ID of the user this transaction belongs to
    """
    # Verify user exists
    user = crud.get_user(db, transaction.user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User with ID {transaction.user_id} not found")
    
    return crud.create_transaction(db, transaction)


@app.get("/transactions", response_model=list[TransactionResponse], tags=["Transactions"])
def list_transactions(
    user_id: Optional[int] = Query(None, description="Filter by user ID"),
    type: Optional[str] = Query(None, description="Filter by type (income/expense)"),
    category: Optional[str] = Query(None, description="Filter by category (partial match)"),
    start_date: Optional[datetime] = Query(None, description="Filter by start date"),
    end_date: Optional[datetime] = Query(None, description="Filter by end date"),
    min_amount: Optional[float] = Query(None, gt=0, description="Minimum amount"),
    max_amount: Optional[float] = Query(None, gt=0, description="Maximum amount"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Max records to return"),
    db: Session = Depends(get_db),
    role: str = Depends(require_analyst),
):
    """
    List transactions with optional filtering. **Analyst or Admin.**
    
    Supports filtering by user, type, category, date range, and amount range.
    Results are ordered by date (most recent first).
    """
    filters = TransactionFilters(
        user_id=user_id,
        type=type,
        category=category,
        start_date=start_date,
        end_date=end_date,
        min_amount=min_amount,
        max_amount=max_amount,
    )
    return crud.get_transactions(db, filters, skip=skip, limit=limit)


@app.get(
    "/transactions/{transaction_id}",
    response_model=TransactionResponse,
    tags=["Transactions"],
)
def get_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
    role: str = Depends(require_analyst),
):
    """Get a specific transaction by ID. **Analyst or Admin.**"""
    transaction = crud.get_transaction(db, transaction_id)
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return transaction


@app.put(
    "/transactions/{transaction_id}",
    response_model=TransactionResponse,
    tags=["Transactions"],
)
def update_transaction(
    transaction_id: int,
    updates: TransactionUpdate,
    db: Session = Depends(get_db),
    role: str = Depends(require_admin),
):
    """
    Update an existing transaction. **Admin only.**
    
    Only provided fields will be updated. Omit fields to keep current values.
    """
    transaction = crud.update_transaction(db, transaction_id, updates)
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return transaction


@app.delete("/transactions/{transaction_id}", tags=["Transactions"], status_code=204)
def delete_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
    role: str = Depends(require_admin),
):
    """Delete a transaction. **Admin only.**"""
    deleted = crud.delete_transaction(db, transaction_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return None


# =============================================================================
# Analytics Endpoints
# =============================================================================

@app.get("/analytics/summary", response_model=AnalyticsSummary, tags=["Analytics"])
def get_analytics_summary(
    user_id: Optional[int] = Query(None, description="Filter by user ID"),
    start_date: Optional[datetime] = Query(None, description="Start date for analysis"),
    end_date: Optional[datetime] = Query(None, description="End date for analysis"),
    db: Session = Depends(get_db),
    role: str = Depends(require_viewer),
):
    """
    Get financial analytics summary. **All roles (Viewer, Analyst, Admin).**
    
    Returns aggregated financial metrics:
    - **total_income**: Sum of all income transactions
    - **total_expenses**: Sum of all expense transactions
    - **current_balance**: Income minus expenses
    - **transaction_count**: Total number of transactions
    - **income_by_category**: Income breakdown by category
    - **expenses_by_category**: Expenses breakdown by category
    
    All calculations are performed at the database level using SQL aggregations
    for optimal performance with large datasets.
    """
    return crud.get_analytics_summary(
        db,
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
    )


# =============================================================================
# Error Handlers
# =============================================================================

@app.exception_handler(Exception)
async def generic_exception_handler(request, exc):
    """Handle unexpected errors gracefully."""
    return {
        "detail": "An unexpected error occurred. Please try again.",
        "type": type(exc).__name__,
    }
