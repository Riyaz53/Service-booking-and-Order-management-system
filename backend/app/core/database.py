"""
Database setup: engine, session and the Base class for models.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

# The engine manages the connections to PostgreSQL.
# pool_pre_ping checks a connection is still alive before using it.
engine = create_engine(settings.database_url, pool_pre_ping=True)

# SessionLocal() gives us a new session (a "conversation" with the database)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    """All our models (User, Service, Booking) will inherit from this."""
    pass


def get_db():
    """
    Gives one database session per request and always closes it at the end.
    Used in routes like: db: Session = Depends(get_db)
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
