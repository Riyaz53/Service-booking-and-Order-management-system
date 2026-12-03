"""
Numbers shown on the admin dashboard.
"""

from pydantic import BaseModel


class AdminStats(BaseModel):
    total_customers: int
    total_services: int
    active_services: int
    total_bookings: int
    todays_bookings: int  # bookings starting today (Nepal time)
    upcoming_bookings: int  # PENDING or CONFIRMED bookings that haven't started yet
    bookings_by_status: dict[str, int]  # e.g. {"PENDING": 3, "CONFIRMED": 1, ...}
