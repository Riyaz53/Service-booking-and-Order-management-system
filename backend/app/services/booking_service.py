"""
Business logic for bookings:
- creating a booking (time rules + row lock to stop double booking)
- status changes (state machine)
- cancelling, listing, and ownership checks
"""

import logging
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models import Booking, BookingStatus, Service, User
from app.schemas.booking import BookingCreate

logger = logging.getLogger(__name__)

BUSINESS_TZ = ZoneInfo(settings.business_timezone)


# ---------- Helpers ----------


def _get_booking_with_details(db: Session, booking_id: int) -> Booking | None:
    """
    Load a booking together with its service and user in ONE query (a JOIN),
    instead of 1 query for the booking + 1 for the service + 1 for the user.
    """
    query = (
        select(Booking)
        .options(joinedload(Booking.service), joinedload(Booking.user))
        .where(Booking.id == booking_id)
    )
    return db.scalar(query)


def validate_booking_time(start_time: datetime, end_time: datetime) -> None:
    """Check the time rules from the design doc. Raises BadRequestError (400)."""
    now = datetime.now(timezone.utc)

    if start_time <= now:
        raise BadRequestError("Booking time must be in the future")

    if start_time > now + timedelta(days=settings.max_days_ahead):
        raise BadRequestError(f"Bookings can be made at most {settings.max_days_ahead} days ahead")

    # Convert to Nepal time to check business hours
    local_start = start_time.astimezone(BUSINESS_TZ)
    local_end = end_time.astimezone(BUSINESS_TZ)

    opening = local_start.replace(hour=settings.business_open_hour, minute=0, second=0, microsecond=0)
    closing = local_start.replace(hour=settings.business_close_hour, minute=0, second=0, microsecond=0)

    # The whole booking (start AND end) must be inside opening hours on the same day
    if local_start < opening or local_end > closing:
        raise BadRequestError(
            f"Bookings must be between {settings.business_open_hour:02d}:00 and "
            f"{settings.business_close_hour:02d}:00 Nepal time, and finish by closing time"
        )


# ---------- Create ----------


def create_booking(db: Session, customer: User, data: BookingCreate) -> Booking:
    # Work in UTC and ignore seconds (10:00:37 -> 10:00:00)
    start_time = data.start_time.astimezone(timezone.utc).replace(second=0, microsecond=0)

    # STEP 1: Load the service AND lock its row (SELECT ... FOR UPDATE).
    # Any other request booking this same service now waits here
    # until we commit or roll back. Bookings for other services are not blocked.
    service = db.scalar(
        select(Service).where(Service.id == data.service_id).with_for_update()
    )
    if service is None or not service.is_active:
        raise NotFoundError("Service not found")

    # STEP 2: Work out the end time from the service duration, then check the time rules
    end_time = start_time + timedelta(minutes=service.duration_minutes)
    validate_booking_time(start_time, end_time)

    # STEP 3: Is there already a (non-cancelled) booking that overlaps this time?
    # Two time ranges overlap when: existing.start < new.end AND existing.end > new.start
    # e.g. existing 10:00-11:00, new 10:30-11:30 -> overlap
    #      existing 10:00-11:00, new 11:00-12:00 -> no overlap (back to back is fine)
    clash = db.scalar(
        select(Booking.id).where(
            Booking.service_id == service.id,
            Booking.status != BookingStatus.CANCELLED,
            Booking.start_time < end_time,
            Booking.end_time > start_time,
        ).limit(1)
    )
    if clash is not None:
        # Raising here ends the request; the session is closed and rolled back,
        # which also releases the lock.
        raise ConflictError("This time slot is already booked for this service")

    # STEP 4: Save. The price is copied so later price changes don't affect this booking.
    booking = Booking(
        user_id=customer.id,
        service_id=service.id,
        start_time=start_time,
        end_time=end_time,
        notes=data.notes,
        price_at_booking=service.price,
        status=BookingStatus.PENDING,
    )
    db.add(booking)

    # STEP 5: Commit saves the booking and releases the lock.
    # The next waiting request now runs STEP 3 and will see this booking.
    db.commit()

    logger.info(
        "Booking created: id=%s user=%s service=%s start=%s",
        booking.id, customer.id, service.id, start_time.isoformat(),
    )
    return _get_booking_with_details(db, booking.id)
