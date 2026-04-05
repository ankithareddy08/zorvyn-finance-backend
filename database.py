"""
Database configuration module.

Sets up SQLAlchemy engine, session factory, and base class for SQLite database.
Uses a local file-based SQLite database for simplicity and portability.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# SQLite database URL - creates finance.db in the project root
DATABASE_URL = "sqlite:///./finance.db"

# Create engine with SQLite-specific settings
# check_same_thread=False is required for SQLite with FastAPI's async nature
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,  # Set to True for SQL query logging during development
)

# Session factory for creating database sessions
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for declarative models
Base = declarative_base()


def get_db():
    """
    Dependency that provides a database session.
    
    Yields a database session and ensures it's properly closed after use.
    Used as a FastAPI dependency injection.
    
    Yields:
        Session: SQLAlchemy database session
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
