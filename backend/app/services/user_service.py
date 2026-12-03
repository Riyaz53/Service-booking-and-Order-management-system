"""
Business logic for the admin users list.
"""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Booking, User, UserRole
from app.schemas.common import Page, Pagination
from app.schemas.user import UserResponse, UserWithStats


def list_users(
    db: Session,
    pagination: Pagination,
    role: UserRole | None = None,
    search: str | None = None,
) -> Page:
    # Filters, shared by the count query and the list query
    filters = []
    if role is not None:
        filters.append(User.role == role)
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(or_(User.full_name.ilike(pattern), User.email.ilike(pattern)))

    total = db.scalar(select(func.count(User.id)).where(*filters))

    # Booking count per user, worked out by the database in one go:
    #   SELECT user_id, COUNT(id) FROM bookings GROUP BY user_id
    booking_counts = (
        select(Booking.user_id, func.count(Booking.id).label("booking_count"))
        .group_by(Booking.user_id)
        .subquery()
    )

    # LEFT OUTER JOIN so users with zero bookings are still listed (count = NULL -> 0)
    query = (
        select(User, func.coalesce(booking_counts.c.booking_count, 0))
        .outerjoin(booking_counts, booking_counts.c.user_id == User.id)
        .where(*filters)
        .order_by(User.created_at.desc(), User.id.desc())
        .offset(pagination.offset)
        .limit(pagination.size)
    )
    rows = db.execute(query).all()

    items = [
        UserWithStats(**UserResponse.model_validate(user).model_dump(), booking_count=count)
        for user, count in rows
    ]
    return Page.create(items=items, total=total, page=pagination.page, size=pagination.size)
