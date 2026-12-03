"""
Tests for register, login, /me and role checks.
"""

from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import settings
from tests.conftest import create_user

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
ME_URL = "/api/v1/auth/me"


def test_register_creates_customer(client):
    response = client.post(REGISTER_URL, json={"full_name": "Riya", "email": "Riya@Mail.com", "password": "Secret123"})

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "riya@mail.com"  # stored in lowercase
    assert body["role"] == "CUSTOMER"
    assert "hashed_password" not in body  # never sent to the client


def test_register_cannot_make_itself_admin(client):
    response = client.post(
        REGISTER_URL,
        json={"full_name": "Hacker", "email": "h@mail.com", "password": "Secret123", "role": "ADMIN"},
    )
    assert response.status_code == 201
    assert response.json()["role"] == "CUSTOMER"


def test_register_duplicate_email_returns_409(client):
    data = {"full_name": "Riya", "email": "riya@mail.com", "password": "Secret123"}
    client.post(REGISTER_URL, json=data)

    response = client.post(REGISTER_URL, json={**data, "email": "RIYA@mail.com"})
    assert response.status_code == 409


def test_register_rejects_weak_password(client):
    response = client.post(REGISTER_URL, json={"full_name": "Riya", "email": "r@mail.com", "password": "onlyletters"})
    assert response.status_code == 422


def test_password_is_stored_hashed(client, db):
    from app.models import User

    client.post(REGISTER_URL, json={"full_name": "Riya", "email": "riya@mail.com", "password": "Secret123"})
    user = db.query(User).filter_by(email="riya@mail.com").one()
    assert user.hashed_password != "Secret123"
    assert user.hashed_password.startswith("$2b$")  # bcrypt hash


def test_login_returns_token(client):
    create_user("a@mail.com", "Secret123")
    response = client.post(LOGIN_URL, json={"email": "a@mail.com", "password": "Secret123"})

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_login_wrong_password_and_unknown_email_give_same_error(client):
    create_user("a@mail.com", "Secret123")

    wrong_password = client.post(LOGIN_URL, json={"email": "a@mail.com", "password": "Wrong123"})
    unknown_email = client.post(LOGIN_URL, json={"email": "nobody@mail.com", "password": "Wrong123"})

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_me_returns_logged_in_user(client, customer_headers):
    response = client.get(ME_URL, headers=customer_headers)
    assert response.status_code == 200
    assert response.json()["email"] == "customer@test.com"


def test_me_without_token_returns_401(client):
    assert client.get(ME_URL).status_code == 401


def test_me_with_fake_token_returns_401(client):
    response = client.get(ME_URL, headers={"Authorization": "Bearer not.a.real.token"})
    assert response.status_code == 401


def test_expired_token_returns_401(client):
    user = create_user("a@mail.com", "Secret123")
    past = datetime.now(timezone.utc) - timedelta(minutes=5)
    expired = jwt.encode({"sub": str(user.id), "exp": past}, settings.secret_key, algorithm=settings.algorithm)

    response = client.get(ME_URL, headers={"Authorization": f"Bearer {expired}"})
    assert response.status_code == 401
    assert "expired" in response.json()["detail"]


def test_customer_cannot_use_admin_endpoints(client, customer_headers):
    assert client.get("/api/v1/admin/bookings", headers=customer_headers).status_code == 403
    assert client.get("/api/v1/admin/users", headers=customer_headers).status_code == 403
    assert client.get("/api/v1/admin/stats", headers=customer_headers).status_code == 403
