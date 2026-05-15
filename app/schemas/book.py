import datetime
from typing import List, Optional
from pydantic import BaseModel
from app.schemas.author import AuthorRead
from app.schemas.category import CategoryRead
from app.models.loan import LoanStatus


class BookBase(BaseModel):
    title: str
    isbn: Optional[str] = None
    category_id: Optional[int] = None
    published_year: Optional[int] = None
    total_copies: int = 1
    available_copies: int = 1


class BookCreate(BookBase):
    author_ids: List[int] = []


class BookUpdate(BaseModel):
    title: Optional[str] = None
    isbn: Optional[str] = None
    category_id: Optional[int] = None
    published_year: Optional[int] = None
    total_copies: Optional[int] = None
    available_copies: Optional[int] = None
    author_ids: Optional[List[int]] = None


class BookRead(BookBase):
    id: int
    authors: List[AuthorRead] = []
    category: Optional[CategoryRead] = None
    model_config = {"from_attributes": True}


class BookPage(BaseModel):
    items: List[BookRead]
    page: int
    page_size: int
    total: int
    total_pages: int


class LoanHistoryItem(BaseModel):
    loan_id: int
    member_name: str
    loan_date: datetime.date
    due_date: datetime.date
    return_date: Optional[datetime.date]
    status: LoanStatus


class LoanHistoryPage(BaseModel):
    items: List[LoanHistoryItem]
    page: int
    page_size: int
    total: int
    total_pages: int
