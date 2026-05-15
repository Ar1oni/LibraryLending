from typing import Optional
from pydantic import BaseModel


class AuthorBase(BaseModel):
    first_name: str
    last_name: str
    bio: Optional[str] = None


class AuthorCreate(AuthorBase):
    pass


class AuthorUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    bio: Optional[str] = None


class AuthorRead(AuthorBase):
    id: int
    model_config = {"from_attributes": True}
