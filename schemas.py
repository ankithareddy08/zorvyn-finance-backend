"""
Pydantic Schemas for Request/Response Validation.

Provides data validation, serialization, and documentation for the API.
"""

from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field, ConfigDict


# =============================================================================
# User Schemas
# =============================================================================

class UserBase(BaseModel):
    """Base schema for user data."""
    username: str = Field(..., min_length=3, max_length=50, examples=["john_doe"])
    email: str = Field(..., max_length=100, examples=["john@example.com"])
    role: Literal["viewer", "analyst", "admin"] = Field(default="viewer")


class UserCreate(UserBase):
    """Schema for creating a new user."""
    pass


class UserResponse(UserBase):
    """Schema for user responses."""
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# Transaction Schemas
# =============================================================================

class TransactionBase(BaseModel):
    """Base schema for transaction data."""
    amount: float = Field(..., gt=0, description="Transaction amount (must be positive)")
    type: Literal["income", "expense"] = Field(..., description="Transaction type")
    category: str = Field(..., min_length=1, max_length=50, examples=["salary", "groceries"])
    date: datetime = Field(default_factory=datetime.utcnow, description="Transaction date")
    notes: Optional[str] = Field(None, max_length=255, examples=["Monthly salary payment"])


class TransactionCreate(TransactionBase):
    """Schema for creating a new transaction."""
    user_id: int = Field(..., gt=0, description="ID of the user who owns this transaction")


class TransactionUpdate(BaseModel):
    """Schema for updating an existing transaction. All fields are optional."""
    amount: Optional[float] = Field(None, gt=0)
    type: Optional[Literal["income", "expense"]] = None
    category: Optional[str] = Field(None, min_length=1, max_length=50)
    date: Optional[datetime] = None
    notes: Optional[str] = Field(None, max_length=255)


class TransactionResponse(TransactionBase):
    """Schema for transaction responses."""
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# Analytics Schemas
# =============================================================================

class CategoryBreakdown(BaseModel):
    """Schema for category-wise breakdown in analytics."""
    category: str
    total: float
    count: int


class AnalyticsSummary(BaseModel):
    """
    Schema for financial analytics summary.
    
    Provides aggregated financial metrics including totals,
    balance, and category-wise breakdowns.
    """
    total_income: float = Field(..., description="Sum of all income transactions")
    total_expenses: float = Field(..., description="Sum of all expense transactions")
    current_balance: float = Field(..., description="Total income minus total expenses")
    transaction_count: int = Field(..., description="Total number of transactions")
    income_by_category: list[CategoryBreakdown] = Field(
        default_factory=list, 
        description="Income breakdown by category"
    )
    expenses_by_category: list[CategoryBreakdown] = Field(
        default_factory=list,
        description="Expenses breakdown by category"
    )


# =============================================================================
# Filter Schemas
# =============================================================================

class TransactionFilters(BaseModel):
    """Schema for transaction filtering parameters."""
    user_id: Optional[int] = Field(None, gt=0)
    type: Optional[Literal["income", "expense"]] = None
    category: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    min_amount: Optional[float] = Field(None, gt=0)
    max_amount: Optional[float] = Field(None, gt=0)
