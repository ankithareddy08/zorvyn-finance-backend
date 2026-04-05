"""
SQLAlchemy ORM Models.

Defines the database schema for Users and Transactions.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, CheckConstraint
from sqlalchemy.orm import relationship

from database import Base


class User(Base):
    """
    User model representing application users.
    
    Attributes:
        id: Primary key
        username: Unique username for the user
        email: User's email address
        role: User's role (viewer, analyst, admin)
        created_at: Timestamp of user creation
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False)
    role = Column(String(20), nullable=False, default="viewer")
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationship to transactions
    transactions = relationship("Transaction", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User(id={self.id}, username='{self.username}', role='{self.role}')>"


class Transaction(Base):
    """
    Transaction model representing financial records (income/expense).
    
    Attributes:
        id: Primary key
        amount: Transaction amount (must be positive)
        type: Transaction type ('income' or 'expense')
        category: Category of the transaction (e.g., 'salary', 'groceries')
        date: Date of the transaction
        notes: Optional notes/description
        user_id: Foreign key to the user who owns this transaction
        created_at: Timestamp of record creation
        updated_at: Timestamp of last update
    """
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    amount = Column(Float, nullable=False)
    type = Column(String(10), nullable=False)  # 'income' or 'expense'
    category = Column(String(50), nullable=False, index=True)
    date = Column(DateTime, nullable=False, default=datetime.utcnow)
    notes = Column(String(255), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Database-level constraints
    __table_args__ = (
        CheckConstraint("amount > 0", name="positive_amount"),
        CheckConstraint("type IN ('income', 'expense')", name="valid_type"),
    )

    # Relationship to user
    user = relationship("User", back_populates="transactions")

    def __repr__(self) -> str:
        return f"<Transaction(id={self.id}, type='{self.type}', amount={self.amount}, category='{self.category}')>"
