from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin, money_column


class BorrowRecord(Base, TimestampMixin):
    __tablename__ = "borrow_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    copy_id: Mapped[int] = mapped_column(ForeignKey("book_copies.id"), index=True)
    borrowed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    returned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_returned: Mapped[bool] = mapped_column(Boolean, default=False)
    fine_amount: Mapped[Decimal] = mapped_column(money_column, default=Decimal("0"))
    fine_paid: Mapped[bool] = mapped_column(Boolean, default=False)

    member = relationship("User", back_populates="borrow_records")
    copy = relationship("BookCopy", back_populates="borrow_records", lazy="joined")
