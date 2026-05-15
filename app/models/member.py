import datetime
from sqlalchemy import Boolean, Column, Date, Integer, String
from sqlalchemy.orm import relationship
from app.database import Base


class Member(Base):
    __tablename__ = "members"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    phone = Column(String(20))
    membership_date = Column(Date, default=datetime.date.today)
    is_active = Column(Boolean, default=True)

    loans = relationship("Loan", back_populates="member")
