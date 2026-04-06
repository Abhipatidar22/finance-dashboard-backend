# Finance Data Processing and Access Control Dashboard (Backend)

Production-style FastAPI backend implementing:
- JWT authentication
- Role-based access control (Viewer / Analyst / Admin)
- Financial transaction CRUD (with soft delete)
- Filtering, search, and pagination
- Analytics aggregations for dashboard use-cases

## Tech Stack
- Python
- FastAPI
- SQLAlchemy ORM
- SQLite
- JWT (`python-jose`)
- Password hashing (`passlib[bcrypt]`)

## Project Structure
```text
app/
├── main.py
├── core/
│   ├── auth.py
│   ├── config.py
│   ├── rbac.py
│   └── security.py
├── db/
│   ├── database.py
│   └── init_db.py
├── models/
│   ├── user.py
│   └── transaction.py
├── routes/
│   ├── auth.py
│   ├── users.py
│   ├── transactions.py
│   └── analytics.py
├── schemas/
│   ├── auth.py
│   ├── user.py
│   ├── transaction.py
│   ├── analytics.py
│   └── common.py
├── services/
│   ├── auth_service.py
│   ├── user_service.py
│   ├── transaction_service.py
│   └── analytics_service.py
└── utils/
    └── pagination.py
scripts/
└── smoke_test.py
```

## Setup Instructions
### 1) Create and activate virtual environment
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2) Install dependencies
```powershell
pip install -r requirements.txt
```

### 3) Run the API
```powershell
uvicorn app.main:app --reload
```

### 4) Open API docs
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

## Authentication
- Login endpoint returns JWT access token.
- Use token as: `Authorization: Bearer <token>`

### Default bootstrap admin (created automatically on startup)
- Email: `admin@example.com`
- Password: `Admin@123`

> Change credentials and `secret_key` for real deployments.

## Role-Based Access Control
- **Viewer**
  - Can read transactions (`GET /transactions`)
  - Cannot access analytics
  - Cannot create/update/delete
- **Analyst**
  - Can read transactions
  - Can access analytics endpoints
  - Cannot create/update/delete
- **Admin**
  - Full access: user management + transaction CRUD + read + analytics

## API Overview
Base prefix: `/api/v1`

### Auth
- `POST /auth/login`

### Users (Admin only)
- `POST /users` create user
- `GET /users` list users
- `PATCH /users/{user_id}/role` assign/update role
- `PATCH /users/{user_id}/active` activate/deactivate user
- `DELETE /users/{user_id}` soft action by setting inactive

### Transactions
- `POST /transactions` (Admin)
- `GET /transactions` (Viewer/Analyst/Admin)
- `PUT /transactions/{transaction_id}` (Admin)
- `DELETE /transactions/{transaction_id}` (Admin, soft delete)

Query filters for `GET /transactions`:
- `start_date`, `end_date` (date range)
- `category`
- `type` (`income` / `expense`)
- `search` (category/description)
- `page`, `page_size`

### Analytics (Analyst/Admin)
- `GET /analytics/summary`
- `GET /analytics/totals`
- `GET /analytics/category-wise`
- `GET /analytics/monthly-trends`
- `GET /analytics/recent-transactions`

## Example Requests / Responses

### 1) Login
```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "admin@example.com",
  "password": "Admin@123"
}
```

Response:
```json
{
  "access_token": "<jwt>",
  "token_type": "bearer"
}
```

### 2) Create User (Admin)
```http
POST /api/v1/users
Authorization: Bearer <jwt>
Content-Type: application/json

{
  "name": "Alice Viewer",
  "email": "alice@example.com",
  "password": "Alice@123",
  "role": "viewer"
}
```

### 3) Create Transaction (Admin)
```http
POST /api/v1/transactions
Authorization: Bearer <jwt>
Content-Type: application/json

{
  "amount": "1200.50",
  "type": "income",
  "category": "salary",
  "date": "2026-04-06",
  "description": "Monthly salary",
  "user_id": 2
}
```

### 4) Get Transactions with Filters
```http
GET /api/v1/transactions?start_date=2026-01-01&end_date=2026-12-31&type=income&search=salary&page=1&page_size=10
Authorization: Bearer <jwt>
```

Response shape:
```json
{
  "items": [
    {
      "id": 1,
      "amount": "1200.50",
      "type": "income",
      "category": "salary",
      "date": "2026-04-06",
      "description": "Monthly salary",
      "user_id": 2,
      "is_deleted": false,
      "created_at": "2026-04-06T10:00:00",
      "updated_at": "2026-04-06T10:00:00"
    }
  ],
  "pagination": {
    "page": 1,
    "page_size": 10,
    "total_items": 1,
    "total_pages": 1
  }
}
```

### 5) Analytics Summary (Analyst/Admin)
```http
GET /api/v1/analytics/summary
Authorization: Bearer <jwt>
```

## Smoke Test
Run a quick end-to-end sanity check:
```powershell
python scripts\smoke_test.py
```

## Validation & Error Handling Notes
- `amount` must be positive.
- `type` is restricted to `income` or `expense` enum values.
- Date range validates `start_date <= end_date`.
- Duplicate user email returns clear `400` message.
- Unauthorized/forbidden access returns `401` / `403`.
- Missing resources return `404`.

## Assumptions Made
- SQLite is sufficient for this exercise.
- User deactivation is modeled via `is_active` rather than hard delete.
- Transaction deletion is soft delete (`is_deleted`, `deleted_at`).
- Admin bootstrap is auto-seeded only when no admin exists.
- Monetary values are stored as fixed precision (`Numeric(12,2)`) and exposed as decimals.

## Production Hardening Suggestions
- Move secrets to environment variables and rotate keys.
- Add refresh tokens and token revocation.
- Add Alembic for migrations.
- Add structured logging and request tracing.
- Add test suite (unit + integration) and CI pipeline.
