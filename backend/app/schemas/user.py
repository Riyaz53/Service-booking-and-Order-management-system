"""
User data we send back to the client.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import UserRole


class UserResponse(BaseModel):
    # from_attributes=True lets Pydantic read directly from a SQLAlchemy User object
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    role: UserRole
    is_active: bool
    created_at: datetime
    # Note: hashed_password is NOT here, so it can never be sent to the client


class UserWithStats(UserResponse):
    """User row for the admin users list, plus how many bookings they have."""

    booking_count: int
