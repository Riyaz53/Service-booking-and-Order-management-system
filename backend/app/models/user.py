"""
User table: customers and admins.
"""

from typing import TYPE_CHECKING

from sqlalchemy import Enum, String, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import UserRole
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    # Only for type hints, avoids a circular import at runtime
    from app.models.booking import Booking


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100))

    # unique=True: no two accounts with the same email
    # index=True: fast lookup when logging in by email
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)

    # We only ever store the bcrypt hash, never the real password
    hashed_password: Mapped[str] = mapped_column(String(255))

    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role"),
        default=UserRole.CUSTOMER,
        server_default=UserRole.CUSTOMER.value,
    )
    is_active: Mapped[bool] = mapped_column(default=True, server_default=true())

    # One user -> many bookings. Lets us use user.bookings in Python.
    bookings: Mapped[list["Booking"]] = relationship(back_populates="user")

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email} role={self.role}>"
