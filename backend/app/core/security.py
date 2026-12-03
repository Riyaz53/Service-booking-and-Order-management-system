"""
Security helpers:
- hashing and checking passwords with bcrypt
- creating and reading JWT access tokens
"""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import settings
from app.core.exceptions import UnauthorizedError

# ---------- Passwords ----------


def hash_password(password: str) -> str:
    """
    Turn a plain password into a bcrypt hash.
    gensalt() adds a random "salt", so two users with the same password
    still get different hashes.
    """
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(password: str, hashed_password: str) -> bool:
    """Check a plain password against the stored hash."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed_password.encode("utf-8"))
    except ValueError:
        # bcrypt refuses passwords longer than 72 bytes - treat as a wrong password
        return False


# ---------- JWT tokens ----------


def create_access_token(user_id: int) -> str:
    """
    Create a signed token that says "this is user <id>", valid for a limited time.
    The token is signed with SECRET_KEY, so nobody can change it without us noticing.
    """
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),  # "subject" = who the token belongs to
        "iat": now,  # issued at
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),  # expiry
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> dict:
    """
    Check the token's signature and expiry, and return its data.
    Raises UnauthorizedError (401) if the token is expired or invalid.
    """
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except jwt.ExpiredSignatureError:
        raise UnauthorizedError("Token has expired, please log in again")
    except jwt.InvalidTokenError:
        raise UnauthorizedError("Invalid token")
