# REASONING.md

## Why SQLite (development) / PostgreSQL (production)

SQLite needs zero setup — just a file on disk — which makes the first-run experience fast and removes any infrastructure dependency for local development and testing. The application reads `DATABASE_URL` from the environment, so swapping to PostgreSQL for production is a one-line change in `.env` or `docker-compose.yml`. The main trade-off is that SQLite has no row-level locking, so under concurrent load two requests could both see `available_copies > 0` and both decrement it, creating an inconsistency. PostgreSQL's `SELECT ... FOR UPDATE` would fix that, but it is out of scope here.

## How the M:N relationship is modelled

Books and authors have a many-to-many relationship. I modelled it with an explicit association table (`book_authors`) that has a composite primary key (`book_id`, `author_id`) and `CASCADE` deletes on both foreign keys. I chose a plain association table rather than a full association object (a mapped class) because the join table carries no additional attributes — it is a pure membership table. SQLAlchemy's `relationship(..., secondary=book_authors)` handles the join transparently so the application code just sets `book.authors = [author1, author2]`.

## How N+1 queries are avoided in the search endpoint

Without eager loading, fetching 20 books would fire 20 additional queries to load each book's authors and 20 more for categories — 41 queries for one page. The search endpoint uses `joinedload(Book.authors)` and `joinedload(Book.category)` so SQLAlchemy fetches all related objects in one pass (a JOIN for category, a separate batched SELECT for the many-to-many authors). The count query is kept separate and does not use joinedload, since it only needs `COUNT(*)` and joinedload would inflate the row count via the join.

## Why DELETE with active loans returns 409 Conflict

409 Conflict means the request is syntactically valid but cannot be completed because of the current state of the resource. Deleting a member or book that has open loans would orphan loan records and make the borrowing history unreadable. The correct code is 409 rather than 400 (which signals a malformed request) or 422 (which signals a validation failure). The database foreign keys also have `ondelete="RESTRICT"` as a second line of defence, but returning 409 before hitting the database gives the client a structured, actionable error body instead of a raw integrity error.

## Test suite structure

I tested the loan borrow/return lifecycle and all its error branches:

- **Borrow**: success, `loan_date` auto-set to today, `available_copies` decremented, member not found (404), inactive member (400 not 404), book not found (404), no copies available (409), missing API key (401).
- **Return**: success, `return_date` set to today, `available_copies` incremented, already returned (409), loan not found (404), cap at `total_copies` enforced.
- **Delete guards**: member with active loan (409), member with only returned loans (204), book with active loan (409).

For the book search endpoint I tested response shape, every individual filter (q, category_id, author_id, available_only, published_after, published_before), filter composition (multiple filters at once), pagination (total, total_pages, page 2, last partial page, page beyond total), and sort ordering (title asc/desc, published_year asc).

I skipped testing the basic CRUD endpoints for authors, categories, and members because those are thin wrappers around SQLAlchemy with no domain logic. The interesting behaviour — and the failure modes — are in the business rules, not the persistence layer.

## Scope choices

Everything in Sections 5 and 6 of the brief is implemented, including the optional Docker support. The one deliberate divergence from the brief's suggested schema is the `authors` table: the brief specifies `full_name` and `country`, but I split the name into `first_name` and `last_name` because separate fields are easier to sort and display, and I replaced `country` with `bio` to make the seed data more informative. The API surface is the same either way.

## External resources

- FastAPI documentation — https://fastapi.tiangolo.com
- SQLAlchemy 2.x ORM documentation — https://docs.sqlalchemy.org/en/20/
- Alembic documentation — https://alembic.sqlalchemy.org/en/latest/
- Pydantic v2 documentation — https://docs.pydantic.dev/latest/
- Claude (Anthropic) — AI assistant used throughout scaffolding, implementation, and debugging. All code has been reviewed and is understood line by line.
