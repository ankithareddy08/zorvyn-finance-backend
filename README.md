# Finance Management Backend API

A clean, production-grade RESTful API for managing personal/business financial records built with FastAPI, SQLAlchemy, and SQLite.

## 📋 Project Overview

This backend service provides comprehensive financial record management with role-based access control and analytics capabilities. Built for the Zorvyn Backend Engineering Assessment with a focus on **clarity, correctness, and code quality**.

### Key Features

- **Transaction Management**: Full CRUD operations for income and expense records
- **Advanced Filtering**: Query transactions by type, category, date range, and amount
- **Real-time Analytics**: Financial summaries with category-wise breakdowns (computed at database level)
- **Role-Based Access Control**: Three-tier permission system (Viewer, Analyst, Admin)
- **API Documentation**: Auto-generated interactive docs via Swagger UI

---

## 🛠️ Tech Stack & Rationale

| Technology     | Purpose       | Why Chosen                                                                         |
| -------------- | ------------- | ---------------------------------------------------------------------------------- |
| **FastAPI**    | Web Framework | Async support, automatic OpenAPI docs, Pydantic integration, excellent performance |
| **SQLAlchemy** | ORM           | Mature, type-safe queries, database agnostic, prevents SQL injection               |
| **SQLite**     | Database      | Zero configuration, portable, perfect for assessment/demo purposes                 |
| **Pydantic**   | Validation    | Automatic request/response validation, serialization, clear error messages         |
| **Uvicorn**    | ASGI Server   | High-performance, production-ready Python web server                               |

---

## 🚀 Setup and Run Instructions

### Prerequisites

- Python 3.10+ installed
- pip (Python package manager)

### Installation

1. **Clone/Navigate to the project directory:**

   ```bash
   cd Finance_backend
   ```

2. **Create a virtual environment (recommended):**

   ```bash
   python -m venv venv

   # Windows
   venv\Scripts\activate

   # macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

4. **Seed the database with sample data:**

   ```bash
   python seed.py
   ```

5. **Start the server:**

   ```bash
   uvicorn main:app --reload
   ```

6. **Access the API:**
   - **Swagger UI**: http://localhost:8000/docs
   - **ReDoc**: http://localhost:8000/redoc
   - **Health Check**: http://localhost:8000/

---

## 🔐 Role-Based Access Control

The API uses a header-based role system via the `X-User-Role` header:

| Role      | Permissions                                |
| --------- | ------------------------------------------ |
| `viewer`  | GET `/analytics/*` only                    |
| `analyst` | GET `/transactions/*` + GET `/analytics/*` |
| `admin`   | Full access (all endpoints)                |

### Usage Example

```bash
# As Admin (full access)
curl -H "X-User-Role: admin" http://localhost:8000/transactions

# As Analyst (read transactions + analytics)
curl -H "X-User-Role: analyst" http://localhost:8000/transactions

# As Viewer (analytics only)
curl -H "X-User-Role: viewer" http://localhost:8000/analytics/summary
```

---

## 📡 API Endpoints

### Health Check

| Method | Endpoint  | Description  | Access |
| ------ | --------- | ------------ | ------ |
| GET    | `/`       | API status   | Public |
| GET    | `/health` | Health check | Public |

### Users

| Method | Endpoint      | Description | Access |
| ------ | ------------- | ----------- | ------ |
| POST   | `/users`      | Create user | Admin  |
| GET    | `/users`      | List users  | Admin  |
| GET    | `/users/{id}` | Get user    | Admin  |

### Transactions

| Method | Endpoint             | Description        | Access   |
| ------ | -------------------- | ------------------ | -------- |
| POST   | `/transactions`      | Create transaction | Admin    |
| GET    | `/transactions`      | List with filters  | Analyst+ |
| GET    | `/transactions/{id}` | Get transaction    | Analyst+ |
| PUT    | `/transactions/{id}` | Update transaction | Admin    |
| DELETE | `/transactions/{id}` | Delete transaction | Admin    |

### Analytics

| Method | Endpoint             | Description       | Access    |
| ------ | -------------------- | ----------------- | --------- |
| GET    | `/analytics/summary` | Financial summary | All roles |

### Query Parameters for GET `/transactions`

- `user_id`: Filter by user
- `type`: Filter by 'income' or 'expense'
- `category`: Filter by category (partial match)
- `start_date` / `end_date`: Date range filter
- `min_amount` / `max_amount`: Amount range filter
- `skip` / `limit`: Pagination

---

## 🧪 Testing with Swagger UI

1. Open http://localhost:8000/docs in your browser
2. Click "Authorize" or add the header manually:
   - Click on any endpoint
   - Click "Try it out"
   - Add `X-User-Role: admin` in the header field
3. Execute requests and view responses

### Sample Test Flow

1. **Check health**: `GET /`
2. **View analytics** (as viewer): `GET /analytics/summary` with `X-User-Role: viewer`
3. **List transactions** (as analyst): `GET /transactions` with `X-User-Role: analyst`
4. **Create transaction** (as admin):
   ```json
   {
     "amount": 1500,
     "type": "income",
     "category": "freelance",
     "notes": "Project payment",
     "user_id": 1
   }
   ```
5. **View updated analytics**: Verify the new transaction is reflected

---

## 📝 Assumptions Made

### Authentication Design Choice

> **Important**: This API uses a simplified header-based role check (`X-User-Role`) instead of proper JWT/OAuth2 authentication.

**Rationale**:

- Given the 1-day deadline, implementing full JWT authentication would consume significant time better spent on core business logic
- The assessment explicitly values "a simple and well-built solution over an overly complex one"
- This approach demonstrates the role-based access control pattern without the boilerplate
- In production, the `get_current_role` dependency would be replaced with proper token validation

### Other Assumptions

1. **Single Database**: SQLite is used for simplicity. In production, PostgreSQL/MySQL would be preferred for concurrent access and scalability.

2. **User Management**: Basic user CRUD is provided. Password hashing and email verification are omitted as they're outside the core financial management scope.

3. **Transaction Ownership**: Transactions are linked to users via `user_id`. The API does not enforce that users can only see their own transactions (by design, analysts/admins may need to view all).

4. **Currency**: All amounts are assumed to be in a single currency. Multi-currency support is not implemented.

5. **Categories**: Categories are free-form text. A production system might use a predefined category table with foreign keys.

6. **Soft Delete**: Transactions are hard-deleted. A production system might implement soft delete for audit purposes.

---

## 📁 Project Structure

```
Finance_backend/
├── main.py          # FastAPI app, routes, RBAC dependencies
├── database.py      # SQLAlchemy engine and session setup
├── models.py        # SQLAlchemy ORM models (User, Transaction)
├── schemas.py       # Pydantic schemas for validation
├── crud.py          # Database operations and analytics queries
├── seed.py          # Database seeder with sample data
├── requirements.txt # Python dependencies
├── README.md        # This file
└── finance.db       # SQLite database (created on first run)
```

---

## 💡 Design Decisions

### Analytics Performance

The analytics endpoint uses **SQL aggregations** (`SUM`, `COUNT`, `GROUP BY`) rather than loading all records into Python. This ensures O(1) memory usage regardless of dataset size.

```python
# Example: Total calculations done at DB level
func.sum(case((Transaction.type == "income", Transaction.amount), else_=0))
```

### Separation of Concerns

- **models.py**: Pure database schema
- **schemas.py**: Pure API contracts
- **crud.py**: Pure data access logic
- **main.py**: HTTP layer only

### Error Handling

- 400: Invalid input/role
- 403: Insufficient permissions
- 404: Resource not found
- 422: Validation errors (automatic via Pydantic)

---

## 🔄 Future Improvements (Post-Assessment)

If this were a real project, the following would be added:

1. **Authentication**: JWT with refresh tokens, password hashing (bcrypt)
2. **Database Migration**: Alembic for schema versioning
3. **Testing**: pytest with fixtures, 80%+ coverage
4. **Caching**: Redis for analytics queries
5. **Rate Limiting**: Prevent API abuse
6. **Logging**: Structured logging with request tracing
7. **Docker**: Containerization for deployment
8. **CI/CD**: GitHub Actions for automated testing and deployment

---

## 📄 License

This project was created for assessment purposes.

---

**Built with ❤️ for Zorvyn Backend Engineering Assessment**
