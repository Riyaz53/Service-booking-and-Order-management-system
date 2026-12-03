"""
App settings.

All settings are read from environment variables (or the .env file),
so passwords and secret keys are never written in the code.
"""

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Database connection string, e.g. postgresql+psycopg2://user:pass@localhost:5433/db
    database_url: str

    # JWT settings
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Which frontend addresses may call this API (comma separated)
    cors_origins: str = "http://localhost:3000"

    log_level: str = "INFO"

    # Booking rules. Times are stored in UTC, but business hours are checked
    # in this local time zone (Nepal time).
    business_timezone: str = "Asia/Kathmandu"
    business_open_hour: int = 9  # 09:00
    business_close_hour: int = 18  # 18:00
    max_days_ahead: int = 60  # how far in the future a booking can be made

    # Look for .env in the backend folder first, then in the project root.
    # extra="ignore" skips variables we don't use here (like POSTGRES_USER).
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    @field_validator("database_url")
    @classmethod
    def fix_postgres_prefix(cls, value: str) -> str:
        # Hosting sites like Render give the URL as "postgres://..." or
        # "postgresql://..." with no driver. SQLAlchemy would then pick the
        # "psycopg" driver, but we install "psycopg2", so we name it here.
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg2://" + value[len(prefix):]
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        # "http://a.com, http://b.com" -> ["http://a.com", "http://b.com"]
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


# One settings object that the rest of the app imports
settings = Settings()
