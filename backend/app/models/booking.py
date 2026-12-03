"""
Booking table: links a user to a service at a certain time.
"""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Numeric, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import BookingStatus
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.service import Service
    from app.models.user import User


class Booking(TimestampMixin, Base):
    __tablename__ = "bookings"

    __table_args__ = (
        CheckConstraint("end_time > start_time", name="ck_bookings_end_after_start"),
        CheckConstraint("price_at_booking >= 0", name="ck_bookings_price_not_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # Foreign keys. ondelete="RESTRICT": the database refuses to delete
    # a user or service that still has bookings.
    # index=True: fast "bookings of this user" / "bookings of this service" queries.
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id", ondelete="RESTRICT"), index=True
    )

    # Stored with time zone (UTC). Indexed for filtering and sorting by date.
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    status: Mapped[BookingStatus] = mapped_column(
        Enum(BookingStatus, name="booking_status"),
        default=BookingStatus.PENDING,
        server_default=BookingStatus.PENDING.value,
        index=True,
    )
    notes: Mapped[str | None] = mapped_column(Text)

    # Copy of the service price when the booking was made (like a receipt)
    price_at_booking: Mapped[Decimal] = mapped_column(Numeric(10, 2))

    # Many bookings -> one user / one service.
    # Lets us use booking.user and booking.service in Python.
    user: Mapped["User"] = relationship(back_populates="bookings")
    service: Mapped["Service"] = relationship(back_populates="bookings")

    def __repr__(self) -> str:
        return f"<Booking id={self.id} status={self.status}>"
