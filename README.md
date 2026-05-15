# Library Lending API

A RESTful API for managing a library's catalogue, members, and loan records, built with **FastAPI**, **SQLAlchemy 2**, and **Alembic**.

## Features

- Full CRUD for **Books**, **Authors**, **Categories**, **Members**, and **Loans**
- Many-to-many `book_authors` association
- Loan lifecycle management: `active → returned / overdue`
- Available-copies tracking updated automatically on loan create/return
- Alembic migrations for schema evolution
- SQLite out of the box; swap to PostgreSQL via `DATABASE_URL`

## Project Structure

```
LibraryLending/
├── app/
│   ├── main.py            # FastAPI app + router registration
│   ├── database.py        # Engine, session, Base
│   ├── models/
│   │   ├── author.py
│   │   ├── book.py        # Book + book_authors association table
│   │   ├── category.py
│   │   ├── loan.py        # LoanStatus enum
│   │   └── member.py
│   ├── schemas/           # Pydantic v2 request/response models
│   │   ├── author.py
│   │   ├── book.py
│   │   ├── category.py
│   │   ├── loan.py
│   │   └── member.py
│   └── routers/           # One router per resource
│       ├── authors.py
│       ├── books.py
│       ├── categories.py
│       ├── loans.py
│       └── members.py
├── alembic/
│   ├── versions/          # Auto-generated migration scripts
│   ├── env.py
│   └── script.py.mako
├── alembic.ini
├── seed.py                # Populate DB with sample data
├── requirements.txt
├── .env.example
└── .gitignore
```

## Quick Start

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. (Optional) configure environment
cp .env.example .env
# Edit .env to set DATABASE_URL if not using SQLite

# 4. Run Alembic migration to create tables
alembic upgrade head

# 5. Seed sample data (22 books, 10 members, 30 loans)
python seed.py

# 6. Set the API key (required for POST/PATCH/DELETE endpoints)
# Windows PowerShell:
$env:API_KEY = "your-secret-key"
# macOS/Linux:
# export API_KEY=your-secret-key

# 7. Start the development server
uvicorn app.main:app --reload
```

API docs available at <http://localhost:8000/docs> (Swagger UI) and <http://localhost:8000/redoc>.

## Running tests

```bash
# From the project root, with the venv active:
PYTHONPATH=. pytest tests/ -v

# Windows PowerShell:
$env:PYTHONPATH = "."; pytest tests/ -v
```

## Docker (PostgreSQL)

```bash
# Build and start the API + Postgres database:
API_KEY=your-secret-key docker compose up --build

# Windows PowerShell:
$env:API_KEY = "your-secret-key"; docker compose up --build
```

The API will be available at <http://localhost:8000>. Migrations and seeding run automatically on startup.

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET/POST | `/categories` | List / create categories |
| GET/PATCH/DELETE | `/categories/{id}` | Read / update / delete |
| GET/POST | `/authors` | List / create authors |
| GET/PATCH/DELETE | `/authors/{id}` | Read / update / delete |
| GET/POST | `/books` | List (filterable by `category_id`) / create |
| GET/PATCH/DELETE | `/books/{id}` | Read / update / delete |
| GET/POST | `/members` | List / create members |
| GET/PATCH/DELETE | `/members/{id}` | Read / update / delete |
| GET/POST | `/loans` | List (filterable by `member_id`, `book_id`, `status`) / create |
| GET/PATCH/DELETE | `/loans/{id}` | Read / update / delete |

## Migrations

```bash
# Generate a new migration after changing models
alembic revision --autogenerate -m "describe change"

# Apply migrations
alembic upgrade head

# Roll back one step
alembic downgrade -1
```

## Switching to PostgreSQL

Set `DATABASE_URL` in your `.env`:

```
DATABASE_URL=postgresql://user:password@localhost:5432/library_db
```

Then re-run `alembic upgrade head`.

## Notes

lighthouse

- `available_copies` is decremented on loan creation and incremented on return; concurrent requests without row-level locking could produce a race condition under high load — use PostgreSQL with `SELECT ... FOR UPDATE` for production.
- The `status` column on loans is not updated automatically over time; overdue detection is computed at query time in the `/reports/overdue-loans` endpoint. Use the PATCH endpoint to mark individual loans overdue.
- API key auth guards all POST, PATCH, and DELETE endpoints. If `API_KEY` is not set in the environment, every mutating request will be rejected with 401.
- Popularity sort in `/books/search` counts all-time loans via a subquery; books with zero loans sort as 0 (last in ascending order).
