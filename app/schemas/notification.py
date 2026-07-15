from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_serializer

from app.models.notification import NotificationType
from app.services.borrow_service import to_library_timezone


class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    member_id: int
    type: NotificationType
    reference_id: int
    message: str
    sent_at: datetime
    read: bool

    @field_serializer("sent_at", when_used="json")
    def serialize_dt(self, value: datetime):
        return to_library_timezone(value).isoformat()
