from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, field_serializer

from config import LIBRARY_TIMEZONE
from app.services.borrow_service import to_library_timezone


class BorrowRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    member_id: int
    copy_id: int
    borrowed_at: datetime
    due_at: datetime
    returned_at: datetime | None
    is_returned: bool
    fine_amount: Decimal
    fine_paid: bool
    created_at: datetime
    updated_at: datetime

    @field_serializer("borrowed_at", "due_at", "returned_at", when_used="json")
    def serialize_dt(self, value: datetime | None):
        if value is None:
            return None
        return to_library_timezone(value).isoformat()


class BorrowActionResponse(BaseModel):
    message: str
    borrow: BorrowRead


class FinePaymentResponse(BaseModel):
    message: str
    borrow: BorrowRead
