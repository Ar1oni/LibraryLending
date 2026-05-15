import datetime
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.auth import require_api_key
from app.database import get_db
from app.models.loan import Loan
from app.models.member import Member
from app.schemas.member import MemberCreate, MemberRead, MemberUpdate

router = APIRouter(prefix="/members", tags=["members"])


@router.get("/", response_model=List[MemberRead])
def list_members(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(Member).offset(skip).limit(limit).all()


@router.post("/", response_model=MemberRead, status_code=status.HTTP_201_CREATED)
def create_member(
    payload: MemberCreate,
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
):
    if db.query(Member).filter(Member.email == payload.email).first():
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Email already registered")
    data = payload.model_dump()
    if data.get("membership_date") is None:
        data["membership_date"] = datetime.date.today()
    member = Member(**data)
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


@router.get("/{member_id}", response_model=MemberRead)
def get_member(member_id: int, db: Session = Depends(get_db)):
    member = db.get(Member, member_id)
    if not member:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Member not found")
    return member


@router.patch("/{member_id}", response_model=MemberRead)
def update_member(
    member_id: int,
    payload: MemberUpdate,
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
):
    member = db.get(Member, member_id)
    if not member:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Member not found")
    if payload.email and payload.email != member.email:
        if db.query(Member).filter(Member.email == payload.email).first():
            raise HTTPException(status.HTTP_409_CONFLICT, detail="Email already registered")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(member, field, value)
    db.commit()
    db.refresh(member)
    return member


@router.delete("/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_member(
    member_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
):
    member = db.get(Member, member_id)
    if not member:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Member not found")
    active_loans = (
        db.query(Loan)
        .filter(Loan.member_id == member_id, Loan.return_date.is_(None))
        .count()
    )
    if active_loans:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Member has active loans")
    db.delete(member)
    db.commit()
