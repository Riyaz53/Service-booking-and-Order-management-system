"""
Business logic for registering and logging in.
"""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import ConflictError, ForbiddenError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User, UserRole
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse

logger = logging.getLogger(__name__)


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def register_user(db: Session, data: RegisterRequest) -> User:
    # Check first so we can give a clear message.
    # (If two requests race, the unique constraint on email still stops the duplicate.)
    if get_user_by_email(db, data.email):
        raise ConflictError("This email is already registered")

    user = User(
        full_name=data.full_name,
        email=data.email,
        hashed_password=hash_password(data.password),
        # Always CUSTOMER - users can never make themselves admin
        role=UserRole.CUSTOMER,
    )
    db.add(user)
    db.commit()
    db.refresh(user)  # reload to get id and created_at from the database

    logger.info("New user registered: id=%s", user.id)
    return user


def login(db: Session, data: LoginRequest) -> TokenResponse:
    user = get_user_by_email(db, data.email)

    # Same message for "no such email" and "wrong password",
    # so nobody can use the login form to find out which emails are registered.
    if user is None or not verify_password(data.password, user.hashed_password):
        logger.info("Failed login attempt for email=%s", data.email)
        raise UnauthorizedError("Invalid email or password")

    if not user.is_active:
        raise ForbiddenError("This account has been disabled")

    token = create_access_token(user.id)
    logger.info("User logged in: id=%s", user.id)
    return TokenResponse(
        access_token=token,
        expires_in=settings.access_token_expire_minutes * 60,
    )
