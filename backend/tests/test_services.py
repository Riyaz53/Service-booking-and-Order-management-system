"""
Tests for listing, searching and managing services.
"""

from decimal import Decimal

from app.models import Service

SERVICES_URL = "/api/v1/services"


def add_services(db):
    db.add_all([
        Service(name="AC Repair", description="Cooling fix", price=Decimal("600"), duration_minutes=60),
        Service(name="Plumbing", description="Pipes and taps", price=Decimal("400"), duration_minutes=60),
        Service(name="Cleaning", description="Full home", price=Decimal("1500"), duration_minutes=120),
        Service(name="Old Service", description="Hidden", price=Decimal("100"), duration_minutes=30, is_active=False),
    ])
    db.commit()


def test_public_list_shows_only_active_services(client, db):
    add_services(db)
    body = client.get(SERVICES_URL).json()

    assert body["total"] == 3
    assert "Old Service" not in [s["name"] for s in body["items"]]


def test_search_is_case_insensitive(client, db):
    add_services(db)
    body = client.get(SERVICES_URL, params={"search": "ac rep"}).json()
    assert [s["name"] for s in body["items"]] == ["AC Repair"]


def test_price_filter_and_sorting(client, db):
    add_services(db)
    body = client.get(SERVICES_URL, params={"max_price": 700, "sort_by": "price", "order": "asc"}).json()
    assert [s["name"] for s in body["items"]] == ["Plumbing", "AC Repair"]


def test_pagination(client, db):
    add_services(db)
    body = client.get(SERVICES_URL, params={"size": 2, "page": 2, "sort_by": "price", "order": "asc"}).json()

    assert body["total"] == 3
    assert body["pages"] == 2
    assert [s["name"] for s in body["items"]] == ["Cleaning"]


def test_unknown_sort_field_returns_422(client):
    assert client.get(SERVICES_URL, params={"sort_by": "hashed_password"}).status_code == 422


def test_admin_can_create_service(client, admin_headers):
    response = client.post(
        SERVICES_URL,
        headers=admin_headers,
        json={"name": "Car Wash", "price": "450.50", "duration_minutes": 45},
    )
    assert response.status_code == 201
    assert response.json()["price"] == "450.50"


def test_customer_cannot_create_service(client, customer_headers):
    response = client.post(SERVICES_URL, headers=customer_headers, json={"name": "X1", "price": 1, "duration_minutes": 10})
    assert response.status_code == 403


def test_duplicate_service_name_returns_409(client, admin_headers, service):
    response = client.post(SERVICES_URL, headers=admin_headers, json={"name": "ac repair", "price": 1, "duration_minutes": 10})
    assert response.status_code == 409


def test_negative_price_returns_422(client, admin_headers):
    response = client.post(SERVICES_URL, headers=admin_headers, json={"name": "Bad", "price": -5, "duration_minutes": 10})
    assert response.status_code == 422


def test_patch_changes_only_sent_fields(client, admin_headers, service):
    response = client.patch(f"{SERVICES_URL}/{service.id}", headers=admin_headers, json={"price": 650})

    assert response.status_code == 200
    assert response.json()["price"] == "650.00"
    assert response.json()["name"] == "AC Repair"  # unchanged


def test_delete_is_soft_delete(client, admin_headers, service, db):
    assert client.delete(f"{SERVICES_URL}/{service.id}", headers=admin_headers).status_code == 204

    # Hidden from the public...
    assert client.get(f"{SERVICES_URL}/{service.id}").status_code == 404
    # ...but the row still exists, just inactive
    db.refresh(service)
    assert service.is_active is False
