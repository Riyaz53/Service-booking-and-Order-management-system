"""
Service endpoints.
- Anyone can list and view active services.
- Only admins can create, update and delete.
"""

from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies import get_pagination, require_admin
from app.models import User
from app.schemas.common import Page, Pagination
from app.schemas.service import ServiceCreate, ServiceResponse, ServiceUpdate
from app.services import catalog_service

router = APIRouter(prefix="/api/v1/services", tags=["Services"])


@router.get("", response_model=Page[ServiceResponse])
def list_services(
    search: str | None = Query(None, max_length=100, description="Search in name and description"),
    min_price: Decimal | None = Query(None, ge=0),
    max_price: Decimal | None = Query(None, ge=0),
    # Literal = only these exact values are allowed, anything else gets a 422
    sort_by: Literal["name", "price", "created_at"] = "created_at",
    order: Literal["asc", "desc"] = "desc",
    pagination: Pagination = Depends(get_pagination),
    db: Session = Depends(get_db),
):
    """List active services with search, price filter, sorting and pagination."""
    return catalog_service.list_services(
        db,
        pagination,
        search=search,
        min_price=min_price,
        max_price=max_price,
        is_active=True,
        sort_by=sort_by,
        order=order,
    )


@router.get("/{service_id}", response_model=ServiceResponse)
def get_service(service_id: int, db: Session = Depends(get_db)):
    """Get one active service."""
    return catalog_service.get_service(db, service_id)


@router.post("", response_model=ServiceResponse, status_code=status.HTTP_201_CREATED)
def create_service(
    data: ServiceCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Create a new service (admin only)."""
    return catalog_service.create_service(db, data)


@router.patch("/{service_id}", response_model=ServiceResponse)
def update_service(
    service_id: int,
    data: ServiceUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Update some fields of a service (admin only). Also used to re-activate a service."""
    return catalog_service.update_service(db, service_id, data)


@router.delete("/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_service(
    service_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Soft delete: the service is hidden, not removed (admin only)."""
    catalog_service.deactivate_service(db, service_id)
