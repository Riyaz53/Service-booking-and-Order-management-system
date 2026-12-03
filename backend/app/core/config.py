"""
App settings.

All settings are read from environment variables (or the .env file),
so passwords and secret keys are never written in the code.
"""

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

    # Look for .env in the backend folder first, then in the project root.
    # extra="ignore" skips variables we don't use here (like POSTGRES_USER).
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        # "http://a.com, http://b.com" -> ["http://a.com", "http://b.com"]
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


# One settings object that the rest of the app imports
settings = Settings()
