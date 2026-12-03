"""
Tests for booking rules: time checks, overlaps, ownership and cancelling.
"""

from datetime import timedelta

from app.models import Booking
from tests.conftest import nepal_time

BOOKINGS_URL = "/api/v1/bookings"


def book(client, headers, service_id, start_time):
    return client.post(BOOKINGS_URL, headers=headers, json={"service_id": service_id, "start_time": start_time})


# ---------- creating ----------


def test_customer_can_book_a_service(client, customer_headers, service):
    response = book(client, customer_headers, service.id, nepal_time(10))

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "PENDING"
    assert body["price_at_booking"] == "500.00"
    assert body["service"]["name"] == "AC Repair"


def test_overlapping_booking_returns_409(client, customer_headers, other_customer_headers, service):
    book(client, customer_headers, service.id, nepal_time(10))  # 10:00-11:00

    response = book(client, other_customer_headers, service.id, nepal_time(10, 30))  # 10:30-11:30
    assert response.status_code == 409


def test_back_to_back_booking_is_allowed(client, customer_headers, other_customer_headers, service):
    book(client, customer_headers, service.id, nepal_time(10))  # 10:00-11:00

    response = book(client, other_customer_headers, service.id, nepal_time(11))  # 11:00-12:00
    assert response.status_code == 201


def test_cancelled_booking_frees_the_slot(client, customer_headers, other_customer_headers, service):
    first = book(client, customer_headers, service.id, nepal_time(10)).json()
    client.post(f"{BOOKINGS_URL}/{first['id']}/cancel", headers=customer_headers)

    response = book(client, other_customer_headers, service.id, nepal_time(10))
    assert response.status_code == 201


def test_booking_in_the_past_returns_400(client, customer_headers, service):
    response = book(client, customer_headers, service.id, nepal_time(10, days_ahead=-1))
    assert response.status_code == 400


def test_booking_outside_business_hours_returns_400(client, customer_headers, service):
    assert book(client, customer_headers, service.id, nepal_time(8)).status_code == 400
    # starts 17:30 but a 60 min service would end 18:30, after closing
    assert book(client, customer_headers, service.id, nepal_time(17, 30)).status_code == 400


def test_booking_too_far_ahead_returns_400(client, customer_headers, service):
    assert book(client, customer_headers, service.id, nepal_time(10, days_ahead=90)).status_code == 400


def test_booking_inactive_service_returns_404(client, customer_headers, service, db):
    service.is_active = False
    db.commit()
    assert book(client, customer_headers, service.id, nepal_time(10)).status_code == 404


def test_admin_cannot_create_booking(client, admin_headers, service):
    assert book(client, admin_headers, service.id, nepal_time(10)).status_code == 403


def test_price_is_copied_when_booking(client, customer_headers, admin_headers, service):
    booking = book(client, customer_headers, service.id, nepal_time(10)).json()
    client.patch(f"/api/v1/services/{service.id}", headers=admin_headers, json={"price": 900})

    response = client.get(f"{BOOKINGS_URL}/{booking['id']}", headers=customer_headers)
    assert response.json()["price_at_booking"] == "500.00"


# ---------- ownership ----------


def test_my_bookings_only_shows_own_bookings(client, customer_headers, other_customer_headers, service):
    book(client, customer_headers, service.id, nepal_time(10))
    book(client, other_customer_headers, service.id, nepal_time(12))

    body = client.get(f"{BOOKINGS_URL}/me", headers=customer_headers).json()
    assert body["total"] == 1
    assert body["items"][0]["user"]["email"] == "customer@test.com"


def test_customer_cannot_see_someone_elses_booking(client, customer_headers, other_customer_headers, service):
    booking = book(client, customer_headers, service.id, nepal_time(10)).json()

    response = client.get(f"{BOOKINGS_URL}/{booking['id']}", headers=other_customer_headers)
    assert response.status_code == 404  # 404, not 403: don't reveal it exists


def test_customer_cannot_cancel_someone_elses_booking(client, customer_headers, other_customer_headers, service):
    booking = book(client, customer_headers, service.id, nepal_time(10)).json()

    response = client.post(f"{BOOKINGS_URL}/{booking['id']}/cancel", headers=other_customer_headers)
    assert response.status_code == 404


def test_admin_can_see_any_booking(client, customer_headers, admin_headers, service):
    booking = book(client, customer_headers, service.id, nepal_time(10)).json()
    assert client.get(f"{BOOKINGS_URL}/{booking['id']}", headers=admin_headers).status_code == 200


# ---------- cancelling ----------


def test_customer_can_cancel_pending_booking(client, customer_headers, service):
    booking = book(client, customer_headers, service.id, nepal_time(10)).json()

    response = client.post(f"{BOOKINGS_URL}/{booking['id']}/cancel", headers=customer_headers)
    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"


def test_cannot_cancel_in_progress_booking(client, customer_headers, admin_headers, service):
    booking = book(client, customer_headers, service.id, nepal_time(10)).json()
    status_url = f"/api/v1/admin/bookings/{booking['id']}/status"
    client.patch(status_url, headers=admin_headers, json={"status": "CONFIRMED"})
    client.patch(status_url, headers=admin_headers, json={"status": "IN_PROGRESS"})

    response = client.post(f"{BOOKINGS_URL}/{booking['id']}/cancel", headers=customer_headers)
    assert response.status_code == 409


def test_cannot_cancel_booking_that_already_started(client, customer_headers, service, db):
    booking = book(client, customer_headers, service.id, nepal_time(10)).json()
    # Move the booking into the past directly in the database
    row = db.get(Booking, booking["id"])
    row.start_time -= timedelta(days=3)
    row.end_time -= timedelta(days=3)
    db.commit()

    response = client.post(f"{BOOKINGS_URL}/{booking['id']}/cancel", headers=customer_headers)
    assert response.status_code == 409


# ---------- admin list ----------


def test_admin_can_filter_bookings_by_status(client, customer_headers, admin_headers, service):
    first = book(client, customer_headers, service.id, nepal_time(10)).json()
    book(client, customer_headers, service.id, nepal_time(12))
    client.patch(f"/api/v1/admin/bookings/{first['id']}/status", headers=admin_headers, json={"status": "CONFIRMED"})

    body = client.get("/api/v1/admin/bookings", headers=admin_headers, params={"status": "CONFIRMED"}).json()
    assert body["total"] == 1
    assert body["items"][0]["id"] == first["id"]
