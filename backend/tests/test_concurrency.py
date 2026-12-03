"""
Concurrency test: many customers try to book the same slot at the same moment.
Only one may succeed. This is what the row lock (SELECT ... FOR UPDATE) guarantees.
"""

import threading

from fastapi.testclient import TestClient

from app.main import app
from app.models import Booking
from tests.conftest import auth_headers, create_user, nepal_time

NUMBER_OF_CUSTOMERS = 8


def test_same_slot_booked_at_the_same_time_only_once(service, db):
    # Each "customer" gets their own login token
    headers = []
    for i in range(NUMBER_OF_CUSTOMERS):
        create_user(f"racer{i}@test.com", "Racer1234")
        headers.append(auth_headers(TestClient(app), f"racer{i}@test.com", "Racer1234"))

    start_time = nepal_time(14)
    status_codes = []
    # The barrier makes all threads wait, then send their request together
    barrier = threading.Barrier(NUMBER_OF_CUSTOMERS)

    def try_to_book(customer_headers):
        client = TestClient(app)
        barrier.wait()
        response = client.post(
            "/api/v1/bookings",
            headers=customer_headers,
            json={"service_id": service.id, "start_time": start_time},
        )
        status_codes.append(response.status_code)

    threads = [threading.Thread(target=try_to_book, args=(h,)) for h in headers]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert status_codes.count(201) == 1
    assert status_codes.count(409) == NUMBER_OF_CUSTOMERS - 1
    assert db.query(Booking).count() == 1
