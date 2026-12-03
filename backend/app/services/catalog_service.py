"""
Business logic for the services table (the "catalog" of things customers can book).
Named catalog_service instead of service_service to avoid confusion.
"""

import logging
from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models import Service
from app.schemas.common import Page, Pagination
from app.schemas.service import ServiceCreate, ServiceUpdate

logger = logging.getLogger(__name__)

# Only these columns can be used for sorting (allow-list).
# The user picks a key, we pick the real column.
SORT_COLUMNS = {
    "name": Service.name,
    "price": Service.price,
    "created_at": Service.created_at,
}


def list_services(
    db: Session,
    pagination: Pagination,
    search: str | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    is_active: bool | None = True,
    sort_by: str = "created_at",
    order: str = "desc",
) -> Page:
    """
    Return one page of services.
    is_active=True  -> only active (public list)
    is_active=None  -> all services (admin list)
    """
    if min_price is not None and max_price is not None and min_price > max_price:
        raise BadRequestError("min_price cannot be greater than max_price")

    # Start with "all services" and add filters one by one
    query = select(Service)

    if is_active is not None:
        query = query.where(Service.is_active == is_active)

    if search:
        # ilike = case-insensitive LIKE, so "ac" matches "AC Repair"
        pattern = f"%{search.strip()}%"
        query = query.where(or_(Service.name.ilike(pattern), Service.description.ilike(pattern)))

    if min_price is not None:
        query = query.where(Service.price >= min_price)
    if max_price is not None:
        query = query.where(Service.price <= max_price)

    # Count all matching rows (before cutting into pages)
    total = db.scalar(select(func.count()).select_from(query.subquery()))

    # Sorting. Service.id is a tie-breaker so the order is always the same
    # (otherwise two services with the same price could swap between pages).
    column = SORT_COLUMNS[sort_by]
    sort_column = column.asc() if order == "asc" else column.desc()
    query = query.order_by(sort_column, Service.id.asc())

    # Pagination: skip the earlier pages, take one page
    query = query.offset(pagination.offset).limit(pagination.size)
    items = db.scalars(query).all()

    return Page.create(items=items, total=total, page=pagination.page, size=pagination.size)


def get_service(db: Session, service_id: int, include_inactive: bool = False) -> Service:
    service = db.get(Service, service_id)
    # For customers an inactive service is treated as "doesn't exist"
    if service is None or (not service.is_active and not include_inactive):
        raise NotFoundError("Service not found")
    return service


def _name_taken(db: Session, name: str, exclude_id: int | None = None) -> bool:
    """True if another service already uses this name (case-insensitive)."""
    query = select(Service.id).where(func.lower(Service.name) == name.lower())
    if exclude_id is not None:
        query = query.where(Service.id != exclude_id)
    return db.scalar(query) is not None


def create_service(db: Session, data: ServiceCreate) -> Service:
    if _name_taken(db, data.name):
        raise ConflictError("A service with this name already exists")

    service = Service(**data.model_dump())
    db.add(service)
    db.commit()
    db.refresh(service)

    logger.info("Service created: id=%s name=%s", service.id, service.name)
    return service


def update_service(db: Session, service_id: int, data: ServiceUpdate) -> Service:
    service = get_service(db, service_id, include_inactive=True)

    # exclude_unset=True: only the fields the admin actually sent
    changes = data.model_dump(exclude_unset=True)

    if "name" in changes and _name_taken(db, changes["name"], exclude_id=service_id):
        raise ConflictError("A service with this name already exists")

    for field, value in changes.items():
        setattr(service, field, value)

    db.commit()
    db.refresh(service)

    logger.info("Service updated: id=%s fields=%s", service.id, list(changes.keys()))
    return service


def deactivate_service(db: Session, service_id: int) -> None:
    """
    Soft delete: hide the service instead of removing the row,
    because existing bookings still point to it.
    """
    service = get_service(db, service_id, include_inactive=True)
    service.is_active = False
    db.commit()

    logger.info("Service deactivated: id=%s", service.id)
