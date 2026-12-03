"""
Entry point of the backend.

Run locally with:  uvicorn app.main:app --reload
"""

import logging

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import setup_logging
from app.routers import admin, auth, bookings, services

# Set up logging first so everything after this can log
setup_logging(settings.log_level)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Service Booking API",
    description="Book services and manage orders. Customers book, admins manage.",
    version="1.0.0",
)

# CORS: the browser blocks calls from the frontend (port 3000) to the API (port 8000)
# unless the API says that origin is allowed.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Turn our custom errors (NotFoundError, ConflictError, ...) into JSON responses
register_exception_handlers(app)

# Add the endpoints from each router
app.include_router(auth.router)
app.include_router(services.router)
app.include_router(bookings.router)
app.include_router(admin.router)


@app.get("/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)):
    """Check that the API is running and can reach the database."""
    try:
        # Simplest possible query, just to test the connection
        db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "ok"}
    except Exception:
        logger.exception("Health check failed: database not reachable")
        return JSONResponse(status_code=503, content={"status": "error", "database": "unreachable"})


logger.info("Application started")
