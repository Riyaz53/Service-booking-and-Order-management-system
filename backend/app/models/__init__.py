# Import every model here so that:
# 1. "from app.models import User" works
# 2. Alembic sees all tables when it generates migrations
from app.models.booking import Booking
from app.models.enums import BookingStatus, UserRole
from app.models.service import Service
from app.models.user import User

__all__ = ["User", "Service", "Booking", "UserRole", "BookingStatus"]
