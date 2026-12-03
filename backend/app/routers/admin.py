"""
Admin-only endpoints.

dependencies=[Depends(require_admin)] on the router means EVERY route in this file
requires an admin token, so we can't forget the check on a new route.
"""

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies import get_pagination, require_admin
from app.models import BookingStatus, UserRole
from app.schemas.booking import BookingResponse, BookingStatusUpdate
from app.schemas.common import Page, Pagination
from app.schemas.service import ServiceResponse
from app.schemas.stats import AdminStats
from app.schemas.user import UserWithStats
from app.services import booking_service, catalog_service, stats_service, user_service

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["Admin"],
    dependencies=[Depends(require_admin)],
)


@router.get("/services", response_model=Page[ServiceResponse])
def list_all_services(
    search: str | None = Query(None, max_length=100),
    is_active: bool | None = Query(None, description="true = active only, false = inactive only, empty = all"),
    sort_by: Literal["name", "price", "created_at"] = "created_at",
    order: Literal["asc", "desc"] = "desc",
    pagination: Pagination = Depends(get_pagination),
    db: Session = Depends(get_db),
):
    """List all services, including inactive ones, so the admin can re-activate them."""
    return catalog_service.list_services(
        db,
        pagination,
        search=search,
        is_active=is_active,
        sort_by=sort_by,
        order=order,
    )


@router.get("/bookings", response_model=Page[BookingResponse])
def list_all_bookings(
    status: BookingStatus | None = Query(None),
    service_id: int | None = Query(None, gt=0),
    date_from: date | None = Query(None, description="From this date (Nepal time), e.g. 2026-12-10"),
    date_to: date | None = Query(None, description="Up to and including this date (Nepal time)"),
    sort_by: Literal["start_time", "created_at"] = "start_time",
    order: Literal["asc", "desc"] = "desc",
    pagination: Pagination = Depends(get_pagination),
    db: Session = Depends(get_db),
):
    """All customers' bookings, with filters by status, service and date."""
    return booking_service.list_bookings(
        db,
        pagination,
        status=status,
        service_id=service_id,
        date_from=date_from,
        date_to=date_to,
        sort_by=sort_by,
        order=order,
    )


@router.patch("/bookings/{booking_id}/status", response_model=BookingResponse)
def update_booking_status(
    booking_id: int,
    data: BookingStatusUpdate,
    db: Session = Depends(get_db),
):
    """Change a booking's status. Invalid changes (e.g. COMPLETED -> PENDING) return 409."""
    return booking_service.update_booking_status(db, booking_id, data.status)


@router.get("/users", response_model=Page[UserWithStats])
def list_users(
    role: UserRole | None = Query(None),
    search: str | None = Query(None, max_length=100, description="Search in name and email"),
    pagination: Pagination = Depends(get_pagination),
    db: Session = Depends(get_db),
):
    """All users with their number of bookings."""
    return user_service.list_users(db, pagination, role=role, search=search)


@router.get("/stats", response_model=AdminStats)
def get_stats(db: Session = Depends(get_db)):
    """Counts for the admin dashboard."""
    return stats_service.get_admin_stats(db)
