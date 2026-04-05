"""
Database Seed Script.

Initializes the database with sample users and transactions for testing.
Run this script to populate the database with mock data.

Usage:
    python seed.py
"""

import random
from datetime import datetime, timedelta
from database import engine, SessionLocal, Base
from models import User, Transaction


def create_tables():
    """Create all database tables."""
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("✓ Tables created successfully")


def seed_users(db) -> list[User]:
    """Create sample users with different roles."""
    users_data = [
        {"username": "admin_user", "email": "admin@zorvyn.com", "role": "admin"},
        {"username": "analyst_jane", "email": "jane@zorvyn.com", "role": "analyst"},
        {"username": "analyst_bob", "email": "bob@zorvyn.com", "role": "analyst"},
        {"username": "viewer_alice", "email": "alice@zorvyn.com", "role": "viewer"},
        {"username": "viewer_charlie", "email": "charlie@zorvyn.com", "role": "viewer"},
    ]
    
    users = []
    for data in users_data:
        # Check if user already exists
        existing = db.query(User).filter(User.username == data["username"]).first()
        if existing:
            print(f"  User '{data['username']}' already exists, skipping...")
            users.append(existing)
        else:
            user = User(**data)
            db.add(user)
            users.append(user)
            print(f"  Created user: {data['username']} ({data['role']})")
    
    db.commit()
    return users


def seed_transactions(db, users: list[User]) -> None:
    """Create sample transactions for testing."""
    
    # Income categories with typical amounts
    income_categories = [
        ("salary", 3000, 8000),
        ("freelance", 500, 2500),
        ("investments", 100, 1000),
        ("bonus", 500, 3000),
        ("rental income", 800, 2000),
        ("dividends", 50, 500),
    ]
    
    # Expense categories with typical amounts
    expense_categories = [
        ("groceries", 50, 300),
        ("utilities", 80, 250),
        ("rent", 1000, 2500),
        ("transportation", 30, 200),
        ("entertainment", 20, 150),
        ("healthcare", 50, 500),
        ("insurance", 100, 400),
        ("dining out", 15, 100),
        ("subscriptions", 10, 50),
        ("shopping", 30, 300),
        ("education", 50, 500),
        ("travel", 200, 1500),
    ]
    
    # Sample notes for transactions
    income_notes = [
        "Monthly payment",
        "Project completion bonus",
        "Q1 dividend payout",
        "Client payment received",
        "Performance bonus",
        None,  # Some transactions have no notes
    ]
    
    expense_notes = [
        "Weekly groceries",
        "Monthly bill",
        "Emergency expense",
        "Regular payment",
        "One-time purchase",
        "Subscription renewal",
        None,
    ]
    
    transactions_created = 0
    
    # Generate transactions for each user
    for user in users:
        # Generate 4-8 transactions per user
        num_transactions = random.randint(4, 8)
        
        for _ in range(num_transactions):
            # Randomly choose income or expense (40% income, 60% expense)
            is_income = random.random() < 0.4
            
            if is_income:
                category, min_amt, max_amt = random.choice(income_categories)
                trans_type = "income"
                notes = random.choice(income_notes)
            else:
                category, min_amt, max_amt = random.choice(expense_categories)
                trans_type = "expense"
                notes = random.choice(expense_notes)
            
            # Generate random amount within range
            amount = round(random.uniform(min_amt, max_amt), 2)
            
            # Generate random date within last 90 days
            days_ago = random.randint(0, 90)
            trans_date = datetime.utcnow() - timedelta(days=days_ago)
            
            transaction = Transaction(
                amount=amount,
                type=trans_type,
                category=category,
                date=trans_date,
                notes=notes,
                user_id=user.id,
            )
            db.add(transaction)
            transactions_created += 1
    
    # Add some additional transactions to ensure we have 20+
    extra_needed = max(0, 25 - transactions_created)
    for _ in range(extra_needed):
        user = random.choice(users)
        is_income = random.random() < 0.4
        
        if is_income:
            category, min_amt, max_amt = random.choice(income_categories)
            trans_type = "income"
            notes = random.choice(income_notes)
        else:
            category, min_amt, max_amt = random.choice(expense_categories)
            trans_type = "expense"
            notes = random.choice(expense_notes)
        
        amount = round(random.uniform(min_amt, max_amt), 2)
        days_ago = random.randint(0, 90)
        trans_date = datetime.utcnow() - timedelta(days=days_ago)
        
        transaction = Transaction(
            amount=amount,
            type=trans_type,
            category=category,
            date=trans_date,
            notes=notes,
            user_id=user.id,
        )
        db.add(transaction)
        transactions_created += 1
    
    db.commit()
    print(f"  Created {transactions_created} transactions")


def print_summary(db):
    """Print a summary of seeded data."""
    user_count = db.query(User).count()
    transaction_count = db.query(Transaction).count()
    income_total = db.query(Transaction).filter(Transaction.type == "income").count()
    expense_total = db.query(Transaction).filter(Transaction.type == "expense").count()
    
    print("\n" + "=" * 50)
    print("DATABASE SEED SUMMARY")
    print("=" * 50)
    print(f"Users created:        {user_count}")
    print(f"Transactions created: {transaction_count}")
    print(f"  - Income:           {income_total}")
    print(f"  - Expenses:         {expense_total}")
    print("=" * 50)
    
    print("\nSample credentials for testing:")
    print("-" * 50)
    users = db.query(User).all()
    for user in users:
        print(f"  {user.username:20} | Role: {user.role}")
    print("-" * 50)
    
    print("\nTest the API using X-User-Role header:")
    print("  Admin:   X-User-Role: admin")
    print("  Analyst: X-User-Role: analyst")
    print("  Viewer:  X-User-Role: viewer")
    print("\nAPI Documentation: http://localhost:8000/docs")


def main():
    """Main seed function."""
    print("\n" + "=" * 50)
    print("FINANCE BACKEND - DATABASE SEEDER")
    print("=" * 50 + "\n")
    
    # Create tables
    create_tables()
    
    # Create database session
    db = SessionLocal()
    
    try:
        # Clear existing data (optional - comment out to append)
        print("\nClearing existing data...")
        db.query(Transaction).delete()
        db.query(User).delete()
        db.commit()
        print("✓ Existing data cleared")
        
        # Seed users
        print("\nSeeding users...")
        users = seed_users(db)
        print(f"✓ {len(users)} users ready")
        
        # Seed transactions
        print("\nSeeding transactions...")
        seed_transactions(db, users)
        print("✓ Transactions created")
        
        # Print summary
        print_summary(db)
        
        print("\n✓ Database seeding completed successfully!\n")
        
    except Exception as e:
        print(f"\n✗ Error during seeding: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
