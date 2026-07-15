from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, SoftDeleteMixin, TimestampMixin


class UserRole(str, enum.Enum):
    MEMBER = "MEMBER"
    ADMIN = "ADMIN"


class MembershipCategory(str, enum.Enum):
    STUDENT = "STUDENT"
    FACULTY = "FACULTY"
    GENERAL_PUBLIC = "GENERAL_PUBLIC"


class User(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.MEMBER)
    is_email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    membership_category: Mapped[MembershipCategory | None] = mapped_column(Enum(MembershipCategory), nullable=True)
    is_suspended: Mapped[bool] = mapped_column(Boolean, default=False)
    strike_count: Mapped[int] = mapped_column(Integer, default=0)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    borrow_records = relationship("BorrowRecord", back_populates="member")
