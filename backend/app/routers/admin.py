"""
Admin-only endpoints.

dependencies=[Depends(require_admin)] on the router means EVERY route in this file
requires an admin token, so we can't forget the check on a new route.
"""

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies import get_pagination, require_admin
from app.schemas.common import Page, Pagination
from app.schemas.service import ServiceResponse
from app.services import catalog_service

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
