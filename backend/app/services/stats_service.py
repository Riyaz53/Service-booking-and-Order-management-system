"""
Counts for the admin dashboard.
"""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Booking, BookingStatus, Service, User, UserRole
from app.schemas.stats import AdminStats


def get_admin_stats(db: Session) -> AdminStats:
    now = datetime.now(timezone.utc)

    total_customers = db.scalar(select(func.count(User.id)).where(User.role == UserRole.CUSTOMER))
    total_services = db.scalar(select(func.count(Service.id)))
    active_services = db.scalar(select(func.count(Service.id)).where(Service.is_active.is_(True)))

    # One query with GROUP BY instead of 5 separate counts:
    #   SELECT status, COUNT(id) FROM bookings GROUP BY status
    rows = db.execute(select(Booking.status, func.count(Booking.id)).group_by(Booking.status)).all()
    # Start every status at 0, so statuses with no bookings still appear
    bookings_by_status = {status.value: 0 for status in BookingStatus}
    for status, count in rows:
        bookings_by_status[status.value] = count

    # "Today" means today in Nepal, from 00:00 to the next 00:00
    tz = ZoneInfo(settings.business_timezone)
    today_start = datetime.now(tz).replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)
    todays_bookings = db.scalar(
        select(func.count(Booking.id)).where(
            Booking.start_time >= today_start,
            Booking.start_time < today_end,
        )
    )

    upcoming_bookings = db.scalar(
        select(func.count(Booking.id)).where(
            Booking.start_time > now,
            Booking.status.in_([BookingStatus.PENDING, BookingStatus.CONFIRMED]),
        )
    )

    return AdminStats(
        total_customers=total_customers,
        total_services=total_services,
        active_services=active_services,
        total_bookings=sum(bookings_by_status.values()),
        todays_bookings=todays_bookings,
        upcoming_bookings=upcoming_bookings,
        bookings_by_status=bookings_by_status,
    )
