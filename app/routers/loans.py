import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.auth import require_api_key
from app.database import get_db
from app.models.book import Book
from app.models.loan import Loan, LoanStatus
from app.models.member import Member
from app.schemas.loan import LoanCreate, LoanRead, LoanUpdate

router = APIRouter(prefix="/loans", tags=["loans"])


@router.get("/", response_model=List[LoanRead])
def list_loans(
    skip: int = 0,
    limit: int = 100,
    member_id: Optional[int] = Query(None),
    book_id: Optional[int] = Query(None),
    status: Optional[LoanStatus] = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Loan)
    if member_id is not None:
        q = q.filter(Loan.member_id == member_id)
    if book_id is not None:
        q = q.filter(Loan.book_id == book_id)
    if status is not None:
        q = q.filter(Loan.status == status)
    return q.offset(skip).limit(limit).all()


@router.post("/", response_model=LoanRead, status_code=status.HTTP_201_CREATED)
def create_loan(
    payload: LoanCreate,
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
):
    member = db.get(Member, payload.member_id)
    if not member:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Member not found")
    if not member.is_active:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Member is not active")
    book = db.get(Book, payload.book_id)
    if not book:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Book not found")
    if book.available_copies < 1:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="No copies available")
    book.available_copies -= 1
    loan = Loan(
        member_id=payload.member_id,
        book_id=payload.book_id,
        loan_date=datetime.date.today(),
        due_date=payload.due_date,
    )
    db.add(loan)
    db.commit()
    db.refresh(loan)
    return loan


@router.post("/{loan_id}/return", response_model=LoanRead)
def return_loan(
    loan_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
):
    loan = db.get(Loan, loan_id)
    if not loan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Loan not found")
    if loan.return_date is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Loan already returned")
    loan.return_date = datetime.date.today()
    loan.status = LoanStatus.returned
    book = db.get(Book, loan.book_id)
    book.available_copies = min(book.available_copies + 1, book.total_copies)
    db.commit()
    db.refresh(loan)
    return loan


@router.get("/{loan_id}", response_model=LoanRead)
def get_loan(loan_id: int, db: Session = Depends(get_db)):
    loan = db.get(Loan, loan_id)
    if not loan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Loan not found")
    return loan


@router.patch("/{loan_id}", response_model=LoanRead)
def update_loan(
    loan_id: int,
    payload: LoanUpdate,
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
):
    loan = db.get(Loan, loan_id)
    if not loan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Loan not found")
    data = payload.model_dump(exclude_unset=True)
    if data.get("status") == LoanStatus.returned and loan.status != LoanStatus.returned:
        book = db.get(Book, loan.book_id)
        book.available_copies = min(book.available_copies + 1, book.total_copies)
    for field, value in data.items():
        setattr(loan, field, value)
    db.commit()
    db.refresh(loan)
    return loan


@router.delete("/{loan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_loan(
    loan_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
):
    loan = db.get(Loan, loan_id)
    if not loan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Loan not found")
    db.delete(loan)
    db.commit()
