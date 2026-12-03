"""
Customer booking endpoints.
The user always comes from the token (Depends), never from the URL or body,
so a customer can't act as someone else.
"""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies import get_current_user, get_pagination, require_customer
from app.models import BookingStatus, User
from app.schemas.booking import BookingCreate, BookingResponse
from app.schemas.common import Page, Pagination
from app.services import booking_service

router = APIRouter(prefix="/api/v1/bookings", tags=["Bookings"])


@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def create_booking(
    data: BookingCreate,
    db: Session = Depends(get_db),
    customer: User = Depends(require_customer),
):
    """Book a service at a given start time. New bookings start as PENDING."""
    return booking_service.create_booking(db, customer, data)


# Note: "/me" must be defined BEFORE "/{booking_id}",
# otherwise FastAPI would try to read "me" as a booking id.
@router.get("/me", response_model=Page[BookingResponse])
def list_my_bookings(
    status: BookingStatus | None = Query(None, description="Filter by status"),
    pagination: Pagination = Depends(get_pagination),
    db: Session = Depends(get_db),
    customer: User = Depends(require_customer),
):
    """The logged-in customer's own bookings, newest first."""
    return booking_service.list_bookings(db, pagination, user_id=customer.id, status=status)


@router.get("/{booking_id}", response_model=BookingResponse)
def get_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """One booking. Customers can only open their own; admins can open any."""
    return booking_service.get_booking_for_user(db, booking_id, current_user)


@router.post("/{booking_id}/cancel", response_model=BookingResponse)
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    customer: User = Depends(require_customer),
):
    """Cancel your own booking (only PENDING or CONFIRMED, and before it starts)."""
    return booking_service.cancel_booking(db, booking_id, customer)
