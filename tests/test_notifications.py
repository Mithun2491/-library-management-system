from datetime import timedelta

from app.core.database import utc_now
from app.jobs.notification_job import run_daily_notifications
from app.models.book import Book, BookCondition, BookCopy, Genre
from app.models.borrow import BorrowRecord
from app.models.notification import Notification, NotificationType


def _seed_borrow(db_session, member_id: int, *, title: str, due_at):
    book = Book(title=title, author="Author", isbn=title, publication_year=2020, genres=[Genre(name=title)])
    db_session.add(book)
    db_session.flush()
    copy = BookCopy(book_id=book.id, condition=BookCondition.GOOD)
    db_session.add(copy)
    db_session.flush()
    borrow = BorrowRecord(member_id=member_id, copy_id=copy.id, borrowed_at=utc_now() - timedelta(days=5), due_at=due_at)
    db_session.add(borrow)
    db_session.commit()
    return borrow


def test_notification_job_creates_due_soon_and_overdue_notifications(db_session, member_user):
    now = utc_now()
    due_soon = _seed_borrow(db_session, member_user.id, title="Due Soon", due_at=now + timedelta(days=2))
    overdue = _seed_borrow(db_session, member_user.id, title="Overdue", due_at=now - timedelta(days=1))

    created = run_daily_notifications(db_session, now=now)
    types = sorted((item.type.value, item.reference_id) for item in created)
    assert types == sorted([("DUE_SOON", due_soon.id), ("OVERDUE", overdue.id)])


def test_notification_job_is_idempotent_same_day(db_session, member_user):
    now = utc_now()
    _seed_borrow(db_session, member_user.id, title="Repeat", due_at=now - timedelta(days=1))

    run_daily_notifications(db_session, now=now)
    run_daily_notifications(db_session, now=now)
    assert db_session.query(Notification).count() == 1


def test_notification_job_partial_run_recovery(db_session, member_user):
    now = utc_now()
    first = _seed_borrow(db_session, member_user.id, title="First", due_at=now - timedelta(days=2))
    second = _seed_borrow(db_session, member_user.id, title="Second", due_at=now - timedelta(days=3))
    db_session.add(
        Notification(
            member_id=member_user.id,
            type=NotificationType.OVERDUE,
            reference_id=first.id,
            message="Your borrowed book is overdue.",
            sent_at=now,
            read=False,
        )
    )
    db_session.commit()

    run_daily_notifications(db_session, now=now)
    overdue_notifications = db_session.query(Notification).filter(Notification.type == NotificationType.OVERDUE).all()
    assert len(overdue_notifications) == 2
    assert sorted(notification.reference_id for notification in overdue_notifications) == sorted([first.id, second.id])
