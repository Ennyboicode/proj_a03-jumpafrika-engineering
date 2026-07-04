"""Application configuration using Pydantic settings with environment variable support."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    PROJECT_NAME: str = "JumpAfrika Engineering"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"

    DATABASE_URL: str = Field(..., description="Async database connection URL")
    REDIS_URL: str = Field(..., description="Redis connection URL")
    SECRET_KEY: str = Field(..., min_length=32, description="Secret key for JWT signing")

    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    CORS_ORIGINS: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    ENVIRONMENT: str = "development"

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        """Ensure DATABASE_URL uses a supported async driver scheme."""
        if not value:
            raise ValueError("DATABASE_URL must not be empty")
        allowed_prefixes = (
            "postgresql+asyncpg://",
            "postgresql://",
            "sqlite+aiosqlite://",
            "sqlite://",
        )
        if not value.startswith(allowed_prefixes):
            raise ValueError(
                f"DATABASE_URL must start with one of {allowed_prefixes}, got: {value[:32]}..."
            )
        return value

    @field_validator("REDIS_URL")
    @classmethod
    def validate_redis_url(cls, value: str) -> str:
        """Ensure REDIS_URL uses a supported redis scheme."""
        if not value:
            raise ValueError("REDIS_URL must not be empty")
        if not value.startswith(("redis://", "rediss://", "unix://")):
            raise ValueError(
                f"REDIS_URL must start with redis://, rediss://, or unix://, got: {value[:32]}..."
            )
        return value

    @field_validator("ACCESS_TOKEN_EXPIRE_MINUTES")
    @classmethod
    def validate_token_expiry(cls, value: int) -> int:
        """Ensure the access token expiry is a positive integer."""
        if value <= 0:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES must be a positive integer")
        return value

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, value: str) -> str:
        """Ensure the environment value is one of the recognized deployment stages."""
        allowed = {"development", "staging", "production", "test"}
        if value not in allowed:
            raise ValueError(f"ENVIRONMENT must be one of {allowed}, got: {value}")
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance to avoid re-parsing environment variables."""
    return Settings()
