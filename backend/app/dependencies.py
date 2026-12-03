"""
Reusable checks for routes.

Usage in a route:
    current_user: User = Depends(get_current_user)   -> must be logged in
    admin: User = Depends(require_admin)              -> must be an admin
    customer: User = Depends(require_customer)        -> must be a customer
    pagination: Pagination = Depends(get_pagination) -> reads ?page=&size=
"""

from dataclasses import dataclass

from fastapi import Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.models import User, UserRole

# Reads the "Authorization: Bearer <token>" header.
# auto_error=False so we can return our own 401 message when it's missing.
# It also adds the "Authorize" button in Swagger (/docs).
bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise UnauthorizedError("Not logged in")

    # Checks signature and expiry, raises 401 if bad
    payload = decode_access_token(credentials.credentials)

    try:
        user_id = int(payload["sub"])
    except (KeyError, ValueError):
        raise UnauthorizedError("Invalid token")

    # Load the user fresh from the database on every request,
    # so a disabled account or a changed role takes effect immediately.
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("User not found or disabled")

    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.ADMIN:
        raise ForbiddenError("Admin access required")
    return current_user


def require_customer(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.CUSTOMER:
        raise ForbiddenError("Only customers can do this")
    return current_user


# ---------- Pagination ----------


@dataclass
class Pagination:
    page: int
    size: int

    @property
    def offset(self) -> int:
        # How many rows to skip. Page 1 -> skip 0, page 2 -> skip size, ...
        return (self.page - 1) * self.size


def get_pagination(
    page: int = Query(1, ge=1, description="Page number, starts at 1"),
    size: int = Query(10, ge=1, le=100, description="Items per page (max 100)"),
) -> Pagination:
    """Reads ?page= and ?size= from the URL. Used by every list endpoint."""
    return Pagination(page=page, size=size)
