"""
Fill the database with starting data:
- one admin account (the only way to get an admin, registration always makes customers)
- one demo customer
- a few sample services

Run from the backend folder:  python -m scripts.seed
Safe to run more than once: it skips anything that already exists.
"""

import logging
from decimal import Decimal

from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.logging_config import setup_logging
from app.core.security import hash_password
from app.models import Service, User, UserRole

setup_logging()
logger = logging.getLogger("seed")

# Demo accounts (also listed in the README for reviewers)
USERS = [
    {"full_name": "Admin User", "email": "admin@example.com", "password": "Admin@123", "role": UserRole.ADMIN},
    {"full_name": "Demo Customer", "email": "customer@example.com", "password": "Customer@123", "role": UserRole.CUSTOMER},
]

SERVICES = [
    {"name": "Home Deep Cleaning", "description": "Full cleaning of kitchen, bathrooms, floors and windows.", "price": "1499.00", "duration_minutes": 120},
    {"name": "AC Repair & Service", "description": "Inspection, gas check and cleaning of one split or window AC.", "price": "599.00", "duration_minutes": 60},
    {"name": "Plumbing Repair", "description": "Fixing leaks, taps, pipes and blocked drains.", "price": "399.00", "duration_minutes": 60},
    {"name": "Electrical Inspection", "description": "Safety check of wiring, switches and the main board.", "price": "349.00", "duration_minutes": 45},
    {"name": "Haircut at Home", "description": "Haircut and styling by a trained professional at your home.", "price": "299.00", "duration_minutes": 30},
    {"name": "Pest Control", "description": "Treatment for cockroaches, ants and other common pests.", "price": "999.00", "duration_minutes": 90},
]


def seed() -> None:
    db = SessionLocal()
    try:
        for item in USERS:
            exists = db.scalar(select(User).where(User.email == item["email"]))
            if exists:
                logger.info("User already exists, skipping: %s", item["email"])
                continue
            db.add(User(
                full_name=item["full_name"],
                email=item["email"],
                hashed_password=hash_password(item["password"]),
                role=item["role"],
            ))
            logger.info("Created user: %s (%s)", item["email"], item["role"].value)

        for item in SERVICES:
            exists = db.scalar(select(Service).where(Service.name == item["name"]))
            if exists:
                logger.info("Service already exists, skipping: %s", item["name"])
                continue
            db.add(Service(
                name=item["name"],
                description=item["description"],
                price=Decimal(item["price"]),
                duration_minutes=item["duration_minutes"],
            ))
            logger.info("Created service: %s", item["name"])

        # Save everything in one go - if anything failed above, nothing is saved
        db.commit()
        logger.info("Seeding finished")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
