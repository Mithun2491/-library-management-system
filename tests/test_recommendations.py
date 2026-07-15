from datetime import timedelta

from app.core.database import utc_now
from app.models.book import Book, BookCondition, BookCopy, BookRating, Genre
from app.models.borrow import BorrowRecord
from app.models.user import MembershipCategory, User, UserRole
from app.services.recommendation_service import get_recommendations


def _make_book(db_session, *, title: str, genre_names: list[str], year: int):
    genres = []
    for name in genre_names:
        genre = db_session.query(Genre).filter_by(name=name).one_or_none()
        if genre is None:
            genre = Genre(name=name)
            db_session.add(genre)
            db_session.flush()
        genres.append(genre)
    book = Book(title=title, author="Author", isbn=title, publication_year=year, genres=genres)
    db_session.add(book)
    db_session.flush()
    db_session.add(BookCopy(book_id=book.id, condition=BookCondition.GOOD))
    db_session.flush()
    return book


def test_recommendation_happy_path_returns_scored_ordered_books(db_session, member_user):
    peer = User(
        email="peer@example.com",
        password_hash=member_user.password_hash,
        role=UserRole.MEMBER,
        membership_category=MembershipCategory.STUDENT,
        is_email_verified=True,
    )
    db_session.add(peer)
    db_session.flush()

    history_a = _make_book(db_session, title="Borrowed A", genre_names=["Sci-Fi"], year=2010)
    history_b = _make_book(db_session, title="Borrowed B", genre_names=["Fantasy"], year=2012)
    history_c = _make_book(db_session, title="Borrowed C", genre_names=["Sci-Fi"], year=2014)
    candidates = [
        _make_book(db_session, title="Cand 1", genre_names=["Sci-Fi"], year=2020),
        _make_book(db_session, title="Cand 2", genre_names=["Fantasy"], year=2021),
        _make_book(db_session, title="Cand 3", genre_names=["Sci-Fi"], year=2022),
        _make_book(db_session, title="Cand 4", genre_names=["Fantasy"], year=2023),
        _make_book(db_session, title="Cand 5", genre_names=["Sci-Fi"], year=2024),
        _make_book(db_session, title="Cand 6", genre_names=["Fantasy"], year=2025),
    ]

    history_books = [history_a, history_b, history_c]
    for book in history_books:
        db_session.add(
            BorrowRecord(
                member_id=member_user.id,
                copy_id=book.copies[0].id,
                borrowed_at=utc_now() - timedelta(days=30),
                due_at=utc_now() - timedelta(days=15),
                returned_at=utc_now() - timedelta(days=10),
                is_returned=True,
            )
        )

    popularity_counts = [10, 8, 6, 4, 2, 1]
    ratings = [5, 4, 5, 3, 4, 2]
    for book, popularity, rating in zip(candidates, popularity_counts, ratings, strict=True):
        for borrow_idx in range(popularity):
            db_session.add(
                BorrowRecord(
                    member_id=peer.id,
                    copy_id=book.copies[0].id,
                    borrowed_at=utc_now() - timedelta(days=20),
                    due_at=utc_now() - timedelta(days=5),
                    returned_at=utc_now() - timedelta(days=1),
                    is_returned=True,
                )
            )
        db_session.add(BookRating(book_id=book.id, member_id=peer.id, rating=rating, created_at=utc_now()))
    db_session.commit()

    results = get_recommendations(db_session, member_user.id)
    assert len(results) == 5
    assert [item["id"] for item in results] == [candidates[0].id, candidates[2].id, candidates[1].id, candidates[4].id, candidates[3].id]
    assert all(item["final_score"] is not None for item in results)


def test_recommendation_cold_start_returns_top_popular_books(db_session, member_user):
    peer = User(
        email="coldstart-peer@example.com",
        password_hash=member_user.password_hash,
        role=UserRole.MEMBER,
        membership_category=MembershipCategory.STUDENT,
        is_email_verified=True,
    )
    db_session.add(peer)
    db_session.flush()

    popular_books = []
    for idx, borrows in enumerate([9, 7, 5, 3, 2, 1], start=1):
        book = _make_book(db_session, title=f"Popular {idx}", genre_names=[f"G{idx}"], year=2010 + idx)
        popular_books.append(book)
        for _ in range(borrows):
            db_session.add(
                BorrowRecord(
                    member_id=peer.id,
                    copy_id=book.copies[0].id,
                    borrowed_at=utc_now() - timedelta(days=20),
                    due_at=utc_now() - timedelta(days=10),
                    returned_at=utc_now() - timedelta(days=5),
                    is_returned=True,
                )
            )
    db_session.commit()

    results = get_recommendations(db_session, member_user.id)
    assert [item["id"] for item in results] == [book.id for book in popular_books[:5]]


def test_recommendation_is_deterministic(db_session, member_user):
    book = _make_book(db_session, title="History", genre_names=["Mystery"], year=2018)
    db_session.add(
        BorrowRecord(
            member_id=member_user.id,
            copy_id=book.copies[0].id,
            borrowed_at=utc_now() - timedelta(days=20),
            due_at=utc_now() - timedelta(days=10),
            returned_at=utc_now() - timedelta(days=5),
            is_returned=True,
        )
    )
    for idx in range(5):
        candidate = _make_book(db_session, title=f"Candidate {idx}", genre_names=["Mystery"], year=2020 + idx)
        db_session.add(BookRating(book_id=candidate.id, member_id=member_user.id, rating=4, created_at=utc_now()))
    db_session.commit()

    first = get_recommendations(db_session, member_user.id)
    second = get_recommendations(db_session, member_user.id)
    assert first == second
