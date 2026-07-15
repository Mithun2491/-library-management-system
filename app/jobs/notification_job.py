from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import utc_now
from app.models.book import BookCopy
from app.models.borrow import BorrowRecord
from app.models.notification import Notification, NotificationType
from app.services.notification_service import create_daily_notification


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def run_daily_notifications(db: Session, *, now: datetime | None = None) -> list[Notification]:
    now = _as_utc(now or utc_now())
    today = now.date().isoformat()
    due_soon_date = (now.date()).fromordinal(now.date().toordinal() + 2).isoformat()
    created: list[Notification] = []

    due_soon_borrows = db.scalars(
        select(BorrowRecord).where(BorrowRecord.is_returned.is_(False), func.date(BorrowRecord.due_at) == due_soon_date)
    ).all()
    for borrow in due_soon_borrows:
        notification = create_daily_notification(
            db,
            member_id=borrow.member_id,
            notification_type=NotificationType.DUE_SOON,
            reference_id=borrow.id,
            message="Your borrowed book is due in 2 days.",
            sent_at=now,
        )
        if notification:
            created.append(notification)

    overdue_borrows = db.scalars(
        select(BorrowRecord).where(BorrowRecord.is_returned.is_(False), BorrowRecord.due_at < now)
    ).all()
    for borrow in overdue_borrows:
        notification = create_daily_notification(
            db,
            member_id=borrow.member_id,
            notification_type=NotificationType.OVERDUE,
            reference_id=borrow.id,
            message="Your borrowed book is overdue.",
            sent_at=now,
        )
        if notification:
            created.append(notification)

    db.commit()
    return created
