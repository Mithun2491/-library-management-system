from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.book import BookCondition, BookCopyStatus


class BookCopyCreate(BaseModel):
    condition: BookCondition
    count: int


class BookCreate(BaseModel):
    title: str
    author: str
    isbn: str
    publication_year: int
    genres: list[str]
    copies: list[BookCopyCreate]


class BookUpdate(BaseModel):
    title: str | None = None
    author: str | None = None
    isbn: str | None = None
    publication_year: int | None = None
    genres: list[str] | None = None


class CopyConditionUpdate(BaseModel):
    condition: BookCondition


class GenreRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class BookCopyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    condition: BookCondition
    status: BookCopyStatus
    created_at: datetime
    updated_at: datetime


class BookListRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    author: str
    isbn: str
    publication_year: int
    available_copy_count: int
    genres: list[GenreRead]


class BookDetailRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    author: str
    isbn: str
    publication_year: int
    created_at: datetime
    updated_at: datetime
    genres: list[GenreRead]
    copies: list[BookCopyRead]
