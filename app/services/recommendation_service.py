from __future__ import annotations

from collections import defaultdict
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import utc_now
from app.models.book import Book, BookCopy, BookCondition, BookCopyStatus, BookRating, Genre, book_genres
from app.models.borrow import BorrowRecord
from app.models.user import User


def _book_has_borrowable_copy(db: Session, *, book_id: int) -> bool:
    total_copies = db.scalar(select(func.count(BookCopy.id)).where(BookCopy.book_id == book_id))
    damaged_copies = db.scalar(
        select(func.count(BookCopy.id)).where(BookCopy.book_id == book_id, BookCopy.condition == BookCondition.DAMAGED)
    )
    return bool(total_copies and total_copies > damaged_copies)


def _round_score(value: float) -> float:
    return float(Decimal(str(value)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


def get_recommendations(db: Session, member_id: int) -> list[dict]:
    member = db.get(User, member_id)
    if not member:
        return []

    now = utc_now()
    twelve_months_ago = now - timedelta(days=365)
    six_months_ago = now - timedelta(days=183)

    genre_rows = db.execute(
        select(Genre.id, Genre.name, func.count(BorrowRecord.id).label("borrow_count"))
        .join(book_genres, book_genres.c.genre_id == Genre.id)
        .join(Book, Book.id == book_genres.c.book_id)
        .join(BookCopy, BookCopy.book_id == Book.id)
        .join(BorrowRecord, BorrowRecord.copy_id == BookCopy.id)
        .where(BorrowRecord.member_id == member_id, BorrowRecord.borrowed_at >= twelve_months_ago)
        .group_by(Genre.id, Genre.name)
        .order_by(func.count(BorrowRecord.id).desc(), Genre.id.asc())
    ).all()

    if not genre_rows:
        return get_cold_start_recommendations(db)

    top_genre_ids = [row.id for row in genre_rows[:2]]

    borrowed_book_ids = set(
        db.scalars(
            select(BookCopy.book_id).join(BorrowRecord, BorrowRecord.copy_id == BookCopy.id).where(BorrowRecord.member_id == member_id)
        ).all()
    )

    candidate_books = db.scalars(
        select(Book)
        .join(book_genres, book_genres.c.book_id == Book.id)
        .where(
            book_genres.c.genre_id.in_(top_genre_ids),
            Book.is_deleted.is_(False),
            Book.id.not_in(borrowed_book_ids) if borrowed_book_ids else True,
        )
        .group_by(Book.id)
        .order_by(Book.id.asc())
    ).all()

    candidates = [book for book in candidate_books if _book_has_borrowable_copy(db, book_id=book.id)]
    if not candidates:
        return []

    popularity_rows = db.execute(
        select(BookCopy.book_id, func.count(BorrowRecord.id))
        .join(BorrowRecord, BorrowRecord.copy_id == BookCopy.id)
        .where(BookCopy.book_id.in_([book.id for book in candidates]), BorrowRecord.borrowed_at >= six_months_ago)
        .group_by(BookCopy.book_id)
    ).all()
    popularity_map = {book_id: count for book_id, count in popularity_rows}
    max_popularity = max(popularity_map.values(), default=0)

    rating_rows = db.execute(
        select(BookRating.book_id, func.avg(BookRating.rating))
        .join(User, User.id == BookRating.member_id)
        .where(BookRating.book_id.in_([book.id for book in candidates]), User.membership_category == member.membership_category)
        .group_by(BookRating.book_id)
    ).all()
    rating_map = {book_id: float(avg_rating) for book_id, avg_rating in rating_rows}

    years = [book.publication_year for book in candidates]
    newest = max(years)
    oldest = min(years)

    results = []
    for book in candidates:
        popularity_score = (popularity_map.get(book.id, 0) / max_popularity) if max_popularity else 0.0
        rating_score = rating_map.get(book.id, 0.6)
        if newest == oldest:
            recency_score = 0.5
        else:
            recency_score = (book.publication_year - oldest) / (newest - oldest)
        final_score = _round_score((0.5 * popularity_score) + (0.3 * rating_score) + (0.2 * recency_score))
        results.append(
            {
                "id": book.id,
                "title": book.title,
                "author": book.author,
                "publication_year": book.publication_year,
                "final_score": final_score,
            }
        )

    return sorted(results, key=lambda item: (-item["final_score"], item["id"]))[:5]


def get_cold_start_recommendations(db: Session) -> list[dict]:
    six_months_ago = utc_now() - timedelta(days=183)
    books = db.execute(
        select(Book.id, Book.title, Book.author, Book.publication_year, func.count(BorrowRecord.id).label("borrow_count"))
        .join(BookCopy, BookCopy.book_id == Book.id)
        .join(BorrowRecord, BorrowRecord.copy_id == BookCopy.id)
        .where(Book.is_deleted.is_(False), BorrowRecord.borrowed_at >= six_months_ago)
        .group_by(Book.id, Book.title, Book.author, Book.publication_year)
        .order_by(func.count(BorrowRecord.id).desc(), Book.id.asc())
    ).all()

    results = []
    for row in books:
        if _book_has_borrowable_copy(db, book_id=row.id):
            results.append(
                {
                    "id": row.id,
                    "title": row.title,
                    "author": row.author,
                    "publication_year": row.publication_year,
                    "final_score": None,
                }
            )
        if len(results) == 5:
            break
    return results
