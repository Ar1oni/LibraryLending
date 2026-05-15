import datetime
from typing import Optional
from pydantic import BaseModel, model_validator
from app.models.loan import LoanStatus


class LoanCreate(BaseModel):
    member_id: int
    book_id: int
    due_date: datetime.date


class LoanBase(BaseModel):
    member_id: int
    book_id: int
    loan_date: datetime.date
    due_date: datetime.date
    return_date: Optional[datetime.date] = None
    status: LoanStatus = LoanStatus.active

    @model_validator(mode="after")
    def due_after_loan(self) -> "LoanBase":
        if self.due_date <= self.loan_date:
            raise ValueError("due_date must be after loan_date")
        return self


class LoanUpdate(BaseModel):
    return_date: Optional[datetime.date] = None
    status: Optional[LoanStatus] = None


class LoanRead(LoanBase):
    id: int
    model_config = {"from_attributes": True}
