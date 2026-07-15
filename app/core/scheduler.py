from __future__ import annotations

from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from config import LIBRARY_TIMEZONE
from app.core.database import SessionLocal
from app.jobs.notification_job import run_daily_notifications


def _scheduled_notifications_job() -> None:
    db = SessionLocal()
    try:
        run_daily_notifications(db)
    finally:
        db.close()


def create_scheduler() -> BackgroundScheduler:
    timezone = ZoneInfo(LIBRARY_TIMEZONE)
    scheduler = BackgroundScheduler(timezone=timezone)
    scheduler.add_job(_scheduled_notifications_job, CronTrigger(hour=9, minute=0, timezone=timezone), id="daily_notifications")
    return scheduler
