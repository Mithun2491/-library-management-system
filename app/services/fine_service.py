from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from config import FINE_TIERS, GRACE_PERIOD_HOURS
from app.models.user import MembershipCategory


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def calculate_late_days(due_at: datetime, returned_at: datetime) -> int:
    late_seconds = (_as_utc(returned_at) - _as_utc(due_at)).total_seconds()
    if late_seconds <= GRACE_PERIOD_HOURS * 3600:
        return 0
    overdue_seconds_after_grace = late_seconds - (GRACE_PERIOD_HOURS * 3600)
    return int(overdue_seconds_after_grace // 86400)


def calculate_fine(membership_category: MembershipCategory, days_late: int) -> Decimal:
    if days_late <= 0:
        return Decimal("0")

    tiers = FINE_TIERS[membership_category.value]
    tier1_days = min(days_late, 3)
    tier2_days = min(max(days_late - 3, 0), 4)
    tier3_days = max(days_late - 7, 0)

    fine = (tiers["tier1"] * tier1_days) + (tiers["tier2"] * tier2_days) + (tiers["tier3"] * tier3_days)
    return fine.quantize(Decimal("0.01"))
