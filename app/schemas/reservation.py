from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_serializer

from app.models.reservation import ReservationStatus
from app.services.borrow_service import to_library_timezone


class ReservationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    member_id: int
    book_id: int
    status: ReservationStatus
    queue_position: int
    created_at: datetime
    fulfilled_at: datetime | None
    hold_expires_at: datetime | None
    notified_at: datetime | None

    @field_serializer("created_at", "fulfilled_at", "hold_expires_at", "notified_at", when_used="json")
    def serialize_dt(self, value: datetime | None):
        if value is None:
            return None
        return to_library_timezone(value).isoformat()
