"""Application settings loaded from environment variables (and backend/.env)."""

from functools import lru_cache

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


DEV_JWT_SECRET = "dev-only-insecure-secret-change-me"
# Secrets that ship in this repository. Any of them in production means nobody set a real one.
KNOWN_PLACEHOLDER_SECRETS = {DEV_JWT_SECRET, "replace-with-a-long-random-secret-at-least-32-chars"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "NIRNAY"
    app_env: str = "development"
    log_level: str = "INFO"
    api_prefix: str = "/api/v1"
    database_url: str = "postgresql+psycopg://nirnay:change-me@localhost:5432/nirnay"
    database_echo: bool = False
    jwt_secret_key: str = DEV_JWT_SECRET
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    # Catalogue writes need this key in the X-Admin-Key header. Empty disables writes.
    catalogue_admin_key: str = ""
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"
    gemini_timeout_seconds: float = Field(default=30, gt=0, le=120)
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_origins(cls, value):
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("log_level")
    @classmethod
    def normalise_level(cls, value: str) -> str:
        return value.upper()


    @field_validator("jwt_secret_key")
    @classmethod
    def secret_long_enough(cls, value: str) -> str:
        if len(value) < 32:
            raise ValueError("JWT_SECRET_KEY must be at least 32 characters")
        return value

    @model_validator(mode="after")
    def no_default_secret_in_production(self):
        if self.app_env == "production" and self.jwt_secret_key in KNOWN_PLACEHOLDER_SECRETS:
            raise ValueError("Set JWT_SECRET_KEY to your own random value before running in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
