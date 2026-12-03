"""
Business logic for bookings:
- creating a booking (time rules + row lock to stop double booking)
- status changes (state machine)
- cancelling, listing, and ownership checks
"""

import logging
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models import Booking, BookingStatus, Service, User, UserRole
from app.schemas.booking import BookingCreate
from app.schemas.common import Page, Pagination

logger = logging.getLogger(__name__)

BUSINESS_TZ = ZoneInfo(settings.business_timezone)

# The state machine: for each status, which statuses it may change to.
# COMPLETED and CANCELLED are final, so they can't go anywhere.
ALLOWED_TRANSITIONS = {
    BookingStatus.PENDING: {BookingStatus.CONFIRMED, BookingStatus.CANCELLED},
    BookingStatus.CONFIRMED: {BookingStatus.IN_PROGRESS, BookingStatus.CANCELLED},
    BookingStatus.IN_PROGRESS: {BookingStatus.COMPLETED},
    BookingStatus.COMPLETED: set(),
    BookingStatus.CANCELLED: set(),
}

# Customers may only cancel bookings that haven't started being worked on
CUSTOMER_CANCELLABLE = {BookingStatus.PENDING, BookingStatus.CONFIRMED}

# Allowed sort columns for booking lists (allow-list, same idea as services)
SORT_COLUMNS = {
    "start_time": Booking.start_time,
    "created_at": Booking.created_at,
}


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


# ---------- Status changes ----------


def check_transition(current: BookingStatus, new: BookingStatus) -> None:
    """The one place that decides if a status change is allowed. Raises 409 if not."""
    if new not in ALLOWED_TRANSITIONS[current]:
        raise ConflictError(f"Cannot change status from {current.value} to {new.value}")


def _lock_booking(db: Session, booking_id: int) -> Booking:
    """
    Load a booking and lock its row, so an admin status change and a customer
    cancel can't both happen at the same moment on the same booking.
    """
    booking = db.scalar(select(Booking).where(Booking.id == booking_id).with_for_update())
    if booking is None:
        raise NotFoundError("Booking not found")
    return booking


def update_booking_status(db: Session, booking_id: int, new_status: BookingStatus) -> Booking:
    """Admin changes the status, following the state machine."""
    booking = _lock_booking(db, booking_id)
    old_status = booking.status

    check_transition(old_status, new_status)

    booking.status = new_status
    db.commit()

    logger.info("Booking %s status changed: %s -> %s", booking.id, old_status.value, new_status.value)
    return _get_booking_with_details(db, booking.id)


def cancel_booking(db: Session, booking_id: int, customer: User) -> Booking:
    """Customer cancels their own booking."""
    booking = _lock_booking(db, booking_id)

    # Someone else's booking -> 404, so we don't reveal that it exists
    if booking.user_id != customer.id:
        raise NotFoundError("Booking not found")

    if booking.status not in CUSTOMER_CANCELLABLE:
        raise ConflictError(f"Bookings with status {booking.status.value} cannot be cancelled")

    if booking.start_time <= datetime.now(timezone.utc):
        raise ConflictError("This booking has already started and cannot be cancelled")

    booking.status = BookingStatus.CANCELLED
    db.commit()

    logger.info("Booking %s cancelled by customer %s", booking.id, customer.id)
    return _get_booking_with_details(db, booking.id)


# ---------- Reading ----------


def get_booking_for_user(db: Session, booking_id: int, user: User) -> Booking:
    """Admins can see any booking. Customers only their own (others get 404)."""
    booking = _get_booking_with_details(db, booking_id)
    if booking is None:
        raise NotFoundError("Booking not found")
    if user.role != UserRole.ADMIN and booking.user_id != user.id:
        raise NotFoundError("Booking not found")
    return booking


def list_bookings(
    db: Session,
    pagination: Pagination,
    user_id: int | None = None,
    status: BookingStatus | None = None,
    service_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    sort_by: str = "start_time",
    order: str = "desc",
) -> Page:
    """
    One list function for both:
    - customer "my bookings" (user_id is set to the logged-in user)
    - admin "all bookings" (user_id is None, with extra filters)
    """
    if date_from and date_to and date_from > date_to:
        raise BadRequestError("date_from cannot be after date_to")

    query = select(Booking)

    if user_id is not None:
        query = query.where(Booking.user_id == user_id)
    if status is not None:
        query = query.where(Booking.status == status)
    if service_id is not None:
        query = query.where(Booking.service_id == service_id)

    # Dates are Nepal dates. "date_from=2026-12-10" means from 10 Dec 00:00 Nepal time.
    if date_from is not None:
        start_of_day = datetime.combine(date_from, datetime.min.time(), tzinfo=BUSINESS_TZ)
        query = query.where(Booking.start_time >= start_of_day)
    if date_to is not None:
        # up to the END of date_to, i.e. before the next day's 00:00
        next_day = datetime.combine(date_to + timedelta(days=1), datetime.min.time(), tzinfo=BUSINESS_TZ)
        query = query.where(Booking.start_time < next_day)

    total = db.scalar(select(func.count()).select_from(query.subquery()))

    column = SORT_COLUMNS[sort_by]
    sort_column = column.asc() if order == "asc" else column.desc()

    query = (
        query.options(joinedload(Booking.service), joinedload(Booking.user))  # avoid N+1 queries
        .order_by(sort_column, Booking.id.desc())
        .offset(pagination.offset)
        .limit(pagination.size)
    )
    items = db.scalars(query).all()

    return Page.create(items=items, total=total, page=pagination.page, size=pagination.size)
