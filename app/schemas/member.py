import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


class MemberBase(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    membership_date: Optional[datetime.date] = None
    is_active: bool = True


class MemberCreate(MemberBase):
    pass


class MemberUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    is_active: Optional[bool] = None


class MemberRead(MemberBase):
    id: int
    model_config = {"from_attributes": True}
