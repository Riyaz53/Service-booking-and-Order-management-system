"""
Tests for the booking state machine.
"""

import pytest

from app.core.exceptions import ConflictError
from app.models import BookingStatus as S
from app.services.booking_service import check_transition
from tests.conftest import nepal_time

# Every allowed change, straight from the design document
ALLOWED = {
    (S.PENDING, S.CONFIRMED),
    (S.PENDING, S.CANCELLED),
    (S.CONFIRMED, S.IN_PROGRESS),
    (S.CONFIRMED, S.CANCELLED),
    (S.IN_PROGRESS, S.COMPLETED),
}

# All 25 combinations of (from, to)
ALL_PAIRS = [(a, b) for a in S for b in S]


@pytest.mark.parametrize("current, new", ALL_PAIRS)
def test_every_status_change(current, new):
    """Unit test: allowed pairs pass, every other pair raises ConflictError."""
    if (current, new) in ALLOWED:
        check_transition(current, new)  # should not raise
    else:
        with pytest.raises(ConflictError):
            check_transition(current, new)


def test_full_happy_path_through_the_api(client, customer_headers, admin_headers, service):
    booking = client.post(
        "/api/v1/bookings", headers=customer_headers,
        json={"service_id": service.id, "start_time": nepal_time(10)},
    ).json()
    url = f"/api/v1/admin/bookings/{booking['id']}/status"

    for status in ["CONFIRMED", "IN_PROGRESS", "COMPLETED"]:
        response = client.patch(url, headers=admin_headers, json={"status": status})
        assert response.status_code == 200
        assert response.json()["status"] == status

    # COMPLETED is final
    response = client.patch(url, headers=admin_headers, json={"status": "PENDING"})
    assert response.status_code == 409


def test_unknown_status_returns_422(client, customer_headers, admin_headers, service):
    booking = client.post(
        "/api/v1/bookings", headers=customer_headers,
        json={"service_id": service.id, "start_time": nepal_time(10)},
    ).json()
    response = client.patch(
        f"/api/v1/admin/bookings/{booking['id']}/status", headers=admin_headers, json={"status": "DONE"}
    )
    assert response.status_code == 422
