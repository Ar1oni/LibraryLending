import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.book import Book
from app.models.loan import Loan
from app.models.member import Member

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/overdue-loans")
def overdue_loans(db: Session = Depends(get_db)):
    today = datetime.date.today()
    rows = (
        db.query(
            Loan.id.label("loan_id"),
            Member.name.label("member_name"),
            Book.title.label("book_title"),
            Loan.due_date,
        )
        .join(Member, Loan.member_id == Member.id)
        .join(Book, Loan.book_id == Book.id)
        .filter(Loan.due_date < today)
        .filter(Loan.return_date.is_(None))
        .all()
    )
    return [
        {
            "loan_id": r.loan_id,
            "member_name": r.member_name,
            "book_title": r.book_title,
            "due_date": r.due_date,
            "days_overdue": (today - r.due_date).days,
        }
        for r in rows
    ]


@router.get("/top-borrowers")
def top_borrowers(
    limit: int = Query(default=5, ge=1, le=100),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(
            Member.id.label("member_id"),
            Member.name.label("member_name"),
            Member.email,
            func.count(Loan.id).label("total_loans"),
        )
        .join(Loan, Member.id == Loan.member_id)
        .group_by(Member.id, Member.name, Member.email)
        .order_by(func.count(Loan.id).desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "member_id": r.member_id,
            "member_name": r.member_name,
            "email": r.email,
            "total_loans": r.total_loans,
        }
        for r in rows
    ]
