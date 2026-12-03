"""
Our own error classes and the central place that turns them into HTTP responses.

Service functions just do:  raise NotFoundError("Service not found")
and the handler below sends:  404  {"detail": "Service not found"}
So routers don't need try/except everywhere, and every error has the same shape.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base class for all our errors. Each subclass sets its own status code."""

    status_code = 400

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class BadRequestError(AppError):
    # Input is fine but breaks a business rule (e.g. booking in the past)
    status_code = 400


class UnauthorizedError(AppError):
    # Not logged in, or token is missing / invalid / expired
    status_code = 401


class ForbiddenError(AppError):
    # Logged in, but not allowed (wrong role)
    status_code = 403


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    # Clashes with existing data (duplicate email, slot taken, invalid status change)
    status_code = 409


def register_exception_handlers(app: FastAPI) -> None:
    """Attach all error handlers to the app. Called once in main.py."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError):
        headers = None
        if exc.status_code == 401:
            # Standard header that tells the client a Bearer token is expected
            headers = {"WWW-Authenticate": "Bearer"}
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message},
            headers=headers,
        )

    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(request: Request, exc: IntegrityError):
        # Safety net: the database rejected the data (e.g. two people registered
        # the same email at the same moment and both passed our own check).
        logger.warning("Database integrity error on %s %s: %s", request.method, request.url.path, exc.orig)
        return JSONResponse(
            status_code=409,
            content={"detail": "This data conflicts with an existing record"},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception):
        # Any bug we didn't expect: log the full error for us,
        # but don't show internal details to the user.
        logger.exception("Unexpected error on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "Something went wrong. Please try again later."},
        )
