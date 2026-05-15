import enum
import math
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload
from app.auth import require_api_key
from app.database import get_db
from app.models.author import Author
from app.models.book import Book
from app.models.loan import Loan
from app.models.member import Member
from app.schemas.book import (
    BookCreate,
    BookPage,
    BookRead,
    BookUpdate,
    LoanHistoryItem,
    LoanHistoryPage,
)

router = APIRouter(prefix="/books", tags=["books"])


class SortBy(str, enum.Enum):
    title = "title"
    published_year = "published_year"
    popularity = "popularity"


class SortOrder(str, enum.Enum):
    asc = "asc"
    desc = "desc"


def _load_authors(db: Session, author_ids: List[int]) -> List[Author]:
    authors = db.query(Author).filter(Author.id.in_(author_ids)).all()
    if len(authors) != len(author_ids):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "One or more author IDs not found")
    return authors


# /search MUST be registered before /{book_id} — otherwise FastAPI tries to cast
# the literal string "search" to int and returns 422.
@router.get("/search", response_model=BookPage)
def search_books(
    q: Optional[str] = Query(None, description="Case-insensitive partial title match"),
    category_id: Optional[int] = Query(None),
    author_id: Optional[int] = Query(None),
    available_only: bool = Query(False),
    published_after: Optional[int] = Query(None),
    published_before: Optional[int] = Query(None),
    sort_by: SortBy = Query(SortBy.title),
    sort_order: SortOrder = Query(SortOrder.asc),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    filters = []
    if q:
        filters.append(Book.title.ilike(f"%{q}%"))
    if category_id is not None:
        filters.append(Book.category_id == category_id)
    if author_id is not None:
        filters.append(Book.authors.any(Author.id == author_id))
    if available_only:
        filters.append(Book.available_copies > 0)
    if published_after is not None:
        filters.append(Book.published_year >= published_after)
    if published_before is not None:
        filters.append(Book.published_year <= published_before)

    total = db.query(Book).filter(*filters).count()
    total_pages = math.ceil(total / page_size) if total > 0 else 0

    data_q = (
        db.query(Book)
        .options(joinedload(Book.authors), joinedload(Book.category))
        .filter(*filters)
    )

    if sort_by == SortBy.popularity:
        loan_count_sq = (
            db.query(Loan.book_id, func.count(Loan.id).label("loan_count"))
            .group_by(Loan.book_id)
            .subquery()
        )
        data_q = data_q.outerjoin(loan_count_sq, Book.id == loan_count_sq.c.book_id)
        order_col = func.coalesce(loan_count_sq.c.loan_count, 0)
    elif sort_by == SortBy.published_year:
        order_col = Book.published_year
    else:
        order_col = Book.title

    data_q = data_q.order_by(
        order_col.desc() if sort_order == SortOrder.desc else order_col.asc()
    )

    items = data_q.offset((page - 1) * page_size).limit(page_size).all()

    return BookPage(items=items, page=page, page_size=page_size, total=total, total_pages=total_pages)


@router.get("/", response_model=List[BookRead])
def list_books(
    skip: int = 0,
    limit: int = 100,
    category_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Book).options(joinedload(Book.authors), joinedload(Book.category))
    if category_id is not None:
        q = q.filter(Book.category_id == category_id)
    return q.offset(skip).limit(limit).all()


@router.post("/", response_model=BookRead, status_code=status.HTTP_201_CREATED)
def create_book(
    payload: BookCreate,
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
):
    if payload.isbn and db.query(Book).filter(Book.isbn == payload.isbn).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "ISBN already exists")
    data = payload.model_dump(exclude={"author_ids"})
    book = Book(**data)
    book.authors = _load_authors(db, payload.author_ids)
    db.add(book)
    db.commit()
    db.refresh(book)
    return book


@router.get("/{book_id}", response_model=BookRead)
def get_book(book_id: int, db: Session = Depends(get_db)):
    book = (
        db.query(Book)
        .options(joinedload(Book.authors), joinedload(Book.category))
        .filter(Book.id == book_id)
        .first()
    )
    if not book:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Book not found")
    return book


@router.get("/{book_id}/loan-history", response_model=LoanHistoryPage)
def book_loan_history(
    book_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    if not db.get(Book, book_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Book not found")

    q = (
        db.query(
            Loan.id.label("loan_id"),
            Member.name.label("member_name"),
            Loan.loan_date,
            Loan.due_date,
            Loan.return_date,
            Loan.status,
        )
        .join(Member, Loan.member_id == Member.id)
        .filter(Loan.book_id == book_id)
        .order_by(Loan.loan_date.desc())
    )

    total = q.count()
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    rows = q.offset((page - 1) * page_size).limit(page_size).all()

    return LoanHistoryPage(
        items=[
            LoanHistoryItem(
                loan_id=r.loan_id,
                member_name=r.member_name,
                loan_date=r.loan_date,
                due_date=r.due_date,
                return_date=r.return_date,
                status=r.status,
            )
            for r in rows
        ],
        page=page,
        page_size=page_size,
        total=total,
        total_pages=total_pages,
    )


@router.patch("/{book_id}", response_model=BookRead)
def update_book(
    book_id: int,
    payload: BookUpdate,
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
):
    book = db.get(Book, book_id)
    if not book:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Book not found")
    data = payload.model_dump(exclude_unset=True, exclude={"author_ids"})
    for field, value in data.items():
        setattr(book, field, value)
    if payload.author_ids is not None:
        book.authors = _load_authors(db, payload.author_ids)
    db.commit()
    db.refresh(book)
    return book


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(
    book_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
):
    book = db.get(Book, book_id)
    if not book:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Book not found")
    active_loans = (
        db.query(Loan)
        .filter(Loan.book_id == book_id, Loan.return_date.is_(None))
        .count()
    )
    if active_loans:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Book has active loans")
    db.delete(book)
    db.commit()
