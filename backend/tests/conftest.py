"""
Shared test setup (pytest loads this file automatically).

- Tests use a SEPARATE database: <your db name>_test, so real data is never touched.
- Tables are created once at the start and dropped at the end.
- After every test all tables are emptied, so each test starts clean.
"""

from datetime import datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import create_engine, make_url, text

# 1. Switch the app to the test database BEFORE the engine is created.
from app.core.config import settings

real_url = make_url(settings.database_url)
test_url = real_url.set(database=f"{real_url.database}_test")
settings.database_url = test_url.render_as_string(hide_password=False)

# 2. Create the test database if it doesn't exist yet (connect to the default "postgres" db).
_admin_engine = create_engine(real_url.set(database="postgres"), isolation_level="AUTOCOMMIT")
with _admin_engine.connect() as conn:
    exists = conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": test_url.database})
    if not exists:
        conn.execute(text(f'CREATE DATABASE "{test_url.database}"'))
_admin_engine.dispose()

# 3. Only now import the app (it will connect to the test database).
from fastapi.testclient import TestClient  # noqa: E402

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Service, User, UserRole  # noqa: E402

NEPAL = ZoneInfo(settings.business_timezone)


@pytest.fixture(scope="session", autouse=True)
def create_tables():
    """Create all tables once for the whole test run, drop them at the end."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def clean_tables():
    """Empty every table after each test so tests don't affect each other."""
    yield
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE bookings, services, users RESTART IDENTITY CASCADE"))


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


# ---------- helpers to create users and log in ----------


def create_user(email: str, password: str, role: UserRole = UserRole.CUSTOMER, name: str = "Test User") -> User:
    with SessionLocal() as session:
        user = User(full_name=name, email=email, hashed_password=hash_password(password), role=role)
        session.add(user)
        session.commit()
        session.refresh(user)
        return user


def auth_headers(client: TestClient, email: str, password: str) -> dict:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def customer_headers(client):
    create_user("customer@test.com", "Customer123")
    return auth_headers(client, "customer@test.com", "Customer123")


@pytest.fixture
def other_customer_headers(client):
    create_user("other@test.com", "Other12345", name="Other Customer")
    return auth_headers(client, "other@test.com", "Other12345")


@pytest.fixture
def admin_headers(client):
    create_user("admin@test.com", "Admin12345", role=UserRole.ADMIN, name="Admin")
    return auth_headers(client, "admin@test.com", "Admin12345")


@pytest.fixture
def service(db) -> Service:
    """An active 60-minute service costing 500."""
    item = Service(name="AC Repair", description="Fix AC", price=Decimal("500.00"), duration_minutes=60)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def nepal_time(hour: int, minute: int = 0, days_ahead: int = 1) -> str:
    """A start time in Nepal time as an ISO string, e.g. tomorrow 10:00 -> '...T10:00:00+05:45'."""
    day = (datetime.now(NEPAL) + timedelta(days=days_ahead)).date()
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=NEPAL).isoformat()
