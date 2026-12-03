"""
Request and response shapes for bookings.
"""

from datetime import datetime
from decimal import Decimal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.models.enums import BookingStatus


class BookingCreate(BaseModel):
    service_id: int = Field(gt=0)
    # AwareDatetime = the time MUST include a time zone, e.g. "2026-12-10T10:00:00+05:45"
    # or "...Z" (UTC). A time without a zone is ambiguous, so it gets a 422.
    start_time: AwareDatetime
    notes: str | None = Field(default=None, max_length=500)


class BookingStatusUpdate(BaseModel):
    """Admin changes a booking's status. Only the 5 enum values are accepted."""

    status: BookingStatus


# Small summaries placed inside a booking response,
# so the frontend can show "AC Repair" without another request.
class ServiceSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    duration_minutes: int


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: BookingStatus
    start_time: datetime
    end_time: datetime
    notes: str | None
    price_at_booking: Decimal
    service: ServiceSummary
    user: UserSummary
    created_at: datetime
    updated_at: datetime
