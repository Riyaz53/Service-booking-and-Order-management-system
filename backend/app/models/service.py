"""
Service table: the things customers can book (e.g. AC Repair, Home Cleaning).
"""

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Numeric, String, Text, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.booking import Booking


class Service(TimestampMixin, Base):
    __tablename__ = "services"

    # Rules checked by the database itself, even if the app has a bug
    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_services_price_not_negative"),
        CheckConstraint("duration_minutes > 0", name="ck_services_duration_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)

    # "str | None" means the column is optional (can be NULL)
    description: Mapped[str | None] = mapped_column(Text)

    # NUMERIC(10, 2): exact money value, up to 10 digits with 2 after the point
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    duration_minutes: Mapped[int]

    # False = soft deleted / hidden from customers
    is_active: Mapped[bool] = mapped_column(default=True, server_default=true())

    # One service -> many bookings
    bookings: Mapped[list["Booking"]] = relationship(back_populates="service")

    def __repr__(self) -> str:
        return f"<Service id={self.id} name={self.name}>"
