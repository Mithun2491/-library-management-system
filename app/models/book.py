from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Table, Column
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, SoftDeleteMixin, TimestampMixin


book_genres = Table(
    "book_genres",
    Base.metadata,
    Column("book_id", ForeignKey("books.id"), primary_key=True),
    Column("genre_id", ForeignKey("genres.id"), primary_key=True),
)


class BookCondition(str, enum.Enum):
    NEW = "NEW"
    GOOD = "GOOD"
    WORN = "WORN"
    DAMAGED = "DAMAGED"


class BookCopyStatus(str, enum.Enum):
    AVAILABLE = "AVAILABLE"
    BORROWED = "BORROWED"
    ON_HOLD = "ON_HOLD"
    DAMAGED = "DAMAGED"


class Genre(Base):
    __tablename__ = "genres"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)


class Book(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255))
    author: Mapped[str] = mapped_column(String(255))
    isbn: Mapped[str] = mapped_column(String(50))
    publication_year: Mapped[int] = mapped_column(Integer)

    genres = relationship("Genre", secondary=book_genres, lazy="selectin")
    copies = relationship("BookCopy", back_populates="book", cascade="all, delete-orphan", lazy="selectin")


class BookCopy(Base, TimestampMixin):
    __tablename__ = "book_copies"

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id"), index=True)
    condition: Mapped[BookCondition] = mapped_column(Enum(BookCondition), default=BookCondition.NEW)
    status: Mapped[BookCopyStatus] = mapped_column(Enum(BookCopyStatus), default=BookCopyStatus.AVAILABLE)

    book = relationship("Book", back_populates="copies")
    borrow_records = relationship("BorrowRecord", back_populates="copy")


class ConditionHistory(Base):
    __tablename__ = "condition_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    copy_id: Mapped[int] = mapped_column(ForeignKey("book_copies.id"), index=True)
    old_condition: Mapped[BookCondition] = mapped_column(Enum(BookCondition))
    new_condition: Mapped[BookCondition] = mapped_column(Enum(BookCondition))
    changed_by_admin_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class BookRating(Base):
    __tablename__ = "book_ratings"

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id"), index=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    rating: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
